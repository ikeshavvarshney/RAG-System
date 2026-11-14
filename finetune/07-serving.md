# 7. Serving

## Hosting options

| Option | Free? | Custom fine-tune? |
|---|---|---|
| HF Inference Providers | $0.10 per month, hard stop | No |
| HF Inference Endpoints | No, hourly (T4 about $0.50/hr) | Yes |
| **HF Space, CPU Basic** | **Yes: 2 vCPU, 16 GB** | **Yes, own server** |
| ZeroGPU Space | Needs PRO ($9/month), about 40 GPU min/day, Gradio | Yes |
| Modal | About $30/month credits, serverless GPU | Yes |
| Together AI, Fireworks | Pay per token | LoRA on supported bases |
| Oracle Cloud free ARM VM | Free: 4 cores, 24 GB | Yes, manual setup |

Kaggle and Colab cannot serve: their sessions end.

## Chosen: private HF CPU Basic Space

- **llama.cpp server** in Docker with the GGUF Q4_K_M (about 1.1 GB); compare Q8_0 once for quantisation loss.
- **JSON schema / grammar constraint** for JSON tasks, so output always parses.
- Temperature 0. Max output tokens: greeting 10, guardrail 40, history 60, web rewrite 40, expansion 100, decomposition 150.
- Called over HTTPS with an HF token. No quota to run out.
- **Sleeps after 48 hours idle**: the first request after a break waits a minute or two.
- Unconfirmed forum reports of "hardware quota" errors on free Spaces: test the account early.
- Fallback if too slow: the same GGUF on Modal, no retraining.

## Backend integration

A per-stage setting in `backend/app/query/llm.py` chooses Gemini or the Space for each of the six stages, with Gemini as fallback when the Space is asleep or errors. Stages can then be switched and compared one at a time.
