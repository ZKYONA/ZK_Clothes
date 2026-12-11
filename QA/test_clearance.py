import unittest,sys,types,pathlib,numpy as np
from trimesh.triangles import closest_point
pkg=types.ModuleType('zk_fashion');pkg.__path__=[str(pathlib.Path(__file__).resolve().parents[1]/'zk_fashion')];sys.modules['zk_fashion']=pkg
from zk_fashion.clearance import classify,audit,components
V=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],float)
F=np.array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]],int)
G=np.array([[0,1,2]],int);P=np.array([[0,0,1.2],[.3,0,1.2],[0,.3,1.2]])
def near(v,f,p):
    t=v[f]; q=[];ids=[]
    for x in p:
        loc=closest_point(t,np.repeat(x[None,:],len(f),axis=0));idx=np.argmin(np.linalg.norm(loc-x,axis=1));q.append(loc[idx]);ids.append(idx)
    return np.array(q),np.array(ids)
class Tests(unittest.TestCase):
    def cls(self,p,v=V,f=F,**kw):return classify(p,v,f,near,**kw)[0].tolist()
    def test_inside(self):self.assertEqual(self.cls([[0,0,0]]),['inside'])
    def test_outside(self):self.assertEqual(self.cls([[2,0,0]]),['outside'])
    def test_face(self):self.assertEqual(self.cls([[1,0,0]]),['boundary'])
    def test_vertex(self):self.assertEqual(self.cls([[1,1,1]]),['boundary'])
    def test_edge(self):self.assertEqual(self.cls([[1,1,0]]),['boundary'])
    def test_tolerance(self):self.assertEqual(self.cls([[1.0001,0,0]],tolerance=.001),['boundary'])
    def test_translation(self):self.assertEqual(self.cls([[4,5,6]],V+[4,5,6]),['inside'])
    def test_scale(self):self.assertEqual(self.cls([[0,0,0],[3,0,0]],V*2),['inside','outside'])
    def test_union(self):self.assertEqual(self.cls([[0,0,0],[3,0,0],[1.5,0,0]],np.vstack([V,V+[3,0,0]]),np.vstack([F,F+8])),['inside','inside','outside'])
    def test_overlap(self):self.assertEqual(self.cls([[.5,0,0]],np.vstack([V,V+[.8,0,0]]),np.vstack([F,F+8])),['inside'])
    def test_single(self):
        with self.assertRaises(ValueError):self.cls([[0,0,0]],np.vstack([V,V+3]),np.vstack([F,F+8]),require_single=True)
    def test_open(self):
        with self.assertRaises(ValueError):self.cls([[0,0,0]],f=F[:-1])
    def test_inverted(self):
        with self.assertRaises(ValueError):self.cls([[0,0,0]],f=F[:,::-1])
    def test_loose(self):
        with self.assertRaises(ValueError):self.cls([[0,0,0]],v=np.vstack([V,[3,3,3]]))
    def test_nan(self):
        with self.assertRaises(ValueError):self.cls([[np.nan,0,0]])
    def test_bad_tolerance(self):
        with self.assertRaises(ValueError):self.cls([[0,0,0]],tolerance=0)
    def test_audit_pass(self):
        r=audit(P,G,{'body':(V,F),'inner':(V,F),'outer':(V*2,F)},near);self.assertTrue(r['within_sampled_clearance']);self.assertEqual(r['samples'],7)
    def test_body_penetration(self):
        r=audit(P*.5,G,{'body':(V,F)},near);self.assertEqual(r['references']['body']['failed_samples'],7)
    def test_outer_failure(self):
        r=audit(P,G,{'outer':(V,F)},near);self.assertEqual(r['references']['outer']['failed_vertex_indices'],[0,1,2])
    def test_midpoint(self):
        p=np.array([[-2,0,0],[2,0,0],[2,2,0]]);r=audit(p,G,{'body':(V,F)},near)['references']['body'];self.assertEqual(r['failed_vertex_indices'],[]);self.assertEqual(r['failed_triangle_indices'],[0]);self.assertGreater(r['failed_samples'],0)
    def test_no_refs(self):
        with self.assertRaises(ValueError):audit(P,G,{},near)
    def test_preserve(self):
        a=P.copy();b=V.copy();audit(a,G,{'body':(b,F)},near);np.testing.assert_array_equal(a,P);np.testing.assert_array_equal(b,V)
if __name__=='__main__':unittest.main(verbosity=2)
