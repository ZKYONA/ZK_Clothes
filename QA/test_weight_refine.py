import unittest, importlib.util, pathlib, copy
p=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'/'weight_refine.py';s=importlib.util.spec_from_file_location('refine',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
W=[{'A':1.},{'B':1.},{'A':1.}];E=[(0,1),(1,2)];A={'A','B','C','D','E'}
class Tests(unittest.TestCase):
 def go(self,**kw):return m.refine(W,E,A,**kw)
 def test_energy(self):self.assertLess(self.go()[1]['energy_after'],self.go()[1]['energy_before'])
 def test_normal(self):self.assertTrue(all(abs(sum(w.values())-1)<1e-9 for w in self.go()[0]))
 def test_original(self):old=copy.deepcopy(W);self.go();self.assertEqual(W,old)
 def test_locked(self):self.assertEqual(self.go(locked=[0])[0][0],W[0])
 def test_all_locked(self):self.assertEqual(self.go(locked=[0,1,2])[1]['changed'],0)
 def test_limit(self):self.assertLessEqual(self.go(max_change=.2)[1]['max_change'],.200000001)
 def test_zero_change(self):self.assertEqual(self.go(max_change=0)[0],W)
 def test_island(self):self.assertEqual(m.refine(W,[(0,1)],A)[0][2],W[2])
 def test_empty_edges(self):self.assertEqual(m.refine(W,[],A)[0],W)
 def test_duplicate(self):self.assertEqual(m.refine(W,E+[(1,0)],A)[0],self.go()[0])
 def test_history(self):h=self.go()[1]['energy_history'];self.assertTrue(all(a>b for a,b in zip(h,h[1:])))
 def test_top4(self):w=[{'A':1},{'B':.25,'C':.25,'D':.25,'E':.25}];r,_=m.refine(w,[(0,1)],A,max_loss=.5,max_change=1);self.assertTrue(all(len(x)<=4 for x in r))
 def test_local_bones(self):w=[{'A':1},{'B':1},{'C':1}];r,_=m.refine(w,E,A,max_change=1);self.assertNotIn('C',r[0]);self.assertNotIn('A',r[2])
 def test_invalid_weight(self):
  with self.assertRaises(ValueError):m.refine([{'A':.5}],[],A)
 def test_root(self):
  with self.assertRaises(ValueError):m.refine([{'Root':1}],[],A|{'Root'})
 def test_nan(self):
  with self.assertRaises(ValueError):m.refine([{'A':float('nan')}],[],A)
 def test_bad_edge(self):
  with self.assertRaises(ValueError):m.refine(W,[(0,9)],A)
 def test_bad_anchor(self):
  with self.assertRaises(ValueError):self.go(locked=[3])
 def test_bad_strength(self):
  with self.assertRaises(ValueError):self.go(strength=0)
 def test_invalid_influences(self):
  with self.assertRaises(ValueError):m.refine([dict.fromkeys(A,.2)],[],A)
if __name__=='__main__':unittest.main(verbosity=2)
