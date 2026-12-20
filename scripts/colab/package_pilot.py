"""Build a private pilot archive locally. This script never transfers it."""
import json
from zipfile import ZipFile
from src.transcription.transcribe import ROOT, read, select

import hashlib
from . import TRANSCRIBE_SOURCE, check_inputs


def main():
    rows = select(read(ROOT / "segments.jsonl"), "pilot")
    check_inputs([TRANSCRIBE_SOURCE])
    expected = {}
    for row in rows:
        path = ROOT / row["file"]
        if path.resolve().parent != (ROOT / "clips").resolve() or path.name != row["id"] + ".wav":
            raise ValueError(path)
        expected[row["id"]] = hashlib.sha256(path.read_bytes()).hexdigest()

    output = ROOT.parent / "asr"
    output.mkdir(parents=True, exist_ok=True)
    with ZipFile(output / "pilot-input.zip", "w") as z:
        z.write(TRANSCRIBE_SOURCE, TRANSCRIBE_SOURCE.name)
        z.writestr("outputs/speech/segments.jsonl", "".join(json.dumps(r)+"\n" for r in rows))
        for row in rows:
            z.write(ROOT / row["file"])
    (output / "expected-hashes.json").write_text(json.dumps(expected))


if __name__ == "__main__":
    main()
