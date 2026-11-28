#!/usr/bin/env python3
"""Unit tests for Dashboard.md push failure alarm in ledger_sync.py."""
import importlib.util
import os
import shutil
import tempfile
import unittest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
LEDGER_SYNC = os.path.join(REPO_ROOT, '.agent', 'scripts', 'ledger_sync.py')


def load_ledger_sync(base_dir):
    spec = importlib.util.spec_from_file_location('ledger_sync_alarm_test', LEDGER_SYNC)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.BASE_DIR = base_dir
    return mod


class PushAlarmTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='psb-push-alarm-')
        self.dash = os.path.join(self.tmp, 'Dashboard.md')
        with open(self.dash, 'w', encoding='utf-8') as f:
            f.write('# Project Dashboard\n\n## Today\n- item\n')
        self.mod = load_ledger_sync(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_below_threshold_does_not_write_alarm(self):
        self.mod.update_dashboard_push_alarm(2, 'network error', threshold=3)
        content = open(self.dash, encoding='utf-8').read()
        self.assertNotIn('LEDGER_SYNC_ALARM_START', content)

    def test_at_threshold_writes_and_updates_then_clears(self):
        self.mod.update_dashboard_push_alarm(3, 'auth failed', threshold=3)
        content = open(self.dash, encoding='utf-8').read()
        self.assertIn('LEDGER_SYNC_ALARM_START', content)
        self.assertIn('gagal 3x berturut-turut', content)
        self.assertIn('auth failed', content)

        # Updating count replaces in-place without duplicating
        self.mod.update_dashboard_push_alarm(4, 'still failing', threshold=3)
        content2 = open(self.dash, encoding='utf-8').read()
        self.assertEqual(content2.count('LEDGER_SYNC_ALARM_START'), 1)
        self.assertIn('gagal 4x berturut-turut', content2)

        # Recovery clears the banner cleanly
        self.mod.update_dashboard_push_alarm(0, None, threshold=3)
        content3 = open(self.dash, encoding='utf-8').read()
        self.assertNotIn('LEDGER_SYNC_ALARM_START', content3)
        self.assertEqual(content3, '# Project Dashboard\n\n## Today\n- item\n')


if __name__ == '__main__':
    unittest.main()
