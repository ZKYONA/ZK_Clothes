# Run with Blender 4.2+: blender --background --factory-startup --python QA/native_clearance_repair_smoke.py -- /path/to/addon_parent
import bpy,sys,json
sys.path.insert(0,sys.argv[sys.argv.index('--')+1]);import zk_fashion;zk_fashion.register()
bpy.ops.mesh.primitive_cube_add(size=2);body=bpy.context.object
m=bpy.data.meshes.new('cloth');m.from_pydata([(0,0,.98),(.3,0,.98),(0,.3,.98)],[],[(0,1,2)]);m.update();o=bpy.data.objects.new('cloth',m);bpy.context.collection.objects.link(o)
bpy.context.view_layer.objects.active=o;o.select_set(True);s=bpy.context.scene.zk_fashion;s.clearance_body=body
assert bpy.ops.zk.clearance_repair()=={'FINISHED'},s.clearance_report
r=json.loads(bpy.data.texts['ZK_ReparacionHolgura.json'].as_string());assert r['native_copy_created'] and r['actual']['after']['body']==0
assert abs(o.data.vertices[0].co.z-.98)<1e-6
print('ZK native clearance repair smoke PASS')
