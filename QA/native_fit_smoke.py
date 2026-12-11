# Run from Blender: blender --background --python native_smoke.py -- /path/to/extracted/addon
import bpy,sys, pathlib, numpy as np
sys.path.insert(0,sys.argv[sys.argv.index('--')+1]);import zk_fashion
zk_fashion.register()
def mesh(name,verts,faces):
 m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);return o
src=mesh('RefSource',[(0,0,0),(1,0,0),(0,1,0),(1,1,0)],[(0,1,2),(1,3,2)])
dst=mesh('RefTarget',[(0,0,0),(1.3,0,0),(0,1.1,0),(1.3,1.1,0)],[(0,1,2),(1,3,2)])
p=mesh('Garment',[(.2,.2,.1),(.7,.2,.1),(.2,.7,.1)],[(0,1,2)])
for o in bpy.context.selected_objects:o.select_set(False)
p.select_set(True);bpy.context.view_layer.objects.active=p;bpy.context.view_layer.update()
s=bpy.context.scene.zk_fashion;s.fit_source=src;s.fit_target=dst
before=np.array([tuple(v.co) for v in p.data.vertices]);assert bpy.ops.zk.fit_reference()=={'FINISHED'}
new=bpy.context.object;assert new!=p;np.testing.assert_allclose(np.array([tuple(v.co) for v in new.data.vertices]),before*[1.3,1.1,1],atol=1e-5);np.testing.assert_allclose(np.array([tuple(v.co) for v in p.data.vertices]),before)
print('ZK native smoke PASS')
