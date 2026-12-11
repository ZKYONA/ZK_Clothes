# Not executed in this environment. blender -b --python native_weight_refine_smoke.py -- /path/to/extracted/addon
import bpy,sys,json
sys.path.insert(0,sys.argv[sys.argv.index('--')+1]);import zk_fashion
zk_fashion.register()
c=bpy.context
ad=bpy.data.armatures.new('QA_Rig');rig=bpy.data.objects.new('QA_Rig',ad);c.collection.objects.link(rig)
for o in c.selected_objects:o.select_set(False)
c.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for n,x in [('A',0),('B',1)]:
 b=ad.edit_bones.new(n);b.head=(x,0,0);b.tail=(x,0,1)
bpy.ops.object.mode_set(mode='OBJECT');ad.pose_position='REST'
me=bpy.data.meshes.new('QA_Mesh');me.from_pydata([(0,0,0),(1,0,0),(0,1,0)],[],[(0,1,2)]);me.update();o=bpy.data.objects.new('QA_Cloth',me);c.collection.objects.link(o)
o.vertex_groups.new(name='A').add([0,2],1,'REPLACE');o.vertex_groups.new(name='B').add([1],1,'REPLACE');mod=o.modifiers.new('Skin','ARMATURE');mod.object=rig
for x in c.selected_objects:x.select_set(False)
o.select_set(True);c.view_layer.objects.active=o
assert bpy.ops.zk.refine_weights()=={'FINISHED'},c.scene.zk_fashion.weight_report
clone=c.object;assert clone!=o and clone.data!=o.data and clone.modifiers[0].object==rig
assert all(len(v.groups)==1 for v in o.data.vertices)
assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in clone.data.vertices)
r=json.loads(bpy.data.texts['ZK_RefinadoPesos.json'].as_string());assert r['energy_after']<r['energy_before']
print('ZK native weight refine smoke PASS')
