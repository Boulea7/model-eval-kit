import os
from pathlib import Path
import platform
import runpy
import subprocess
import sys
import tempfile


BASE = "2b2271efad99f2d756b6066883c389a68caee2e4"
FIX = "0eefef1b40e6e088ea55b1343522288f4017125b"
TEST = "tests/test_windows_cli.py"
RUNNER = "skills/model-eval/run.py"
TASKS = "skills/model-eval/tasks.json"


def sample_command_line(call):
    executable = [sys.executable, "-c", "import sys; print(len(sys.argv[1]))"]
    model = {"type": "cli", "argv": [*executable, "{prompt}"]}
    assert call(model, "Résumé notes")[0] == str(len("Résumé notes"))
    prefix = len(subprocess.list2cmdline([*executable, "x"]).encode("utf-16-le")) // 2 - 1
    length = 32766 - prefix
    assert call(model, "x" * length)[0] == str(length)
    for prompt in ("x" * (length + 1), "🌱" * 17000):
        try:
            call(model, prompt)
        except ValueError as error:
            assert "stdin" in str(error), error
        else:
            raise AssertionError("An oversized Windows prompt was accepted")
    print("Verified short Unicode, 32766/32767 UTF-16 units, and non-BMP prompt text.")


def run_fixture(sha):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for path, revision in [(RUNNER, sha), (TASKS, sha), (TEST, FIX), ("tests/__init__.py", FIX)]:
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(subprocess.check_output(["git", "show", revision + ":" + path]))
        env = {key: os.environ[key] for key in ("SystemRoot", "WINDIR", "COMSPEC", "PATH",
               "PATHEXT", "TEMP", "TMP", "USERPROFILE", "LOCALAPPDATA") if key in os.environ}
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        result = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "-v",
                                 "tests.test_windows_cli"], cwd=root, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                encoding="utf-8", timeout=90)
        print(sha, result.stdout, flush=True)
        if sha == BASE:
            assert result.returncode == 1, result.returncode
            assert "WinError 2]" in result.stdout and "WinError 206]" in result.stdout
            assert "failures=1, errors=1" in result.stdout
        else:
            assert result.returncode == 0 and "Ran 3 tests" in result.stdout
            sample_command_line(runpy.run_path(str(root / RUNNER))["call"])


if __name__ == "__main__":
    assert os.name == "nt"
    print(platform.platform(), sys.version, flush=True)
    run_fixture(BASE)
    run_fixture(FIX)
