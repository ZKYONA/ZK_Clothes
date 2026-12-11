# Prepared, NOT executed. blender --background --python QA/native_cage_smoke.py -- /path/to/extracted/addon
import bpy,sys
sys.path.insert(0,sys.argv[sys.argv.index('--')+1]);import zk_fashion
from zk_fashion.caging_ui import signature
zk_fashion.register()
def mesh(name,verts,faces):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);return o
v=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
ref=mesh('QA_template',v,f);uv=ref.data.uv_layers.new(name='QA_UV')
for i,x in enumerate(uv.data): x.uv=(i/len(uv.data),.5)
cloth=mesh('QA_Cloth',[(0,0,1.03),(.2,.15,1.04),(-.2,.1,1.02)],[(0,1,2)])
for o in bpy.context.selected_objects:o.select_set(False)
cloth.select_set(True);bpy.context.view_layer.objects.active=cloth;bpy.context.view_layer.update()
s=bpy.context.scene.zk_fashion;s.cage_source=ref;s.cage_confirm=True # synthetic only
assert bpy.ops.zk.cage_reference()=={'FINISHED'},s.cage_report
inner=bpy.data.objects['QA_Cloth_InnerCage'];outer=bpy.data.objects['QA_Cloth_OuterCage']
assert signature(ref.data)==signature(inner.data)==signature(outer.data)
assert all((a.co-b.co).length==0 for a,b in zip(ref.data.vertices,inner.data.vertices))
assert any((a.co-b.co).length>0 for a,b in zip(ref.data.vertices,outer.data.vertices))
print('ZK native cage smoke PASS (synthetic, not UGC validation)')
