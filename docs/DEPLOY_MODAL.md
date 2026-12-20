# Deploy on Modal (free, no card, scale-to-zero)

## Live demo

- **URL:** <https://nickybondarinno--wcag-assistant-api.modal.run>
- **App:** `wcag-assistant` (workspace `nickybondarinno`, Modal 1.7.1)
- **Deployed:** 2026-12-20
- **Verified:** `/api/health` reports `index_loaded:true`, the SPA loads at `/`,
  `/api/sc/2.5.8` returns Target Size (Minimum), and `/api/chat` streams RU/UA
  answers with citations plus an off-topic refusal. Smoke-test commands are in
  [`DEPLOY_ORACLE.md`](DEPLOY_ORACLE.md#6-smoke-test).

Modal's Starter plan is **$0/month + compute**, includes **$30/month of free
compute credits**, and does not require a credit card. Containers sleep when
idle (`min_containers=0`) and start on the next request.

The app needs ~1.04 GiB RAM. At 1 physical core (2 vCPU) + 2 GiB, compute costs
about `$0.0000175/sec`:

- 1000 cold starts × 30 s ≈ **$0.53/month**
- 1 hour of active traffic ≈ **$0.06**

That is comfortably inside the $30 monthly credit. Set a workspace budget and
spend limit in Modal to hard-stop before any paid overage.

## One-time setup

1. Sign up at <https://modal.com/signup> (GitHub/Google/email, **no card**).
2. Ask the agent to finish; it runs `modal token new` (opens a browser tab to
   authorize the CLI) and then deploys.

## Manual deploy

```bash
# after modal auth
modal deploy deploy/modal_app.py
```

The wrapper builds the repository `Dockerfile` with
`modal.Image.from_dockerfile`, injects the `wcag-assistant-env` Modal Secret, and
serves `wcag_assistant.api.main.create_app()` through `@modal.asgi_app()`.

Create or update that Secret from `.env` when app env vars change:

```bash
modal secret create wcag-assistant-env --from-dotenv .env --force
```

GitHub Actions deploys automatically on pushes to `main` after the Python,
frontend and Docker jobs pass, using the `MODAL_TOKEN_ID` and
`MODAL_TOKEN_SECRET` repository secrets.

## Notes

- The image bakes the index and model caches, same as the Docker image.
- Scale-to-zero means the first request after idle is slower (container start +
  pipeline init); `scaledown_window=300` keeps it warm for 5 minutes after use.
- Secrets stay in Modal; `.env` is not committed or baked into the image.
- Do not use Modal's Model APIs (billed per token separately); the app only uses
  the LLM provider configured in `.env`.
