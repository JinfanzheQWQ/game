"""Local-only checks: expense policy rejects unsafe sizes before submission."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import runninghub

class ImageCostPolicyTests(unittest.TestCase):
    def specification(self, body):
        with tempfile.TemporaryDirectory() as directory:
            request=Path(directory)/'request.json'
            request.write_text(json.dumps({'mode':'text-to-image','body':body}))
            return runninghub.specification(request)

    def test_explicit_1k_is_supported(self):
        self.specification({'prompt':'A game reference','resolution':'1K'})

    def test_higher_or_implicit_sizes_fail(self):
        for options in ({}, {'resolution':'2K'}, {'resolution':'1.5K'},
                        {'width':2560,'height':1440},
                        {'resolution':'1K','width':1024,'height':1024}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.specification(dict(prompt='A game reference',**options))

    def test_refusal_with_task_id_remains_ambiguous(self):
        response={'taskId':'123','status':'','errorCode':'605',
                  'errorMessage':'Your balance is insufficient. Please top up your account.', 'results':None}
        self.assertFalse(runninghub.is_balance_rejection(response))

if __name__=='__main__':unittest.main()
