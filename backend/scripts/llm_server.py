"""Manage the EC2 server that runs the fine-tuned Qwen3-1.7B query model with llama.cpp. Run from backend/:

    .venv/Scripts/python scripts/llm_server.py create | start | stop | status | destroy

create launches and installs the server; start and stop switch it on and off (billed only while running, the disk
costs about $1.6/month while it exists); destroy removes the server, disk, firewall group and key.
start opens the port to this machine's current IP only and writes QWEN_BASE_URL into backend/.env.
Needs AWS credentials in ~/.aws and HF_TOKEN in backend/.env (the model sits in a private HF repo).
"""

import secrets
import sys
import time
import urllib.request
from pathlib import Path

import boto3
import paramiko

NAME = "rag-llm"
INSTANCE_TYPE = "m7i-flex.large"  # largest type the AWS Free plan allows: 2 vCPU, 8 GB
DISK_GB = 20
PORT = 8080
LLAMA_URL = "https://github.com/ggml-org/llama.cpp/releases/download/b12032/llama-b12032-bin-ubuntu-x64.tar.gz"
MODEL_URL = "https://huggingface.co/ikeshavvarshney/qwen3-1.7b-amu-gguf/resolve/main/model.gguf"
UBUNTU_OWNER = "099720109477"
UBUNTU_NAME = "ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"

BACKEND = Path(__file__).resolve().parents[1]
ENV_FILE = BACKEND / ".env"
KEY_FILE = Path.home() / ".ssh" / f"{NAME}.pem"
ec2 = boto3.client("ec2")


def read_env(name):
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() == name:
            return value.strip().strip("\"'")
    return None


def write_env(name, value):
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines()
    lines = [line for line in lines if line.partition("=")[0].strip() != name] + [f"{name}={value}"]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def my_ip():
    return urllib.request.urlopen("https://checkip.amazonaws.com", timeout=10).read().decode().strip()


def find_instance():
    found = ec2.describe_instances(Filters=[
        {"Name": "tag:Name", "Values": [NAME]},
        {"Name": "instance-state-name", "Values": ["pending", "running", "stopping", "stopped"]}])
    instances = [i for r in found["Reservations"] for i in r["Instances"]]
    return instances[0] if instances else None


def find_group():
    groups = ec2.describe_security_groups(Filters=[{"Name": "group-name", "Values": [NAME]}])["SecurityGroups"]
    return groups[0]["GroupId"] if groups else None


def allow_only(group_id, ip):
    current = ec2.describe_security_groups(GroupIds=[group_id])["SecurityGroups"][0]["IpPermissions"]
    if current:
        ec2.revoke_security_group_ingress(GroupId=group_id, IpPermissions=current)
    ec2.authorize_security_group_ingress(GroupId=group_id, IpPermissions=[
        {"IpProtocol": "tcp", "FromPort": port, "ToPort": port, "IpRanges": [{"CidrIp": f"{ip}/32"}]}
        for port in (22, PORT)])


def public_ip(instance_id):
    return ec2.describe_instances(InstanceIds=[instance_id])["Reservations"][0]["Instances"][0].get("PublicIpAddress")


def healthy(ip, timeout=5):
    try:
        urllib.request.urlopen(f"http://{ip}:{PORT}/health", timeout=timeout)
        return True
    except Exception:
        return False


def wait_healthy(ip, limit=600):
    started = time.time()
    while time.time() - started < limit:
        if healthy(ip):
            print(f"server healthy after {time.time() - started:.0f}s")
            return
        time.sleep(5)
    sys.exit("server did not become healthy; check with: status")


def ssh(ip, command):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    for _ in range(30):
        try:
            client.connect(ip, username="ubuntu", key_filename=str(KEY_FILE), timeout=10)
            break
        except Exception:
            time.sleep(10)
    else:
        sys.exit("could not connect over SSH")
    _, stdout, stderr = client.exec_command(command)
    status = stdout.channel.recv_exit_status()
    out, err = stdout.read().decode(), stderr.read().decode()
    client.close()
    if status != 0:
        sys.exit(f"remote command failed ({status}):\n{out}\n{err}")
    return out


def install_script(hf_token, api_key):
    return f"""set -e
sudo apt-get -qq update && sudo apt-get -qq install -y curl libgomp1 >/dev/null
sudo mkdir -p /opt/llama && cd /opt/llama
sudo curl -sSL {LLAMA_URL} -o /tmp/llama.tar.gz && sudo tar xzf /tmp/llama.tar.gz -C /opt/llama
BIN=$(dirname "$(sudo find /opt/llama -name llama-server -type f | head -1)")
sudo curl -sSL -H "Authorization: Bearer {hf_token}" {MODEL_URL} -o /opt/llama/model.gguf
echo "LLAMA_API_KEY={api_key}" | sudo tee /etc/llama.env >/dev/null && sudo chmod 600 /etc/llama.env
sudo tee /etc/systemd/system/llama.service >/dev/null <<UNIT
[Unit]
Description=llama.cpp server
After=network-online.target

[Service]
EnvironmentFile=/etc/llama.env
Environment=LD_LIBRARY_PATH=$BIN
ExecStart=$BIN/llama-server -m /opt/llama/model.gguf --host 0.0.0.0 --port {PORT} -c 4096 -np 2 -t 2 --jinja --alias qwen3-amu --api-key \\${{LLAMA_API_KEY}}
Restart=always

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload && sudo systemctl enable --now llama
ls -la /opt/llama/model.gguf
"""


def create():
    if find_instance():
        sys.exit("server already exists; use start")
    hf_token = read_env("HF_TOKEN")
    if not hf_token:
        sys.exit("HF_TOKEN missing from backend/.env")
    ip = my_ip()
    if not KEY_FILE.exists():
        KEY_FILE.parent.mkdir(exist_ok=True)
        KEY_FILE.write_text(ec2.create_key_pair(KeyName=NAME)["KeyMaterial"], encoding="utf-8")
    group_id = find_group() or ec2.create_security_group(GroupName=NAME, Description="llama.cpp server")["GroupId"]
    allow_only(group_id, ip)
    images = ec2.describe_images(Owners=[UBUNTU_OWNER], Filters=[{"Name": "name", "Values": [UBUNTU_NAME]}])["Images"]
    image = max(images, key=lambda i: i["CreationDate"])["ImageId"]
    instance_id = ec2.run_instances(
        ImageId=image, InstanceType=INSTANCE_TYPE, MinCount=1, MaxCount=1, KeyName=NAME, SecurityGroupIds=[group_id],
        BlockDeviceMappings=[{"DeviceName": "/dev/sda1",
                              "Ebs": {"VolumeSize": DISK_GB, "VolumeType": "gp3", "DeleteOnTermination": True}}],
        TagSpecifications=[{"ResourceType": t, "Tags": [{"Key": "Name", "Value": NAME}]}
                           for t in ("instance", "volume")])["Instances"][0]["InstanceId"]
    print(f"launched {instance_id} ({INSTANCE_TYPE}, {image}), waiting for it to run")
    ec2.get_waiter("instance_running").wait(InstanceIds=[instance_id])
    server_ip = public_ip(instance_id)
    api_key = secrets.token_urlsafe(32)
    print(f"installing llama.cpp and the model on {server_ip}")
    print(ssh(server_ip, install_script(hf_token, api_key)))
    write_env("QWEN_API_KEY", api_key)
    write_env("QWEN_BASE_URL", f"http://{server_ip}:{PORT}")
    wait_healthy(server_ip)


def start():
    instance = find_instance() or sys.exit("no server; use create")
    ec2.start_instances(InstanceIds=[instance["InstanceId"]])
    ec2.get_waiter("instance_running").wait(InstanceIds=[instance["InstanceId"]])
    allow_only(find_group(), my_ip())
    server_ip = public_ip(instance["InstanceId"])
    write_env("QWEN_BASE_URL", f"http://{server_ip}:{PORT}")
    print(f"running at {server_ip}, waiting for the model to load")
    wait_healthy(server_ip)


def stop():
    instance = find_instance() or sys.exit("no server")
    ec2.stop_instances(InstanceIds=[instance["InstanceId"]])
    ec2.get_waiter("instance_stopped").wait(InstanceIds=[instance["InstanceId"]])
    print("stopped; only the disk is billed now")


def status():
    instance = find_instance()
    if not instance:
        print("no server")
        return
    ip = instance.get("PublicIpAddress")
    print(f"{instance['InstanceId']} {instance['InstanceType']} {instance['State']['Name']} ip={ip} "
          f"healthy={bool(ip) and healthy(ip)}")


def destroy():
    instance = find_instance()
    if instance:
        ec2.terminate_instances(InstanceIds=[instance["InstanceId"]])
        ec2.get_waiter("instance_terminated").wait(InstanceIds=[instance["InstanceId"]])
    if find_group():
        ec2.delete_security_group(GroupId=find_group())
    ec2.delete_key_pair(KeyName=NAME)
    KEY_FILE.unlink(missing_ok=True)
    print("server, disk, firewall group and key removed")


COMMANDS = {"create": create, "start": start, "stop": stop, "status": status, "destroy": destroy}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        sys.exit(__doc__)
    COMMANDS[sys.argv[1]]()
