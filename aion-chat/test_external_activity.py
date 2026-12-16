import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch


class ExternalActivityTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        import external_activity as activity
        self.activity = activity
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = patch.object(activity, 'PATH', Path(self.tmp.name)/'activity.db')
        self.path.start()
        self.addCleanup(self.path.stop)

    def save(self, actor='aion', channel='group', now=None, **kw):
        now = now or time.time()
        return self.activity.save_summary(actor, 'external-platform', channel, '朋友群', '一起聊兔子。',
            source_start=now-30, updated_at=now, generation=self.activity.settings()['generation'], **kw)

    async def test_role_isolation_expiry_and_switch_generation(self):
        now=time.time()
        self.save(now=now)
        self.assertIn('兔子',await self.activity.recent_context('aion',now=now))
        self.assertEqual(await self.activity.recent_context('connor',now=now),'')
        self.assertEqual(await self.activity.recent_context('aion',now=now+3601),'')
        old=self.activity.settings()['generation']
        self.activity.configure(False)
        self.assertEqual(await self.activity.recent_context('aion'),'')
        self.activity.configure(True)
        self.assertFalse(self.activity.save_summary('aion','external-platform','group','群','迟到的摘要',
            source_start=now,updated_at=now,generation=old))
        self.assertFalse(self.activity.save_summary('aion','external-platform','old','群','过期素材',
            source_start=now-7201,updated_at=now,generation=self.activity.settings()['generation']))

    async def test_context_is_bounded_and_owner_presence_is_not_direct_interaction(self):
        now=time.time()
        for i in range(6):
            self.save(channel=str(i),now=now-i)
        self.activity.touch_owner('aion','external-platform','0',direct=False,at=now)
        self.assertEqual(self.activity.last_interaction('aion',now=now),0)
        self.activity.touch_owner('aion','external-platform','0',direct=True,at=now)
        self.assertEqual(self.activity.last_interaction('aion',now=now),now)
        self.assertEqual(self.activity.last_interaction('aion',now=now+3610),now)
        self.assertEqual(await self.activity.recent_context('aion',now=now+3610),'')
        self.assertEqual(self.activity.last_interaction('connor',now=now),0)
        context=await self.activity.recent_context('aion',now=now)
        self.assertLessEqual(len(context),700)
        self.assertEqual(context.count('朋友群'),3)
        self.assertIn('直接交流',context)

    async def test_unavailable_cache_does_not_block_context(self):
        import sqlite3
        self.save()
        with patch.object(self.activity,'connection',side_effect=sqlite3.OperationalError('locked')):
            self.assertEqual(await self.activity.recent_context('aion'),'')
            self.assertEqual(self.activity.last_interaction('aion'),0)
