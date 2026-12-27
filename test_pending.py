import os
import tempfile
import time
import unittest

import pending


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
