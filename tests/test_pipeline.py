import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import numpy as np
from src.transcription.indic import features,ctc
from evaluation.evaluate import edits
from src.validation.validate import screen
from tests import test_asr


class StandaloneColabTests(unittest.TestCase):
    def test_indic_sources_import_without_repository(self):
        from scripts.colab import INDIC_SOURCES

        # Match the flat Colab layout without downloading a notebook or models.
        with tempfile.TemporaryDirectory() as folder:
            files = [source.name for source in INDIC_SOURCES]
            self.assertCountEqual(files, ["transcribe.py", "validate.py", "indic.py"])
            for source in INDIC_SOURCES:
                shutil.copyfile(source, Path(folder) / source.name)
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            subprocess.run(
                [sys.executable, "-B", "-c", "import indic, validate, transcribe"],
                cwd=folder, env=env, check=True,
            )


class Pipeline(unittest.TestCase):
    def setUp(self):
        case=test_asr.TestScreen()
        case.setUp()
        self.r,self.p=case.r,case.p

    def test_baseline_cannot_override(self):
        other=dict(self.p,run='different',text='unrelated',language='en')
        result=screen(self.r,self.p,second=other,baseline_only=True)
        self.assertEqual(result['language'],'hi')
        self.assertEqual(result['decision'],'audit')
        self.assertGreater(result['comparison_distance'],.2)

    def test_silence_score(self):
        self.p['spans'][0]['no_speech']=.95
        self.assertEqual(screen(self.r,self.p)['decision'],'review')
        self.p['spans'][0]['logprob']=-1.5
        self.assertEqual(screen(self.r,self.p)['decision'],'retranscribe')

    def test_ctc_blank(self):
        lang=dict(ids=list(range(257)),tokens=['▁a']*256+['|'])
        self.assertEqual(ctc(np.eye(257)[[1,1,256,1,256]],lang),'a a')

    def test_mel(self):
        x=np.random.default_rng(42).normal(size=16000).astype('float32')
        y=features(x,np.ones((257,80)))
        self.assertEqual(y.shape,(1,80,101))
        self.assertTrue(np.isfinite(y).all())

    def test_reference_distance(self):
        self.assertEqual(edits('a b c'.split(),'a c'.split()),1)
        self.assertEqual(edits('abc','acb'),2)
