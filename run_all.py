"""CancelScope: run the whole pipeline in order with one command. python run_all.py Writes run.log and stops at the first script that fails."""

import subprocess
import sys
from pathlib import Path

LOG_FILE = Path("run.log")
STEPS = ["check_data.py", "eda.py", "evidence.py"]


def main():
    lines = []
    for step in STEPS:
        header = f"\n{'=' * 78}\n{step}\n{'=' * 78}"
        print(header)
        lines.append(header)
        result = subprocess.run([sys.executable, step], capture_output=True, text=True)
        print(result.stdout, end="")
        lines.append(result.stdout)
        if result.returncode != 0:
            print(result.stderr, end="")
            lines.append(result.stderr)
            LOG_FILE.write_text("\n".join(lines))
            print(f"\n{step} failed with exit code {result.returncode}; {LOG_FILE} holds the output")
            sys.exit(result.returncode)
    LOG_FILE.write_text("\n".join(lines))
    print(f"\nall three steps finished; {LOG_FILE} holds the full output")


if __name__ == "__main__":
    main()
