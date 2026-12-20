# Deploy on Render

Render runs the repository `Dockerfile` as a Web Service and injects its own
`$PORT`; the image already listens on `0.0.0.0:$PORT` (default `8000`). The
build takes several minutes because it compiles the React SPA, installs the
locked Python dependencies, builds the WCAG index from the committed snapshot
and bakes the embedding/rerank models into the image.

> **Memory note:** the image uses ~1.04 GiB at idle. Render's Free and Starter
> (512 MB) instances are too small and will OOM. The optional 2 GB Standard
> plan fits; the live demo is therefore hosted on Modal
> ([`DEPLOY_MODAL.md`](DEPLOY_MODAL.md)) where the free credits cover it. Use
> this runbook if the assignment requires a Render URL specifically.

## Blueprint deploy (recommended)

The repository contains [`render.yaml`](../render.yaml).

1. Sign up at <https://render.com> with GitHub (no card is needed for the
   dashboard; a plan with enough memory is billed).
2. Open **New → Blueprint**, connect `b11dg/wcag-assistant` and apply the
   detected blueprint. Alternatively create **New → Web Service** manually:
   - Runtime: **Docker**
   - Dockerfile path: `./Dockerfile`
   - Health check path: `/api/health`
   - Instance type: **Standard** (2 GB)
3. Fill the secret environment variables in **Environment**:

   | Key | Value |
   | --- | --- |
   | `LLM_BASE_URL` | `https://openrouter.ai/api/v1` |
   | `LLM_API_KEY` | your OpenRouter API key (the app reads this key, not `OPENAI_API_KEY`) |
   | `LLM_MODEL` | e.g. `nvidia/nemotron-3.5-lightning:free` or another model |
   | `MAX_OUTPUT_TOKENS` | `4000` (reasoning models need the larger budget) |
   | `LANGFUSE_PUBLIC_KEY` | optional |
   | `LANGFUSE_SECRET_KEY` | optional |
   | `LANGFUSE_HOST` | optional, default `https://cloud.langfuse.com` |

   Secrets marked `sync: false` in `render.yaml` are prompted by the blueprint
   and are not stored in Git.
4. Wait for the build and the green health check, then copy the public URL
   (`https://<service-name>.onrender.com`).

## Smoke test

```bash
export URL=https://<service-name>.onrender.com

curl -fsS "$URL/api/health"
# expect "status":"ok" and "index_loaded":true

curl -fsS "$URL/api/sc/2.5.8"
# Target Size (Minimum) with W3C links

curl -N -X POST "$URL/api/chat" \
  -H 'Content-Type: application/json' \
  -d '{"question":"Каков минимальный размер цели нажатия?"}'

curl -N -X POST "$URL/api/chat" \
  -H 'Content-Type: application/json' \
  -d '{"question":"Яка мінімальна цільова область дотику?"}'

curl -N -X POST "$URL/api/chat" \
  -H 'Content-Type: application/json' \
  -d '{"question":"How do I configure a PostgreSQL cluster?"}'
# expect a refusal (off-topic)
```

Open `$URL/` to check that the built SPA loads. The first request after a
redeploy can take ~20–60 s while the container starts and loads the index.

## Updates

Every push to `main` triggers a new Docker build (`autoDeploy: true`). Secrets
stay in Render; `.env` is excluded from the build context by `.dockerignore`.
