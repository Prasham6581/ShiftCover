import sqlite3
import tempfile
import unittest
from pathlib import Path
from app import candidates, connect, transfer


def first_shift(db):
    return db.execute("SELECT * FROM shifts WHERE id=1").fetchone()


class CoverTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        self.addCleanup(self.db.close)
        self.shift = first_shift(self.db)

    def status(self, name):
        return next(r["status"] for r in candidates(self.db, 1) if r["name"] == name)

    def test_fewest_hours_first(self):
        choices = [r["name"] for r in candidates(self.db, 1) if r["status"] == "Eligible"]
        self.assertEqual(choices, ["Sam", "Maya"])

    def test_exclude_current_owner(self):
        self.assertNotIn("Alex", [r["name"] for r in candidates(self.db, 1)])

    def test_class_conflict(self):
        self.assertEqual(self.status("Ari"), "In class")

    def test_work_conflict(self):
        self.assertEqual(self.status("Kai"), "Already working")

    def test_training(self):
        self.assertEqual(self.status("Jules"), "Missing training")

    def test_hour_budget(self):
        self.assertEqual(self.status("Noor"), "Over hour budget")
        self.db.execute("UPDATE workers SET max_minutes=420 WHERE name='Noor'")
        self.assertEqual(self.status("Noor"), "Eligible")

    def test_boundary_and_one_minute_overlap(self):
        self.assertEqual(self.status("Sam"), "Eligible")
        self.db.execute("UPDATE classes SET finish=17*60+1 WHERE worker_id=3")
        self.assertEqual(self.status("Sam"), "In class")

    def test_block_invalid_transfer(self):
        with self.assertRaises(ValueError):
            transfer(self.db, self.shift, 4)
        self.assertEqual(first_shift(self.db)["worker_id"], 1)

    def test_transfer_changes_total_and_history(self):
        transfer(self.db, self.shift, 3)
        totals = dict(self.db.execute("SELECT name,minutes FROM workload"))
        self.assertEqual((totals["Alex"], totals["Sam"]), (0, 300))
        log = self.db.execute("SELECT old_worker,new_worker FROM changes").fetchone()
        self.assertEqual(tuple(log), (1, 3))

    def test_recheck_after_candidate_becomes_busy(self):
        with self.db:
            self.db.execute("INSERT INTO classes VALUES(3,'Fri',1100,1130)")
        with self.assertRaises(ValueError):
            transfer(self.db, self.shift, 3)

    def test_two_sessions_cannot_claim_same_revision(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "temp.db"
            first, second = connect(path), connect(path)
            try:
                view1, view2 = first_shift(first), first_shift(second)
                transfer(first, view1, 3)
                with self.assertRaisesRegex(ValueError, "Schedule changed"):
                    transfer(second, view2, 2)
                self.assertEqual(first_shift(second)["worker_id"], 3)
                self.assertEqual(second.execute("SELECT COUNT(*) FROM changes").fetchone()[0], 1)
            finally:
                first.close()
                second.close()

    def test_rollback_if_history_fails(self):
        self.db.execute("""CREATE TRIGGER simulate_failure BEFORE INSERT ON changes
                           BEGIN SELECT RAISE(ABORT, 'History unavailable'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            transfer(self.db, self.shift, 3)
        self.assertEqual(first_shift(self.db)["worker_id"], 1)
        self.assertEqual(first_shift(self.db)["revision"], 0)
