import sys,types,pathlib,unittest,math
root=pathlib.Path(__file__).resolve().parents[1]/'zk_fashion'
pkg=types.ModuleType('zk_fashion');pkg.__path__=[str(root)];sys.modules['zk_fashion']=pkg
from zk_fashion.photo_adaptive import separate_adaptive
from zk_fashion.photo_mask import separate
from zk_fashion.image_trace import trace,to_pattern
from zk_fashion.sketch import mesh

def fixture(w=96,h=80,gradient=(.23,.15),kind='tee',noise=0):
    data=[];truth=[]
    for y in range(h):
        for x in range(w):
            u=x/w;v=y/h
            if kind=='tee': inside=(.30<u<.70 and .20<v<.80) or (.15<u<.85 and .57<v<.76)
            elif kind=='skirt': inside=.18<v<.8 and abs(u-.5)<(.32-.15*(v-.18)/.62)
            elif kind=='rect': inside=.2<u<.8 and .2<v<.8
            else:inside=False
            truth.append(inside)
            b=.62+gradient[0]*(2*x/(w-1)-1)+gradient[1]*(2*y/(h-1)-1)+noise*math.sin(7*x+3*y)
            color=(.11,.07,.18) if inside else (max(0,min(1,b)),max(0,min(1,b-.04)),max(0,min(1,b-.08)))
            data.extend((*color,1.))
    return data,truth

def iou(a,b):return sum(x and y for x,y in zip(a,b))/sum(x or y for x,y in zip(a,b))

class Tests(unittest.TestCase):
    def check(self,w=96,h=80,gradient=(.23,.15),kind='tee',noise=0):
        d,t=fixture(w,h,gradient,kind,noise);m,r=separate_adaptive(w,h,d,.12);self.assertGreaterEqual(iou(m,t),.99);self.assertTrue(r['requires_review']);return d,t,m,r
    def test_gradient(self):self.check()
    def test_reverse_gradient(self):self.check(gradient=(-.23,-.15))
    def test_horizontal(self):self.check(gradient=(.3,0))
    def test_vertical(self):self.check(gradient=(0,.3))
    def test_flat(self):self.check(gradient=(0,0))
    def test_noise(self):self.check(noise=.015)
    def test_portrait(self):self.check(64,128)
    def test_landscape(self):self.check(128,64)
    def test_skirt(self):self.check(kind='skirt')
    def test_rectangle(self):self.check(kind='rect')
    def test_old_rejects_gradient(self):
        d,_,_,_=self.check()
        with self.assertRaises(ValueError):separate(96,80,d,.12)
    def test_empty(self):
        d,_=fixture(kind='empty')
        with self.assertRaises(ValueError):separate_adaptive(96,80,d)
    def test_bad_border(self):
        d,_=fixture();d[4:7]=[0,0,0]
        with self.assertRaises(ValueError):separate_adaptive(96,80,d)
    def test_transparent(self):
        d,_=fixture();d[3]=0
        with self.assertRaises(ValueError):separate_adaptive(96,80,d)
    def test_nan(self):
        d,_=fixture();d[100]=float('nan')
        with self.assertRaises(ValueError):separate_adaptive(96,80,d)
    def test_bad_length(self):
        with self.assertRaises(ValueError):separate_adaptive(96,80,[])
    def test_bad_tolerance(self):
        d,_=fixture()
        with self.assertRaises(ValueError):separate_adaptive(96,80,d,1)
    def test_deterministic(self):
        d,_,m,r=self.check();self.assertEqual((m,r),separate_adaptive(96,80,d))
    def test_pipeline(self):
        _,_,m,_=self.check();p,r=trace(96,80,m,48,.5);self.assertGreaterEqual(r['iou'],.92);mesh(to_pattern(p,2),1,4000)
    def test_internal_same_color(self):
        d,t=fixture(96,80,(0,0));i=40*96+45;d[4*i:4*i+3]=[.62,.58,.54];m,_=separate_adaptive(96,80,d);self.assertTrue(m[i])
if __name__=='__main__':unittest.main(verbosity=2)
