from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

from routes import autonomy as routes


class AutonomyRouteTests(IsolatedAsyncioTestCase):
    async def test_actor_routes_only_expose_the_single_companion(self):
        with patch.object(routes, "autonomy_status_payload", new=AsyncMock(return_value={"roles": []})), \
             patch.object(routes, "idle_autonomy_mgr") as manager:
            payload = await routes.read_autonomy_status()
            self.assertEqual([], payload["roles"])
            self.assertFalse(any(item["key"] in {"role_chat", "peer_dm"} for item in payload["actions"]))
            with self.assertRaises(Exception):
                routes._actor("connor")

    async def test_aion_actor_is_allowed(self):
        self.assertEqual("aion", routes._actor("aion"))
