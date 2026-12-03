import json
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


RUNNER = Path(__file__).resolve().parents[1] / "skills" / "model-eval"
FAKE_CLI = """\
import os
import sqlite3
import sys
import time

sys.stdin.read()
model = os.environ["FAKE_MODEL"]
db = sqlite3.connect(sys.argv[1], isolation_level=None)
db.execute("INSERT INTO events VALUES (?, 1)", (model,))
# Hold the first four calls open until all four have recorded their arrival.
deadline = time.monotonic() + 5
while db.execute("SELECT count(*) FROM events WHERE change = 1").fetchone()[0] < 4:
    if time.monotonic() >= deadline:
        break
    time.sleep(0.01)
db.execute("INSERT INTO events VALUES (?, -1)", (model,))
db.close()
print("0")
"""


class TestJobs(unittest.TestCase):
    def test_parallel_calls_per_model(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for filename in ("run.py", "tasks.json"):
                shutil.copy(RUNNER / filename, root / filename)
            tasks = json.loads((root / "tasks.json").read_text(encoding="utf-8"))["tasks"]
            basic_count = sum(task.get("tier", "basic") == "basic" for task in tasks)
            traces = root / "traces.sqlite"
            with closing(sqlite3.connect(traces)) as db:
                db.execute("CREATE TABLE events (model TEXT, change INTEGER)")
            fake = root / "fake.py"
            fake.write_text(FAKE_CLI)
            models = {
                name: {"type": "cli", "argv": [sys.executable, str(fake), str(traces)],
                       "env": {"FAKE_MODEL": name}}
                for name in ("left", "right")
            }
            (root / "models.json").write_text(json.dumps(models))
            subprocess.run(
                [sys.executable, "-X", "utf8", str(root / "run.py"), "--only", "left,right",
                 "--tier", "basic", "--jobs", "2"],
                check=True, stdout=subprocess.DEVNULL, timeout=45,
            )

            with closing(sqlite3.connect(traces)) as db:
                events = db.execute("SELECT model, change FROM events ORDER BY rowid").fetchall()
            active = dict.fromkeys(models, 0)
            peak = active.copy()
            both_pools_full = False
            for name, change in events:
                active[name] += change
                peak[name] = max(peak[name], active[name])
                if all(count == 2 for count in active.values()):
                    both_pools_full = True
            for name in models:
                self.assertEqual(events.count((name, 1)), basic_count, name)
                self.assertEqual(active[name], 0, name)
                self.assertEqual(peak[name], 2, name)
            self.assertTrue(both_pools_full)
