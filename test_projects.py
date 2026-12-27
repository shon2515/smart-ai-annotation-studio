import tempfile, unittest
from unittest.mock import patch
from projects import *
from core import demo, export

class Resume(unittest.TestCase):
    def test_resume(self):
        d,n,q=load([('fruit.zip',demo('Fruit'))],[])
        d[0]['review']=True
        d[1]['ann']=[]
        with tempfile.TemporaryDirectory() as folder, patch.object(Path,'home',return_value=Path(folder)):
            i=save_project('test',d,n,q,4)
            frames,classes,log,pos=restore(i)
            self.assertEqual(pos,4)
            self.assertTrue(frames[0]['review'])
            self.assertEqual(frames[1]['ann'],[])
        frames,classes,log,pos=read_export(export(d,n,q))
        self.assertEqual(len(frames),50)
        self.assertEqual(sum(len(r['ann']) for r in frames),98)
        self.assertFalse(frames[0]['ann'][0]['box'])
