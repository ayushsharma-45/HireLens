"""HireLens entry point for Streamlit Community Cloud and local use."""

import os
import sys
from pathlib import Path

# Keep CPU use reasonable on small hosts. Respect explicit operator settings.
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
app_path = str(Path(__file__).resolve().parent / "app")
if app_path not in sys.path:
    sys.path.insert(0, app_path)

from app import run  # noqa: E402

if __name__ == "__main__":
    run()
