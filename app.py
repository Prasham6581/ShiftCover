"""Find a replacement for one shift. Python 3.9+, standard library only."""
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUERY = (ROOT / "candidates.sql").read_text(encoding="utf-8")


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='workers'").fetchone():
        db.executescript((ROOT / "week.sql").read_text(encoding="utf-8"))
    return db


def candidates(db, shift_id):
    return db.execute(QUERY, (shift_id,)).fetchall()


def transfer(db, shift, new_worker):
    # Take the write lock first. A second user may have changed this schedule.
    with db:
        db.execute("BEGIN IMMEDIATE")
        current = db.execute("SELECT revision FROM shifts WHERE id = ?", (shift["id"],)).fetchone()
        if current is None or current["revision"] != shift["revision"]:
            raise ValueError("Schedule changed. Review the new schedule first.")
        allowed = [row["id"] for row in candidates(db, shift["id"]) if row["status"] == "Eligible"]
        if new_worker not in allowed:
            raise ValueError("That worker cannot cover this shift.")
        db.execute("UPDATE shifts SET worker_id=?, revision=revision+1 WHERE id=?",
                   (new_worker, shift["id"]))
        db.execute("INSERT INTO changes(shift_id, old_worker, new_worker) VALUES (?,?,?)",
                   (shift["id"], shift["worker_id"], new_worker))


def clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def run(db):
    while True:
        print("\nSHIFT COVER   /   Fictional campus dining schedule")
        shifts = db.execute("""SELECT s.*, w.name FROM shifts s
                               JOIN workers w ON w.id=s.worker_id ORDER BY s.id""")
        by_id = {s["id"]: s for s in shifts}
        for s in by_id.values():
            print(f"{s['id']}  {s['day']}  {clock(s['start'])}-{clock(s['finish'])}  "
                  f"{s['role']:<10} {s['name']}")
        choice = input("\nShift number, H for history or Enter to quit > ").strip()
        if not choice:
            return
        if choice.lower() == "h":
            rows = db.execute("""SELECT c.shift_id, a.name, b.name, c.changed_at FROM changes c
                                 JOIN workers a ON a.id=c.old_worker
                                 JOIN workers b ON b.id=c.new_worker ORDER BY c.id""").fetchall()
            if not rows:
                print("No shifts have changed.")
            for number, old, new, when in rows:
                print(f"{when} UTC   Shift {number}   {old} -> {new}")
            continue
        try:
            shift = by_id[int(choice)]
            print("\nID  Worker      Hours booked   Status")
            rows = candidates(db, shift["id"])
            for row in rows:
                print(f"{row['id']:<4}{row['name']:<12}{row['minutes']/60:<15g}{row['status']}")
            if not any(r["status"] == "Eligible" for r in rows):
                print("No eligible replacement for this shift.")
                continue
            selected = input("\nAssign to worker ID or Enter to go back > ").strip()
            if selected:
                transfer(db, shift, int(selected))
                print("Shift reassigned. Press H at the next prompt to see history.")
        except KeyError:
            print("Choose a listed shift.")
        except (ValueError, sqlite3.OperationalError) as error:
            print("No changes made.", error)


if __name__ == "__main__":
    save = "--save" in sys.argv
    print("Saving to week.db" if save else "Practice mode. Changes disappear on exit.")
    db = connect(ROOT / "week.db" if save else ":memory:")
    try:
        run(db)
    except (EOFError, KeyboardInterrupt):
        print()
    finally:
        db.close()
