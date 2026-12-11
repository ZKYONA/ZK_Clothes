import unittest, importlib.util, pathlib, numpy as np
p=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'/'skinning.py'
s=importlib.util.spec_from_file_location('skinning',p); m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
V=[[0,0,0],[1,0,0],[0,1,0]]; T=[[0,1,2]]; W=[{'a':1},{'b':1},{'c':1}]; A={'a','b','c','d','e','Root','HumanoidRootPart'}
class Tests(unittest.TestCase):
    def go(self,w=W,point=(.25,.25,0),dist=.1,loss=.25,allowed=A,idx=0):return m.transfer_weights(V,T,w,[(idx,point,dist)],allowed,1,loss)
    def test_vertex(self):self.assertEqual(self.go(point=(0,0,0))[0],[{'a':1}])
    def test_mix(self):self.assertEqual(self.go()[0],[{'a':.5,'b':.25,'c':.25}])
    def test_edge(self):self.assertEqual(self.go(point=(.5,.5,0))[0],[{'b':.5,'c':.5}])
    def test_scale(self):self.assertEqual(self.go(w=[{'a':4},{'b':2},{'c':7}])[0],self.go()[0])
    def test_limit(self):self.assertEqual(self.go(w=[dict.fromkeys('abcde',.2)]*3)[1]['max_influences'],4)
    def test_tie(self):self.assertEqual(list(self.go(w=[dict.fromkeys('edcba',.2)]*3)[0][0]),list('abcd'))
    def test_normal(self):self.assertAlmostEqual(sum(self.go(w=[dict.fromkeys('abcde',.2)]*3)[0][0].values()),1)
    def test_loss(self):self.assertAlmostEqual(self.go(w=[dict.fromkeys('abcde',.2)]*3)[1]['max_loss'],.2)
    def test_root(self):self.assertNotIn('Root',self.go(w=[{'a':.9,'Root':.1}]*3)[0][0])
    def test_root2(self):self.assertNotIn('HumanoidRootPart',self.go(w=[{'a':.9,'HumanoidRootPart':.1}]*3)[0][0])
    def test_outside(self):
        with self.assertRaises(ValueError): self.go(point=(2,0,0))
    def test_far(self):
        with self.assertRaises(ValueError): self.go(dist=1.1)
    def test_missing(self):
        with self.assertRaises(ValueError): self.go(idx=None)
    def test_loss_reject(self):
        with self.assertRaises(ValueError): self.go(w=[dict.fromkeys('abcde',.2)]*3,loss=.1)
    def test_no_weights(self):
        with self.assertRaises(ValueError): self.go(w=[{},W[1],W[2]])
    def test_bad_weights(self):
        with self.assertRaises(ValueError): self.go(w=[{'a':-1},W[1],W[2]])
    def test_nan(self):
        with self.assertRaises(ValueError): self.go(w=[{'a':float('nan')},W[1],W[2]])
    def test_root_only(self):
        with self.assertRaises(ValueError): self.go(w=[{'Root':1}]*3)
    def test_degenerate(self):
        with self.assertRaises(ValueError): m.barycentric([0,0,0],[[0,0,0]]*3)
    def test_no_allowed(self):
        with self.assertRaises(ValueError): self.go(allowed={'Root'})
    def test_no_inactive_vertex(self):self.assertEqual(self.go(w=[W[0],{},{}],point=(0,0,0))[0],[{'a':1}])
    def test_report(self):self.assertEqual(self.go()[1]['bones_used'],['a','b','c'])
if __name__=='__main__':unittest.main(verbosity=2)
