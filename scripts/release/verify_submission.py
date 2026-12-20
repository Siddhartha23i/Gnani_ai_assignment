"""Verify private Speech Atlas release ZIPs in place, without loading models."""
import argparse
from collections import defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import re
import wave
import zipfile

CANDIDATES = 973
TRAINING = 951
FLAGGED = 22
RESERVED = 204
REVIEW = 5632
PREFIX = "all-clips/"
SHARED_FIELDS = ("file_name", "source", "source_sha256", "speaker_id",
                 "clip_sha256", "duration", "human_verified")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def manifest(z, name):
    rows = {}
    for line, raw in enumerate(z.read(name).splitlines(), 1):
        row = json.loads(raw)
        require(isinstance(row, dict), f"{name}:{line} expected a record")
        key = row["id"]
        require(isinstance(key, str) and key.strip(), f"{name}:{line} invalid ID")
        require(key not in rows, f"{name}:{line} duplicate clip ID")
        rows[key] = row
    return rows


def check_split(z, rows):
    require("dashboard.html" in z.namelist(), "Missing dashboard.html")
    train = manifest(z, PREFIX + "train.jsonl")
    flagged = manifest(z, PREFIX + "review-first.jsonl")
    require(len(train) == TRAINING and len(flagged) == FLAGGED,
            f"Expected {TRAINING} training and {FLAGGED} review-first records")
    require(train.keys().isdisjoint(flagged), "Overlapping training and review-first IDs")
    selected = train | flagged
    require(selected.keys() == {k for k, r in rows.items() if r["route"] == "silver"},
            "Candidate IDs disagree with training and review-first manifests")
    for key, row in selected.items():
        require(rows[key] == row, f"{key}: split record differs from metadata")
        require(row["needs_review"] is (key in flagged)
                and row["default_training"] is (key in train)
                and row["split"] == ("train" if key in train else "review_first"),
                f"{key}: inconsistent training flags")


def check_audio(z, prefix, row):
    key = row["id"]
    data = z.read(prefix + row["file_name"])
    require(hashlib.sha256(data).hexdigest() == row["clip_sha256"],
            f"{key}: clip SHA-256 mismatch")
    with wave.open(io.BytesIO(data)) as audio:
        require((audio.getnchannels(), audio.getframerate(), audio.getsampwidth())
                == (1, 16000, 2), f"{key}: expected mono 16 kHz PCM16 WAV")
        frames = audio.getnframes()
        require(frames > 0 and len(audio.readframes(frames)) == frames * 2,
                f"{key}: empty or truncated WAV")
        require(math.isfinite(row["duration"]) and row["duration"] > 0
                and abs(frames / 16000 - row["duration"]) < .001,
                f"{key}: duration differs from WAV")
    if prefix or "sample_rate" in row:
        require(row["sample_rate"] == 16000, f"{key}: invalid sample_rate")


def inspect(path, count, prefix):
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            require(len(names) == len(set(names)), "Duplicate ZIP entries")
            rows = manifest(z, prefix + "metadata.jsonl")
            require(len(rows) == count, f"Expected {count} records, found {len(rows)}")
            require(len({r["clip_sha256"] for r in rows.values()}) == count,
                    "Duplicate clip hash")
            if prefix:
                check_split(z, rows)
            for key, row in rows.items():
                require(re.fullmatch(r"[0-9a-f]{64}", row["source_sha256"]),
                        f"{key}: invalid source SHA-256")
                check_audio(z, prefix, row)
            print(f"{path.name}: {count} clips checked")
            return rows
    except (KeyError, TypeError, ValueError, OSError, EOFError, wave.Error,
            zipfile.BadZipFile, RuntimeError) as exc:
        raise ValueError(f"{path.name}: {type(exc).__name__}: {exc}") from exc


def check_candidates(rows):
    ranges = defaultdict(list)
    for key, row in rows.items():
        require(row["text"].strip() and row["speaker_id"] and row["language"]
                and row["language"] != "und" and row["validator_text"].strip(),
                f"{key}: incomplete candidate labels")
        require(0 <= row["independent_difference"] <= row["validator_threshold"] <= .25,
                f"{key}: invalid validator score or threshold")
        start, end = row["source_start"], row["source_end"]
        spans = ranges[row["source_sha256"], row["channel"]]
        require(0 <= start < end and not any(start < b and end > a for a, b in spans),
                f"{key}: invalid or overlapping source interval")
        spans.append((start, end))


def check_holdout(candidates, held):
    require(len(held) == RESERVED, f"Expected {RESERVED} reserved records, found {len(held)}")
    require(candidates.keys().isdisjoint(held), "Candidate and evaluation IDs overlap")
    for field in ("source_sha256", "clip_sha256"):
        values = {r[field] for r in candidates.values()}
        require(values.isdisjoint(r[field] for r in held.values()),
                f"Training and evaluation overlap on {field}")


def verify(root):
    root = Path(root)
    for filename in ("ASR-TRAINING-DATASET.ZIP", "ASR-Training-Dataset.zip", "Candidates-973.zip"):
        archive = root / filename
        if archive.exists():
            break
    review_path = root / "Review-all.zip"
    test_path = root / "Test-204.zip"
    require(archive.is_file(), "Provide ASR-TRAINING-DATASET.ZIP")
    require(review_path.exists() or test_path.exists(),
            "Missing evaluation evidence. Provide Review-all.zip or Test-204.zip.")
    candidates = inspect(archive, CANDIDATES, PREFIX)
    check_candidates(candidates)
    reserved = None
    if review_path.exists():
        rows = inspect(review_path, REVIEW, PREFIX)
        require({k: r for k, r in rows.items() if r["route"] == "silver"} == candidates,
                "Review-all.zip: candidate metadata differs from the training archive")
        reserved = {k: r for k, r in rows.items() if r["route"] == "reserved"}
        check_holdout(candidates, reserved)
        mode = "submission (embedded evaluation)"
    if test_path.exists():
        test = inspect(test_path, RESERVED, "")
        check_holdout(candidates, test)
        mode = "training and standalone evaluation only"
        if reserved is not None:
            require(test.keys() == reserved.keys(), "Reserved IDs differ from Test-204.zip")
            mode = "complete"
        for key, row in test.items():
            require(row["split"] == "test" and row["needs_reference"] is True,
                    f"{key}: invalid Test-204.zip reservation")
            if reserved is not None:
                for field in SHARED_FIELDS:
                    require(row[field] == reserved[key][field],
                            f"{key}: evaluation archives disagree on {field}")
    return mode


def main(root):
    try:
        mode = verify(root)
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError(f"Missing or malformed release metadata: {exc}") from exc
    print(f"PASS ({mode}). No source or clip hash overlap between candidates and evaluation.")
    return mode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    try:
        main(parser.parse_args().folder)
    except ValueError as exc:
        parser.error(str(exc))
