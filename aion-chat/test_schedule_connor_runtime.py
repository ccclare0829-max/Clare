import sqlite3
import unittest

from schedule import PRIMARY_SCHEDULE_SQL, ScheduleManager, process_schedule_commands


class SingleCompanionScheduleTests(unittest.IsolatedAsyncioTestCase):
    def test_filter_preserves_user_primary_and_legacy_unassigned_rows(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE schedules(origin TEXT)")
        db.executemany("INSERT INTO schedules VALUES (?)",
                       [(v,) for v in ("user", "aion", None, "", "connor", " Connor ")])
        rows = db.execute(f"SELECT origin FROM schedules WHERE {PRIMARY_SCHEDULE_SQL} ORDER BY rowid")
        self.assertEqual([r[0] for r in rows], ["user", "aion", None, ""])
        self.assertEqual(db.execute("SELECT count(*) FROM schedules").fetchone()[0], 6)

    async def test_retired_calls_exit_before_database_and_model_access(self):
        manager = ScheduleManager()
        await manager._fire_alarm({"origin": "connor"})
        await manager._fire_monitor({"origin": " Connor "})
        await manager.fire_app_supervision_checkpoint(
            {"roleId": "connor"}, event_id="unused", checkpoint_minutes=1)
        raw = "[Alarm:2030-08-07T12:35|legacy]"
        self.assertEqual(await process_schedule_commands(raw, origin="connor"), raw)
