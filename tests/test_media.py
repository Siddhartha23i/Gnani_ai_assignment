"""Keep private media out of Git on case-sensitive filesystems."""
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import wave
import zipfile

from src.pipeline import FORMATS, stage


class MediaExclusions(unittest.TestCase):
    @unittest.skipUnless(shutil.which("git"), "Requires Git")
    def test_all_supported_formats_are_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["git", "init", "-q"], cwd=folder, check=True)
            shutil.copy(Path(__file__).resolve().parents[1] / ".gitignore", folder)
            paths = {
                "samples/clip" + suffix
                for ext in FORMATS | {".zip"}
                for suffix in (ext, ext.upper(), ext.title())
            }
            result = subprocess.run(
                ["git", "-c", "core.ignoreCase=false", "check-ignore", "-z", "--stdin"],
                cwd=folder, input="\0".join(sorted(paths)) + "\0",
                capture_output=True, text=True, check=True,
            )
            self.assertEqual(set(result.stdout.rstrip("\0").split("\0")), paths)


class ArchiveInput(unittest.TestCase):
    def test_mixed_case_zip_and_nested_wave(self):
        audio = io.BytesIO()
        with wave.open(audio, "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", ""))
            wav.writeframes(bytes(3200))
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            archive = root / "batch.ZiP"
            with zipfile.ZipFile(archive, "w") as bundle:
                bundle.writestr("calls/one.WaVe", audio.getvalue())
                bundle.writestr("notes.txt", "ignore")
            clip, notes = stage(archive, root)
            self.assertEqual(clip["original"], "calls/one.WaVe")
            self.assertEqual((root / "raw" / clip["source"]).read_bytes(), audio.getvalue())
            self.assertEqual(notes["skipped"], "unsupported_format")
