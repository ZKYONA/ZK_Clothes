import sys, types, pathlib, unittest, math, collections
root=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'
pkg=types.ModuleType('zk_fashion');pkg.__path__=[str(root)];sys.modules['zk_fashion']=pkg
from zk_fashion.sketch import mesh, build, TEE, TEE_OPEN, cross, area
from zk_fashion.pattern_quality import triangle_quality
from zk_fashion.templates import TEMPLATES, build_template
from zk_fashion.image_trace import trace,to_pattern

def verify(p,density=1,pair=False,opens=(),budget=4000):
    a,f,u,c,r=mesh(p,density,budget,pair,opens,quality_passes=0)
    b,g,w,e,s=mesh(p,density,budget,pair,opens)
    assert f==g and c==e and len(a)==len(b)
    assert all(a[i]==b[i] and u[i]==w[i] for ch in c for i in ch)
    assert all(cross(*(b[i] for i in t))>0 for t in g)
    assert math.isclose(sum(cross(*(b[i] for i in t))/2 for t in g),abs(area(p)),rel_tol=1e-9)
    assert s['pattern_mean_after']>=s['pattern_mean_before']-1e-12
    assert s['pattern_min_after']>=s['pattern_min_before']-1e-12
    assert all(0<=x<=1 for uv in w for x in uv)
    assert s['predicted_closed_triangles']<=budget and s['predicted_closed_triangles']==r['predicted_closed_triangles']
    edges=collections.Counter(tuple(sorted((x,y))) for t in g for x,y in zip(t,t[1:]+t[:1]))
    boundary={tuple(sorted((x,y))) for ch in e for x,y in zip(ch,ch[1:])}
    assert {k for k,n in edges.items() if n==1}==boundary and max(edges.values())==2
    return s

class PatternTests(unittest.TestCase):
    def test_tee(self):self.assertGreater(verify(TEE,1,True,TEE_OPEN)['pattern_moves'],0)
    def test_clockwise(self):verify(list(reversed(TEE)))
    def test_square(self):verify([(0,0),(1,0),(1,1),(0,1)])
    def test_concave(self):verify([(0,0),(2,0),(2,1),(1,1),(1,2),(0,2)])
    def test_narrow(self):verify([(0,0),(3,0),(3,.03),(0,.03)])
    def test_triangle(self):verify([(0,0),(1,0),(.4,1)])
    def test_density_zero(self):verify(TEE,0)
    def test_density_two(self):verify(TEE,2,True,TEE_OPEN,10000)
    def test_budget_reduction(self):verify(TEE,3,True,TEE_OPEN,1000)
    def test_bad_passes(self):
        with self.assertRaises(ValueError):mesh(TEE,quality_passes=9)
    def test_deterministic(self):self.assertEqual(mesh(TEE),mesh(TEE))
    def test_crossed_rejected(self):
        with self.assertRaises(ValueError):mesh([(0,0),(1,1),(0,1),(1,0)])
    def test_pair_seams(self):
        v,e,f,p,u,r=build(TEE,1,4000,True,TEE_OPEN)
        n=len(v)//2
        self.assertTrue(all(b-a==n and v[a][0]==v[b][0] and v[a][2]==v[b][2] for a,b in e))
    def test_image_silhouette(self):
        w=h=64; mask=[12<=x<=51 and 10<=y<=53 and (y<35 or 20<=x<=43) for y in range(h) for x in range(w)]
        p,r=trace(w,h,mask,32,.5,True);verify(to_pattern(p,2))

def template_test(key):
    def test(self):
        t=TEMPLATES[key];verify(t['points'],1,True,set(t['opens']));d=build_template(key)
        self.assertLessEqual(d['report']['triangles'],4000)
        self.assertEqual(d['report']['boundary_loops'],t['expected'])
    return test
for key in TEMPLATES:setattr(PatternTests,'test_template_'+key,template_test(key))
if __name__=='__main__':unittest.main(verbosity=2)
