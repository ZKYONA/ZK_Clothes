# Not run here. blender --background --factory-startup --python native_clearance_smoke.py -- /path/to/addon_parent
import bpy,sys,json
sys.path.insert(0,sys.argv[sys.argv.index('--')+1]);import zk_fashion;zk_fashion.register()
bpy.ops.mesh.primitive_cube_add(size=2);body=bpy.context.object
bpy.ops.mesh.primitive_cube_add(size=4);outer=bpy.context.object
m=bpy.data.meshes.new('cloth');m.from_pydata([(0,0,1.2),(.3,0,1.2),(0,.3,1.2)],[],[(0,1,2)]);m.update();o=bpy.data.objects.new('cloth',m);bpy.context.collection.objects.link(o)
bpy.context.view_layer.objects.active=o;s=bpy.context.scene.zk_fashion;s.clearance_body=body;s.clearance_outer=outer
assert bpy.ops.zk.clearance_audit()=={'FINISHED'},s.clearance_report
assert json.loads(bpy.data.texts['ZK_Holgura.json'].as_string())['within_sampled_clearance']
o.location.z=-.5;bpy.context.view_layer.update();assert bpy.ops.zk.clearance_audit()=={'FINISHED'},s.clearance_report
assert not json.loads(bpy.data.texts['ZK_Holgura.json'].as_string())['within_sampled_clearance']
print('ZK native clearance smoke PASS')
