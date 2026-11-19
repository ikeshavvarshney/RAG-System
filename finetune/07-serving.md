# 7. Serving

The fine-tuned Qwen3-1.7B (Q4_K_M GGUF, 1.1 GB) runs on a llama.cpp server on AWS EC2, switched on only while needed. The backend sends the six small tasks to it per stage, with Gemini as fallback.

## Hosting choice

Free hosting options checked in November 2026:

| Option | Outcome |
|---|---|
| Laptop (i5-6300U, 2 cores, 7.9 GB, about 1.8 GB free) | Too little free RAM and too slow for 1.7B; Qwen3-0.6B fits (0.9-1.2 GB measured) but would need retraining |
| Modal (serverless GPU, $30/month credits) | Unclear whether signup needs a card |
| Lightning AI (free 4-CPU Studio) | Studios offline and signups closed since a security incident on October 15, 2026 |
| GitHub Codespaces (120 core-hours/month) | Possible, but meant for development, not serving |
| Google Cloud Run, Oracle Cloud | Need a card |
| **AWS EC2, existing account with credits** | **Chosen:** about $0.10-0.20 per running hour from credits, stopped when idle |

## Setup

- **Instance:** `m7i-flex.large` (2 vCPU on one physical core, 8 GB), the largest type the AWS Free plan allows; Ubuntu 24.04, 20 GB gp3 disk, region `ap-south-1`.
- **Server:** llama.cpp `b12032` (`llama-server`, 2 threads, context 4096, 2 parallel slots, Jinja chat template), run by systemd so it starts with the instance.
- **Model:** downloaded at setup from the private Hugging Face model repository `ikeshavvarshney/qwen3-1.7b-amu-gguf` with `HF_TOKEN`.
- **Access:** the security group allows ports 22 and 8080 from the current IP only, re-set on every start; every request needs the API key (`--api-key`).
- **Script:** `backend/scripts/llm_server.py create | start | stop | status | destroy`. `start` writes `QWEN_BASE_URL` into `backend/.env`; `create` also writes `QWEN_API_KEY`.
- **Cost:** about $0.10-0.20 per running hour plus about $1.6/month for the disk while the instance exists; nothing for compute while stopped.

## Measured speed (5 validation examples per task, from the laptop)

| Task | Mean per call | Slowest |
|---|---|---|
| Greeting | 1.4 s | 2.1 s |
| Guardrail | 2.1 s | 3.4 s |
| History rewrite | 3.1 s | 4.5 s |
| Decomposition | 2.5-5.2 s | 16.6 s (one outlier) |
| Web rewrite | 6.0 s | 7.4 s |
| Expansion | 6.8 s | 9.3 s |

Prompt processing runs at about 50-70 tokens/s and generation at about 7 tokens/s, the limit of one physical core. A typical question (guardrail plus expansion) takes about 9 s on the model against about 3 s on Gemini; follow-ups, compound questions and web fallback add a few seconds each.

## Backend integration

- `backend/app/query/qwen.py` builds the tagged input the model was trained on (`<task>...</task>` plus the stage's fields) and calls `/v1/chat/completions` at temperature 0 with thinking off.
- `llm.generate` routes a stage to the model when it is listed in `QWEN_STAGES` and `QWEN_BASE_URL` is set; any error (server stopped, timeout) falls back to the Gemini prompt.
- Stages: `query_greeting`, `query_guardrail`, `query_history`, `query_expansion`, `query_decomposition`, `query_web_rewrite`. They can be switched one at a time for comparison.
- Checked through the backend on 2026-11-15: all six stages returned correct, parseable output.
- **Recommended setting** after the `qwen-amu` eval ([report](../eval/qwen-amu-report.md)): five stages on the model, decomposition on Gemini, because the model split none of the multi-hop questions:
  ```
  QWEN_STAGES=query_greeting,query_guardrail,query_history,query_expansion,query_web_rewrite
  ```
- Run `llm_server.py start` before the backend so `QWEN_BASE_URL` is current; with the server stopped, leave `QWEN_STAGES` empty, or every listed stage waits for a timeout before falling back.
