"""Run from aion-chat with python test_schedule_isolated.py. No app startup."""
import ast
import asyncio
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
import runpy

import aiosqlite
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from calendar_store import ensure_calendar_schema

ROOT = Path(__file__).resolve().parent

async def check(path):
    def connect():
        return aiosqlite.connect(path)

    source = (ROOT / "database.py").read_text(encoding="utf-8")
    schema = next(n.value for n in ast.walk(ast.parse(source))
                  if isinstance(n, ast.Constant) and isinstance(n.value, str)
                  and n.value.strip().startswith("CREATE TABLE IF NOT EXISTS schedules ("))
    async with connect() as db:
        await db.execute(schema)
        await db.execute("ALTER TABLE schedules ADD COLUMN origin TEXT DEFAULT 'aion'")
        await db.execute("ALTER TABLE schedules ADD COLUMN origin_room_id TEXT DEFAULT ''")
        await ensure_calendar_schema(db)
        await db.commit()

    tree = ast.parse((ROOT / "schedule.py").read_text(encoding="utf-8"))
    primary = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                   and ast.unparse(n.targets[0]) == "PRIMARY_SCHEDULE_SQL")
    manager = SimpleNamespace(broadcast=AsyncMock())
    substitutes = dict(database=SimpleNamespace(get_db=connect),
                       schedule=SimpleNamespace(PRIMARY_SCHEDULE_SQL=primary, get_schedule_origin_name=str),
                       ws=SimpleNamespace(manager=manager))
    with patch.dict("sys.modules", substitutes):
        routes = runpy.run_path(str(ROOT / "routes/schedule.py"))
    app = FastAPI()
    app.include_router(routes["router"])
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        url = "/api/schedules"
        data = dict(type="alarm", trigger_at="2030-04-12T09:00", content="demo")
        assert (await client.post(url, json={**data, "content":" "})).status_code == 422
        item = (await client.post(url, json=data)).raise_for_status().json()
        assert (await client.post(url, json=data)).json()["id"] == item["id"]
        target = url + "/" + item["id"]
        (await client.put(target, json={**data, "content":"edited"})).raise_for_status()
        rows = (await client.get(url+"?status=active")).json()
        assert len(rows) == 1 and rows[0]["content"] == "edited"
        assert (await client.delete(target)).json()["ok"]
        assert (await client.get(url+"?status=active")).json() == []
        assert (await client.get(url+"?status=history")).json()[0]["id"] == item["id"]
        assert (await client.put(target, json=data)).status_code == 404
        manager.broadcast.assert_awaited_with({"type":"schedule_changed"})

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        asyncio.run(check(Path(tmp) / "test.db"))
    print("Schedule integration passed")
