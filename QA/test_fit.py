import sys, pathlib, unittest, numpy as np, importlib.util
path=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'/'fit.py'
spec=importlib.util.spec_from_file_location('fit',path);fit=importlib.util.module_from_spec(spec);spec.loader.exec_module(fit)
class FitTests(unittest.TestCase):
 def setUp(self):
  self.s=np.array([[0.,0,0],[1,0,0],[0,1,0],[1,1,0]])
  self.t=[[0,1,2],[1,3,2]];self.p=np.array([[.2,.2,.1],[.8,.8,.1],[.3,.3,-.1]]);self.ids=[0,1,0]
 def runfit(self,d,scale=False):return fit.transfer(self.p,self.s,d,self.t,self.ids,scale)
 def test_identity(self):np.testing.assert_allclose(self.runfit(self.s),self.p,atol=1e-12)
 def test_translation(self):np.testing.assert_allclose(self.runfit(self.s+[4,5,6]),self.p+[4,5,6])
 def test_rotation(self):
  r=np.array([[0,0,1],[0,1,0],[-1,0,0]]);np.testing.assert_allclose(self.runfit(self.s@r.T),self.p@r.T,atol=1e-12)
 def test_anisotropic(self):np.testing.assert_allclose(self.runfit(self.s*[2,3,1]),self.p*[2,3,1])
 def test_clearance_fixed(self):np.testing.assert_allclose(self.runfit(self.s*2)[:,2],self.p[:,2])
 def test_clearance_scaled(self):np.testing.assert_allclose(self.runfit(self.s*2,True),self.p*2)
 def test_negative_offset(self):self.assertLess(self.runfit(self.s*2)[2,2],0)
 def test_degenerate(self):
  with self.assertRaises(ValueError):self.runfit(self.s*[1,0,1])
 def test_nonfinite(self):
  with self.assertRaises(ValueError):self.runfit(self.s*np.nan)
 def test_mismatched(self):
  with self.assertRaises(ValueError):self.runfit(self.s[:3])
 def test_invalid_indices(self):
  with self.assertRaises(ValueError):fit.transfer(self.p,self.s,self.s,self.t,[0,2,0])
 def test_guard_identity(self):self.assertTrue(fit.edge_guard(self.p,self.p,[[0,1],[1,2]])['accepted'])
 def test_guard_stretch(self):self.assertFalse(fit.edge_guard(self.p,self.p*3,[[0,1]])['accepted'])
 def test_guard_collapse(self):self.assertFalse(fit.edge_guard(self.p,self.p*0,[[0,1]])['accepted'])
 def test_guard_shrink(self):self.assertFalse(fit.edge_guard(self.p,self.p*.2,[[0,1]])['accepted'])
 def test_guard_zero_opened(self):self.assertFalse(fit.edge_guard([[0,0,0],[0,0,0],[1,0,0]],[[0,0,0],[.1,0,0],[1,0,0]],[[0,1],[1,2]])['accepted'])
 def test_guard_translation(self):self.assertTrue(fit.edge_guard(self.p,self.p+[10,20,30],[[0,1],[1,2]])['accepted'])
 def test_multitriangle(self):
  out=self.runfit(self.s*[1.3,.9,1]);self.assertTrue(fit.edge_guard(self.p,out,[[0,1],[1,2],[0,2]])['accepted'])
if __name__=='__main__':unittest.main(verbosity=2)
