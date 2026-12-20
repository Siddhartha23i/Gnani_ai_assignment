import unittest
from unittest.mock import patch
from src.recovery import candidate_audit
from src.recovery import sravaani_validation as validation

class AdditionalTests(unittest.TestCase):
    def test_cutoff(self):
        self.assertEqual(validation.compare('abcd','abcd!'),(0,True))
        self.assertEqual(validation.compare('abcd','abce'),(.25,True))
        self.assertFalse(validation.compare('abc','abx')[1])
        self.assertEqual(validation.compare('...',''),(None,False))

    def test_wrong_script(self):
        self.assertFalse(validation.script_ok('ગુજરાતી','hi'))
        self.assertTrue(validation.script_ok('ಕನ್ನಡ','kn'))
        self.assertFalse(validation.script_ok('123','kn'))

    @patch.object(candidate_audit,'sound_check',return_value=True)
    @patch.object(candidate_audit,'rescreen',return_value=({'decision':'audit','flags':[]},False))
    def test_audio_gate(self,*args):
        r=dict(text='भारत',language='hi',clip_sha256='abc')
        e=dict(clip_sha256='abc',other_speaker=False,turn_coverage=.99,edge_gap=0,speech_coverage=.99)
        self.assertFalse(validation.quality(r,{},e,0,r['text'],None))
        self.assertIn('acoustic_support',validation.quality(r,{},dict(e,other_speaker=True),0,r['text'],None))
        self.assertIn('tdt_script',validation.quality(r,{},e,0,'ಕನ್ನಡ',None))
