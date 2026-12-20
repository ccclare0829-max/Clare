from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from routes.modern_frontend import mount_modern_frontend


def test_missing_frontend_keeps_backend_available(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("AION_MODERN_FRONTEND_DIR", raising=False)
    app = FastAPI()
    assert mount_modern_frontend(app, tmp_path) is False
    response = TestClient(app).get("/api/modern-frontend")
    assert response.status_code == 200
    assert response.json() == {"enabled": False, "url": ""}


def test_frontend_mount_is_opt_in_and_same_origin(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("AION_MODERN_FRONTEND_DIR", raising=False)
    root = tmp_path / "modern-frontend"
    root.mkdir()
    (root / "index.html").write_text("<h1>Clare & Xubai</h1>", encoding="utf-8")
    app = FastAPI()
    assert mount_modern_frontend(app, tmp_path) is True
    client = TestClient(app)
    assert client.get("/api/modern-frontend").json() == {"enabled": True, "url": "/modern/"}
    page = client.get("/modern/")
    assert page.status_code == 200
    assert "Clare & Xubai" in page.text


def test_configured_frontend_directory(tmp_path: Path, monkeypatch):
    root = tmp_path / "custom"
    root.mkdir()
    (root / "index.html").write_text("custom", encoding="utf-8")
    monkeypatch.setenv("AION_MODERN_FRONTEND_DIR", str(root))
    app = FastAPI()
    assert mount_modern_frontend(app, tmp_path) is True
    assert TestClient(app).get("/modern/").text == "custom"
