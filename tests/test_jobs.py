import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


RUNNER = Path(__file__).resolve().parents[1] / "skills" / "model-eval"
FAKE_CLI = """\
import os
import sys
import tempfile
import time
from pathlib import Path

sys.stdin.read()
start = time.monotonic_ns()
traces = Path(sys.argv[1])
with tempfile.NamedTemporaryFile(
    "w", dir=traces, prefix=os.environ["FAKE_MODEL"] + "-", delete=False
) as record:
    # Hold the first four calls open so their overlap is observable even on slow hosts.
    deadline = time.monotonic() + 5
    while len(list(traces.iterdir())) < 4 and time.monotonic() < deadline:
        time.sleep(0.01)
    record.write(f"{start} {time.monotonic_ns()}")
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
            traces = root / "traces"
            traces.mkdir()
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

            spans = {}
            for name in models:
                spans[name] = [
                    tuple(map(int, record.read_text().split()))
                    for record in traces.glob(f"{name}-*")
                ]
                self.assertEqual(len(spans[name]), basic_count, name)
                peak = max(sum(start <= instant < end for start, end in spans[name])
                           for instant, _ in spans[name])
                self.assertEqual(peak, 2, name)
            self.assertTrue(any(
                left_start < right_end and right_start < left_end
                for left_start, left_end in spans["left"]
                for right_start, right_end in spans["right"]
            ))
