"""Modal deployment wrapper.

Builds the same Dockerfile image used locally/Oracle, injects `.env` as a
Modal Secret, and serves the FastAPI app with scale-to-zero (sleeps when idle).
"""

import os

import modal

app = modal.App("wcag-assistant")

image = modal.Image.from_dockerfile("Dockerfile")

secret = modal.Secret.from_dotenv(".env") if modal.is_local() else modal.Secret.from_dict({})


def _build_asgi():
    if os.path.isdir("/app"):
        os.chdir("/app")
    from wcag_assistant.api.main import create_app

    return create_app()


@app.function(
    image=image,
    secrets=[secret],
    cpu=1.0,
    memory=2048,
    min_containers=0,
    max_containers=1,
    scaledown_window=300,
    timeout=300,
    startup_timeout=300,
    env={
        "FASTEMBED_CACHE_PATH": "/app/models/fastembed",
        "FLASHRANK_CACHE_DIR": "/app/models/flashrank",
        "FRONTEND_DIR": "frontend/dist",
    },
)
@modal.concurrent(max_inputs=8)
@modal.asgi_app()
def api():
    return _build_asgi()
