"""Speech Atlas batch processing and historical recovery."""
from pathlib import Path

# Models and shared resources stay here even when a batch changes directory.
REPO_ROOT = Path(__file__).resolve().parents[1]
