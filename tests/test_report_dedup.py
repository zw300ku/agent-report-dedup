import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))
from report_dedup import decide

FAIL = {"job": "x-post", "status": "no_op", "reason": "phone_browser_unavailable",
        "facts": {"queue_remaining": 5}}

class TestDedup(unittest.TestCase):
    def test_first_notifies(self):
        self.assertTrue(decide({}, dict(FAIL))["notify"])
    def test_exact_repeat_suppressed_and_counted(self):
        s = {}; decide(s, dict(FAIL))
        r = decide(s, dict(FAIL))
        self.assertFalse(r["notify"]); self.assertEqual(r["streak"], 2)
    def test_reason_change_notifies(self):
        s = {}; decide(s, dict(FAIL))
        r = decide(s, {**FAIL, "status": "blocked", "reason": "x_403"})
        self.assertTrue(r["notify"]); self.assertEqual(r["why"], "changed")
    def test_facts_change_notifies(self):
        s = {}; decide(s, dict(FAIL))
        r = decide(s, {**FAIL, "facts": {"queue_remaining": 4}})
        self.assertTrue(r["notify"])
    def test_recovery_notifies_with_previous_streak(self):
        s = {}; decide(s, dict(FAIL)); decide(s, dict(FAIL))
        r = decide(s, {"job": "x-post", "status": "ok", "reason": "", "facts": {"queue_remaining": 4}})
        self.assertEqual(r["why"], "recovered"); self.assertEqual(r["previous_streak"], 2)
    def test_persistent_failure_renotifies_at_threshold(self):
        s = {}; decide(s, dict(FAIL), repeat_threshold=3)
        self.assertFalse(decide(s, dict(FAIL), 3)["notify"])
        self.assertFalse(decide(s, dict(FAIL), 3)["notify"])
        r = decide(s, dict(FAIL), 3)
        self.assertTrue(r["notify"]); self.assertEqual(r["why"], "still_failing"); self.assertEqual(r["streak"], 4)
    def test_jobs_are_independent(self):
        s = {}; decide(s, dict(FAIL))
        self.assertTrue(decide(s, {**FAIL, "job": "mutual-follow"})["notify"])
    def test_ok_repeats_also_suppressed(self):
        s = {}; ok = {"job": "qdii", "status": "ok", "reason": "", "facts": {"nav": 2.78}}
        decide(s, dict(ok)); self.assertFalse(decide(s, dict(ok))["notify"])

if __name__ == "__main__":
    unittest.main()
