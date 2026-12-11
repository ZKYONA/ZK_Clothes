import unittest, importlib.util, pathlib, numpy as np
p=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'/'pose_audit.py'
s=importlib.util.spec_from_file_location('pose_audit',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
R=np.array([[0.,0,0],[1,0,0],[0,1,0],[1,1,0]])
E=[[0,1],[0,2],[1,2],[1,3],[2,3]];T=[[0,1,2],[1,3,2]]
class Tests(unittest.TestCase):
    def go(self,p=R,**kw):return m.audit_pose(R,p,E,T,**kw)
    def test_rest(self):self.assertTrue(self.go()['within_thresholds'])
    def test_translation(self):self.assertTrue(self.go(R+[5,6,7])['within_thresholds'])
    def test_rotation(self):self.assertTrue(self.go(R@np.array([[0,1,0],[-1,0,0],[0,0,1]]))['within_thresholds'])
    def test_rotation_3d(self):self.assertTrue(self.go(R[:,[0,2,1]])['within_thresholds'])
    def test_stretch(self):self.assertEqual(self.go(R*2)['counts']['stretched_edges'],5)
    def test_compression(self):self.assertEqual(self.go(R*.2)['counts']['compressed_edges'],5)
    def test_area(self):self.assertEqual(self.go(R*2)['counts']['expanded_triangles'],2)
    def test_area_compression(self):self.assertEqual(self.go(R*.2)['counts']['compressed_triangles'],2)
    def test_collapse(self):self.assertEqual(self.go(R*0)['collapsed_triangles'],2)
    def test_partial(self):
        v=R.copy();v[3]=[4,4,0];r=self.go(v);self.assertEqual(r['flagged_indices']['expanded_triangles'],[1]);self.assertNotIn(0,r['affected_vertices'])
    def test_config(self):self.assertTrue(self.go(R*1.4,stretch=1.6)['within_thresholds'])
    def test_invalid_config(self):
        with self.assertRaises(ValueError):self.go(stretch=.9)
    def test_nan(self):
        with self.assertRaises(ValueError):self.go(R*np.nan)
    def test_length(self):
        with self.assertRaises(ValueError):self.go(R[:3])
    def test_index(self):
        with self.assertRaises(ValueError):m.audit_pose(R,R,[[0,7]],T)
    def test_float_index(self):
        with self.assertRaises(ValueError):m.audit_pose(R,R,[[0.,1.]],T)
    def test_duplicate(self):
        with self.assertRaises(ValueError):m.audit_pose(R,R,E,[[0,0,1]])
    def test_degenerate_rest(self):
        v=R.copy();v[2]=[2,0,0]
        with self.assertRaises(ValueError):m.audit_pose(v,v,E,T)
    def test_summary(self):
        s=m.summarize([(1,self.go()),(5,self.go(R*2))]);self.assertEqual(s['failed_frames'],[5]);self.assertEqual(s['affected_vertex_count'],4);self.assertFalse(s['collision_validated'])
    def test_empty_summary(self):
        with self.assertRaises(ValueError):m.summarize([])
if __name__=='__main__':unittest.main(verbosity=2)
