"""Synthetic release archives. No assignment recordings or model files needed."""
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave
import zipfile

from scripts.release import verify_submission as verifier


def clip(number, route, rate=16000):
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setparams((1, 2, rate, rate, "NONE", ""))
        wav.writeframes(number.to_bytes(2, "little") * rate)
    data = buffer.getvalue()
    row = dict(id=str(number), file_name=f"audio/{number}.wav", route=route,
               clip_sha256=hashlib.sha256(data).hexdigest(),
               source_sha256=hashlib.sha256(str(number).encode()).hexdigest(),
               source=f"sample-{number}", speaker_id="speaker", channel=0,
               source_start=0, source_end=rate, duration=1, sample_rate=rate,
               human_verified=False)
    if route == "silver":
        row.update(text="example", validator_text="example", language="en",
                   independent_difference=0, validator_threshold=.20,
                   needs_review=number == 2, default_training=number != 2,
                   split="review_first" if number == 2 else "train")
    return row, data


def archive(path, records, standalone=False):
    prefix = "" if standalone else "all-clips/"
    with zipfile.ZipFile(path, "w") as z:
        def manifest(name, rows):
            z.writestr(prefix + name, "".join(json.dumps(r) + "\n" for r in rows))

        rows = [r for r, _ in records]
        manifest("metadata.jsonl", rows)
        if not standalone:
            z.writestr("dashboard.html", "review")
            manifest("train.jsonl", [r for r in rows if r.get("split") == "train"])
            manifest("review-first.jsonl", [r for r in rows if r.get("split") == "review_first"])
        for row, data in records:
            z.writestr(prefix + row["file_name"], data)


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.train = [clip(1, "silver"), clip(2, "silver")]
        self.held = clip(3, "reserved")
        self.extra = clip(4, "review")

    def write(self, review=True, test=False, legacy=False):
        name = "Candidates-973.zip" if legacy else "ASR-Training-Dataset.zip"
        archive(self.root / name, self.train)
        if review:
            archive(self.root / "Review-all.zip", self.train + [self.held, self.extra])
        if test:
            row, audio = self.held
            record = {k: row[k] for k in verifier.SHARED_FIELDS}
            record.update(id=row["id"], split="test", needs_reference=True)
            archive(self.root / "Test-204.zip", [(record, audio)], standalone=True)

    def verify_fixture(self):
        # Only the fixture counts change. Exercise the real manifest, audio and leakage checks.
        with patch.multiple(verifier, CANDIDATES=2, TRAINING=1, FLAGGED=1, RESERVED=1, REVIEW=4):
            with redirect_stdout(io.StringIO()):
                return verifier.main(self.root)

    def test_production_counts_enforced(self):
        self.write()
        with self.assertRaisesRegex(ValueError, "Expected 973 records"):
            verifier.main(self.root)

    def test_complete(self):
        self.write(test=True)
        self.assertEqual(self.verify_fixture(), "complete")

    def test_embedded(self):
        self.write()
        self.assertIn("embedded", self.verify_fixture())

    def test_original_pair(self):
        self.write(review=False, test=True, legacy=True)
        self.assertIn("standalone", self.verify_fixture())

    def test_no_evidence(self):
        self.write(review=False)
        with self.assertRaisesRegex(ValueError, "Missing evaluation evidence"):
            self.verify_fixture()

    def test_missing_reserved(self):
        self.held[0]["route"] = "review"
        self.write()
        with self.assertRaisesRegex(ValueError, "reserved records"):
            self.verify_fixture()

    def test_bad_hash(self):
        self.held[0]["clip_sha256"] = "0" * 64
        self.write()
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.verify_fixture()

    def test_duplicate_audio(self):
        self.train[1][0]["clip_sha256"] = self.train[0][0]["clip_sha256"]
        self.write()
        with self.assertRaisesRegex(ValueError, "Duplicate clip hash"):
            self.verify_fixture()

    def test_source_leakage(self):
        self.held[0]["source_sha256"] = self.train[0][0]["source_sha256"]
        self.write()
        with self.assertRaisesRegex(ValueError, "overlap on source_sha256"):
            self.verify_fixture()

    def test_clip_leakage(self):
        row, _ = self.held
        row["clip_sha256"] = self.train[0][0]["clip_sha256"]
        self.held = row, self.train[0][1]
        self.write(review=False, test=True)
        with self.assertRaisesRegex(ValueError, "overlap on clip_sha256"):
            self.verify_fixture()

    def test_interval_overlap(self):
        self.train[1][0]["source_sha256"] = self.train[0][0]["source_sha256"]
        self.write()
        with self.assertRaisesRegex(ValueError, "overlapping source"):
            self.verify_fixture()

    def test_split_count(self):
        self.train[1][0]["split"] = "train"
        self.write()
        with self.assertRaisesRegex(ValueError, "review-first records"):
            self.verify_fixture()

    def test_split_flag(self):
        self.train[1][0]["default_training"] = True
        self.write()
        with self.assertRaisesRegex(ValueError, "training flags"):
            self.verify_fixture()

    def test_bad_audio_format(self):
        self.held = clip(3, "reserved", 8000)
        self.write()
        with self.assertRaisesRegex(ValueError, "16 kHz"):
            self.verify_fixture()

    def test_bad_duration(self):
        self.held[0]["duration"] = 2
        self.write()
        with self.assertRaisesRegex(ValueError, "duration"):
            self.verify_fixture()

    def test_candidate_mismatch(self):
        self.write()
        self.train[0][0]["text"] = "changed"
        archive(self.root / "ASR-Training-Dataset.zip", self.train)
        with self.assertRaisesRegex(ValueError, "candidate metadata"):
            self.verify_fixture()

    def test_test_archive_mismatch(self):
        self.write(test=True)
        self.held[0]["speaker_id"] = "other"
        archive(self.root / "Review-all.zip", self.train + [self.held, self.extra])
        with self.assertRaisesRegex(ValueError, "disagree on speaker_id"):
            self.verify_fixture()

    def test_imports_are_read_only(self):
        code = """
from scripts.release import build_baseline, build_release, verify_submission
from evaluation import audit, evaluate, evaluate_holdout
"""
        root = Path(__file__).resolve().parents[1]
        subprocess.run([sys.executable, "-B", "-c", code], cwd=self.root,
                       env=dict(os.environ, PYTHONPATH=str(root)), check=True)
        self.assertEqual(list(self.root.iterdir()), [])
