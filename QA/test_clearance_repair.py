import unittest,numpy as np
from test_clearance import V,F,G,P,near
from zk_fashion.clearance_repair import repair,validate_change

class RepairTests(unittest.TestCase):
    def setUp(self):self.p=P.copy();self.p[:,2]=.98;self.refs={'body':(V,F)}
    def run_repair(self,**kw):return repair(self.p,G,self.refs,near,**kw)
    def test_improve(self):q,r=self.run_repair();self.assertTrue(r['accepted'],r);self.assertEqual(r['after']['body'],0)
    def test_original(self):p=self.p.copy();v=V.copy();self.run_repair();np.testing.assert_array_equal(p,self.p);np.testing.assert_array_equal(v,V)
    def test_clear(self):self.p=P.copy();q,r=self.run_repair();self.assertFalse(r['accepted']);np.testing.assert_array_equal(q,P)
    def test_cap(self):q,r=self.run_repair(max_move=.001);self.assertFalse(r['accepted']);np.testing.assert_array_equal(q,self.p)
    def test_limit(self):q,r=self.run_repair();self.assertLessEqual(np.linalg.norm(q-self.p,axis=1).max(),np.linalg.norm(np.ptp(V,axis=0))*.03)
    def test_outer_guard(self):self.refs['outer']=(V,F);q,r=self.run_repair();self.assertFalse(r['accepted']);np.testing.assert_array_equal(q,self.p)
    def test_outer_ok(self):self.refs['outer']=(V*2,F);q,r=self.run_repair();self.assertTrue(r['accepted']);self.assertEqual(r['after']['outer'],0)
    def test_inner_ok(self):self.refs['inner']=(V*.9,F);q,r=self.run_repair();self.assertTrue(r['accepted']);self.assertEqual(r['after']['inner'],0)
    def test_missing_body(self):self.refs={};self.assertRaises(ValueError,self.run_repair)
    def test_invalid_limit(self):self.assertRaises(ValueError,self.run_repair,max_move=.2)
    def test_invalid_ratio(self):self.assertRaises(ValueError,self.run_repair,max_ratio=1)
    def test_open_body(self):self.refs={'body':(V,F[:-1])};self.assertRaises(ValueError,self.run_repair)
    def test_inverted_body(self):self.refs={'body':(V,F[:,::-1])};self.assertRaises(ValueError,self.run_repair)
    def test_nan(self):self.p[0,0]=np.nan;self.assertRaises(ValueError,self.run_repair)
    def test_translation(self):self.p+=5;self.refs={'body':(V+5,F)};q,r=self.run_repair();self.assertTrue(r['accepted']);self.assertEqual(r['after']['body'],0)
    def test_scale(self):self.p*=2;self.refs={'body':(V*2,F)};q,r=self.run_repair();self.assertTrue(r['accepted'])
    def test_guard_degenerate(self):q=self.p.copy();q[1]=q[0];r=validate_change(self.p,q,G,self.refs,near,1e-5,.1,1.5);self.assertFalse(r['accepted'])
    def test_guard_unchanged(self):r=validate_change(self.p,self.p,G,self.refs,near,1e-5,.03,1.5);self.assertFalse(r['accepted'])
    def test_guard_actual(self):q,r=self.run_repair();self.assertTrue(validate_change(self.p,q.astype(np.float32),G,self.refs,near,1e-5,.03,1.5)['accepted'])
    def test_guard_wrong_shape(self):self.assertRaises(ValueError,validate_change,self.p,np.vstack([self.p,[0,0,0]]),G,self.refs,near,1e-5,.03,1.5)
    def test_midpoint_no_false_success(self):self.p=np.array([[-2,0,0],[2,0,0],[2,2,0]],float);q,r=self.run_repair(max_move=.001);self.assertFalse(r['accepted']);np.testing.assert_array_equal(q,self.p)
    def test_boundary(self):self.p[:,2]=1.;q,r=self.run_repair();self.assertTrue(r['accepted']);self.assertEqual(r['after']['body'],0)
if __name__=='__main__':unittest.main(verbosity=2)
