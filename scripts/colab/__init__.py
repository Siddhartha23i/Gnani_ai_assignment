"""Local tools for preparing and importing optional Colab jobs."""
import json
from pathlib import Path

from src import REPO_ROOT

# Keep flat archive names for the pilot notebook and historical checkpoint tags.
TRANSCRIBE_SOURCE = REPO_ROOT / "src/transcription/transcribe.py"
INDIC_SOURCES = (
    TRANSCRIBE_SOURCE,
    REPO_ROOT / "src/validation/validate.py",
    REPO_ROOT / "src/transcription/indic.py",
)


def load_template():
    path = Path("notebooks/compare_gpu.ipynb")
    if not path.is_file():
        raise FileNotFoundError(
            f"Restore the original {path.as_posix()} under the repository root "
            "and run from that root. See scripts/colab/README.md."
        )
    notebook = json.loads(path.read_text(encoding="utf8"))
    cells = notebook.get("cells", [])
    if (not isinstance(notebook.get("metadata"), dict)
            or [cell.get("cell_type") for cell in cells] != ["markdown", "code", "code", "code"]
            or any("source" not in cell for cell in cells)):
        raise ValueError(f"Restore the original four-cell template at {path}")
    return notebook


def check_inputs(paths):
    for path in paths:
        if not Path(path).is_file():
            raise FileNotFoundError(f"Missing Colab packaging input: {path}")
