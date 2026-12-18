"""Optional same-origin mount for the Clare × Xubai modern frontend."""

from __future__ import annotations

from os import getenv
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles


def resolve_modern_frontend_dir(base_dir: Path) -> Path:
    configured = getenv("AION_MODERN_FRONTEND_DIR", "").strip()
    return Path(configured).expanduser().resolve() if configured else (base_dir / "modern-frontend").resolve()


def mount_modern_frontend(app: FastAPI, base_dir: Path) -> bool:
    root = resolve_modern_frontend_dir(base_dir)
    enabled = (root / "index.html").is_file()

    @app.get("/api/modern-frontend")
    async def modern_frontend_status():
        return {"enabled": enabled, "url": "/modern/" if enabled else ""}

    if enabled:
        app.mount(
            "/modern",
            StaticFiles(directory=str(root), html=True),
            name="modern-frontend",
        )
    return enabled
