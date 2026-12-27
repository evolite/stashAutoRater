import os
import tempfile
import time
import unittest

import pending


class ManifestTest(unittest.TestCase):
    def test_the_plugin_file_declares_what_the_code_needs(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stashAutoRater.yml")) as handle:
            text = handle.read()
        for line in ("name: Stash Auto Rater", "version: ", "stashAutoRater.py", "- name: " + pending.TASK,
                     "mode: rateChanged", "delay_minutes:", "Scene.Update.Post"):
            self.assertIn(line, text)


class PendingTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name in ("PENDING", "GUARD", "WAITER"):
            setattr(pending, name, os.path.join(folder.name, name))

    def test_changes_are_collected_once(self):
        pending.add([("Scene", "1"), ("Scene", "2")], 60)
        pending.add([("Scene", "1"), ("Image", "1")], 60)
        self.assertEqual(pending.take(), [("Scene", "1"), ("Scene", "2"), ("Image", "1")])
        self.assertEqual(pending.take(), [])

    def test_waits_until_quiet_then_runs_once(self):
        ran = []
        pending.add([("Scene", "1")], 0.3)
        start = time.time()
        pending.wait(lambda: ran.append(time.time() - start))
        self.assertEqual(len(ran), 1)
        self.assertGreaterEqual(ran[0], 0.25)

    def test_nothing_waiting_runs_nothing(self):
        pending.wait(lambda: self.fail("ran"))


if __name__ == "__main__":
    unittest.main()
