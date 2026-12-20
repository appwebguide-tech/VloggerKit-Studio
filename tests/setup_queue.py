import sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import setup
class QueueTests(unittest.TestCase):
    def test_continue_and_skip(self):
        present={'pillow'}
        calls=[]
        def install(cmd):
            name=cmd[-1];calls.append(name)
            if name=='mediapipe':raise setup.subprocess.CalledProcessError(1,cmd)
            present.add(name)
        with patch.object(setup,'installed',side_effect=lambda n:n in present),patch.object(setup.subprocess,'check_call',side_effect=install),patch('builtins.input',side_effect=AssertionError('unexpected prompt')):
            self.assertEqual(setup.target(['pillow','mediapipe','numpy'],True),1)
        self.assertEqual(calls,['mediapipe','numpy'])
    def test_interactive_skip(self):
        with patch.object(setup,'installed',return_value=False),patch('builtins.input',return_value='n'),patch.object(setup.subprocess,'check_call') as install:
            self.assertEqual(setup.target(['numpy'],False),1)
            install.assert_not_called()
if __name__=='__main__':unittest.main()
