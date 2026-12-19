"""
Starts the playout under the process watchdog (P1-9).

    .venv\\Scripts\\python.exe run_watchdog.py [main_qml.py arguments]

If the playout crashes it is restarted (2, 4, 8 ... 30 s) and resumes the item
that was on air (data/resume_state.json). Closing the app normally (exit 0)
ends the watchdog. More than 5 crashes in 10 minutes: it gives up and leaves
the evidence in data/logs/playout.log.
"""

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from src.utils.process_watchdog import run  # noqa: E402

if __name__ == "__main__":
    sys.exit(run([sys.executable, os.path.join(ROOT, "main_qml.py"), *sys.argv[1:]]))
