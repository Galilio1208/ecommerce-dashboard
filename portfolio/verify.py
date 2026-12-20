"""Rebuild the two case studies offline from the committed extracts."""
from pathlib import Path
from subprocess import run
import sys

ROOT = Path(__file__).resolve().parent


def verify(project, commands):
    for command in commands:
        print(f"[{project}] python {command}", flush=True)
        run([sys.executable, *command.split()], cwd=ROOT / project, check=True)


if __name__ == "__main__":
    verify("hospital-capacity-review", [
        "review.py", "dashboard.py", "powerbi/refresh.py --check",
        "-m unittest discover -s tests -v",
    ])
    verify("grid-peak-planning", [
        "analysis.py", "dashboard.py", "tableau/package.py", "-m unittest -v",
    ])
