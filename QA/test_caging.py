import unittest, importlib.util, pathlib, numpy as np
from trimesh.triangles import closest_point
p=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'/'caging.py';s=importlib.util.spec_from_file_location('caging',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
V=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
F=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]],int)
P=np.array([[0,0,1.03],[.2,.15,1.04],[-.2,.1,1.02]])
def near(v,f,p):
    t=v[f]; q=[];ids=[]
    for x in p:
        loc=closest_point(t,np.repeat(x[None,:],len(f),axis=0));idx=np.argmin(np.linalg.norm(loc-x,axis=1));q.append(loc[idx]);ids.append(idx)
    return np.array(q),np.array(ids)
class Tests(unittest.TestCase):
    def go(self,p=P,v=V,f=F,**kw):return m.inflate(v,f,p,near,**kw)
    def test_candidate(self):
        q,r=self.go();self.assertTrue(r['accepted']);self.assertEqual(r['clearance_failures_after'],0);self.assertEqual(q.shape,V.shape);self.assertGreater(r['iterations'],0)
    def test_clearance(self):
        q,r=self.go();_,_,scale,fn,*_=m.geometry(q,F);d,_=m.distances(P,q,F,fn,near);self.assertTrue(np.all(d<=-.003*np.linalg.norm(np.ptp(V,axis=0))+1e-5))
    def test_preserve_source(self):
        a=V.copy();f=F.copy();self.go(v=a,f=f);np.testing.assert_array_equal(a,V);np.testing.assert_array_equal(f,F)
    def test_locality(self):
        q,r=self.go();self.assertGreater(np.mean(np.linalg.norm(q[4:]-V[4:],axis=1)),np.mean(np.linalg.norm(q[:4]-V[:4],axis=1)))
    def test_cap(self):
        q,r=self.go();self.assertLessEqual(r['max_displacement_fraction'],.12)
    def test_translation(self):
        delta=np.array([4,2,-3]);a,_=self.go();b,_=self.go(v=V+delta,p=P+delta);np.testing.assert_allclose(a+delta,b,atol=1e-8)
    def test_scale(self):
        a,_=self.go();b,_=self.go(v=V*2,p=P*2);np.testing.assert_allclose(a*2,b,atol=1e-8)
    def test_open(self):
        with self.assertRaises(ValueError): self.go(f=F[:-1])
    def test_inverted(self):
        with self.assertRaises(ValueError): self.go(f=F[:,::-1])
    def test_unreferenced(self):
        with self.assertRaises(ValueError): self.go(v=np.vstack([V,[4,4,4]]))
    def test_penetration(self):
        with self.assertRaisesRegex(ValueError,'penetran'): self.go(p=np.array([[0,0,.8]]))
    def test_far(self):
        with self.assertRaisesRegex(ValueError,'desplazamiento'): self.go(p=np.array([[0,0,3.]]))
    def test_invalid_limits(self):
        with self.assertRaises(ValueError): self.go(max_move=.4)
    def test_nan(self):
        with self.assertRaises(ValueError): self.go(p=np.array([[np.nan,0,1]]))
    def test_empty(self):
        with self.assertRaises(ValueError): self.go(p=np.empty((0,3)))
    def test_bad_indices(self):
        f=F.copy();f[0,0]=100
        with self.assertRaises(ValueError): self.go(f=f)
    def test_degenerate(self):
        f=F.copy();f[0,0]=f[0,1]
        with self.assertRaises(ValueError): self.go(f=f)
    def test_sampling(self):
        a=m.sample_garment(P,[[0,1,2]]);self.assertEqual(a.shape,(7,3));np.testing.assert_allclose(a[3],P.mean(0))
    def test_bad_sampling(self):
        with self.assertRaises(ValueError):m.sample_garment(P,[[0,1,3]])
    def test_bad_nearest(self):
        with self.assertRaises(ValueError):m.inflate(V,F,P,lambda v,f,p:(p,np.full(len(p),-1)))
if __name__=='__main__':unittest.main(verbosity=2)
