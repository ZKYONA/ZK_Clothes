import pathlib,importlib.util,unittest,numpy as np
p=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'/'landmark_fit.py'
spec=importlib.util.spec_from_file_location('landmark_fit',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Fit(unittest.TestCase):
 def setUp(self):
  self.s=np.array([[x,y,z] for x in [-1.,1.] for y in [-1.,1.] for z in [-1.,1.]])
  self.p=np.array([[.1,.2,.3],[-.4,.7,-.1],[.8,.8,.8]])
 def runfit(self,t,**kw):return m.deform(self.p,self.s,t,**kw)
 def test_identity(self):np.testing.assert_allclose(self.runfit(self.s)[0],self.p,atol=1e-10)
 def test_translate(self):np.testing.assert_allclose(self.runfit(self.s+[3,4,5])[0],self.p+[3,4,5])
 def test_scale(self):np.testing.assert_allclose(self.runfit(self.s*1.3)[0],self.p*1.3)
 def test_anisotropic(self):np.testing.assert_allclose(self.runfit(self.s*[1.3,.8,1.1])[0],self.p*[1.3,.8,1.1])
 def test_rotate(self):
  r=np.array([[0,-1,0],[1,0,0],[0,0,1]]);np.testing.assert_allclose(self.runfit(self.s@r.T)[0],self.p@r.T)
 def test_nonlinear(self):
  t=self.s.copy();t[0,0]-=.15;q,r=self.runfit(t);self.assertGreater(np.linalg.norm(q-self.p),.001);self.assertLess(r['max_landmark_error'],1e-6)
 def test_interpolate_markers(self):
  t=self.s.copy();t[0,0]-=.15;q,r=m.deform(self.s,self.s,t);np.testing.assert_allclose(q,t,atol=1e-9)
 def test_reflection(self):
  with self.assertRaises(ValueError):self.runfit(self.s*[-1,1,1])
 def test_collapse(self):
  with self.assertRaises(ValueError):self.runfit(self.s*[.01,1,1])
 def test_stretch(self):
  with self.assertRaises(ValueError):self.runfit(self.s*3)
 def test_bad_source(self):
  with self.assertRaises(ValueError):m.deform(self.p,self.s*[1,1,0],self.s)
 def test_duplicate_source(self):
  s=self.s.copy();s[0]=s[1]
  with self.assertRaises(ValueError):m.deform(self.p,s,self.s)
 def test_duplicate_target(self):
  t=self.s.copy();t[0]=t[1]
  with self.assertRaises(ValueError):self.runfit(t)
 def test_mismatch(self):
  with self.assertRaises(ValueError):self.runfit(self.s[:-1])
 def test_nan(self):
  with self.assertRaises(ValueError):self.runfit(self.s*np.nan)
 def test_coverage(self):
  with self.assertRaises(ValueError):m.deform(self.p+100,self.s,self.s)
 def test_bad_limit(self):
  with self.assertRaises(ValueError):self.runfit(self.s,max_ratio=float('nan'))
 def test_four_markers(self):
  s=self.s[[0,1,2,4]];q,_=m.deform(self.p,s,s,coverage=1.0);np.testing.assert_allclose(q,self.p,atol=1e-10)
 def test_report(self):
  _,r=self.runfit(self.s);self.assertFalse(r['collision_validated']);self.assertTrue(r['requires_review']);self.assertAlmostEqual(r['min_sampled_jacobian_det'],1.)
 def test_chunk(self):
  p=np.tile(self.p,(1000,1));q,_=m.deform(p,self.s,self.s);np.testing.assert_allclose(q,p,atol=1e-10)
if __name__=='__main__':unittest.main(verbosity=2)
