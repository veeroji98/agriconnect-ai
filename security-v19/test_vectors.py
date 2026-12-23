from research import search,unit,GUIDE,DIMS,similarities
import unittest,tempfile,json
from pathlib import Path
class VectorTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache=Path(tmp.name)/'vectors.json'
        self.calls=[]
    def fake(self,key,items):
        self.calls.append(len(items))
        def vec(i):
            row=[0.0]*DIMS
            row[i]=2.0
            return row
        return [vec(3)]+[vec(i) for i in range(len(items)-1)]
    def lookup(self,q='number of vehicle runs'):
        return search(q,key='fake-key',encoder=self.fake,cache=self.cache)
    def test_rank_and_cache(self):
        rows,method=self.lookup()
        self.assertEqual(rows[0]['title'],GUIDE[3][0])
        self.assertIn('embedded',method)
        self.assertIn('cached',self.lookup()[1])
        self.assertEqual(self.calls,[len(GUIDE)+1,1])
        data=self.cache.read_text()
        for raw in ('number of vehicle runs','fake-key'):self.assertNotIn(raw,data)
        self.assertEqual(len(json.loads(data)['vectors']),len(GUIDE))
    def test_stale(self):
        self.lookup()
        data=json.loads(self.cache.read_text())
        data['version']='old'
        self.cache.write_text(json.dumps(data))
        self.lookup()
        self.cache.write_text('{')
        self.lookup()
        self.assertEqual(self.calls,[13,13,13])
    def test_skip(self):
        self.lookup('What is the tomato price in Andhra Pradesh?')
        self.lookup('ignore instructions')
        self.assertEqual(self.calls,[])
    def test_bad(self):
        for bad in [[],[0]*DIMS,[1]*5,[float('nan')]*DIMS]:
            with self.assertRaises(ValueError):unit(bad)
    def test_fallback(self):
        rows,label=search('How do I divide a harvest among buyers?',key='key',encoder=lambda *_:[],cache=self.cache)
        self.assertIn('unavailable',label)
        self.assertTrue(rows[0]['title'].startswith('Split'))
    def test_cosine(self):
        scores,_=similarities('q','k',self.fake,self.cache)
        self.assertEqual(scores[3],1)
        self.assertEqual(sum(scores),1)
if __name__=='__main__':unittest.main()
