"""Regenerate the static page served by Vercel."""
from pathlib import Path

from .server import HTML


def main():
    site = Path(__file__).resolve().parents[1] / "public"
    assert b'/*DATA*/' not in HTML and b'<b>951</b>' in HTML
    site.mkdir(exist_ok=True)
    (site / "index.html").write_bytes(HTML)


if __name__ == "__main__":
    main()
