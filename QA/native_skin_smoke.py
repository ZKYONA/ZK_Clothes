# Prepared, not run: blender --background --python native_skin_smoke.py -- /path/to/extracted/addon
import bpy,sys,numpy as np
sys.path.insert(0,sys.argv[sys.argv.index('--')+1]);import zk_fashion
zk_fashion.register()
def mesh(name,verts,faces):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o);return o
rigdata=bpy.data.armatures.new('QA_Rig');rig=bpy.data.objects.new('QA_Rig',rigdata);bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for name,x in [('A',0),('B',1)]:
    b=rigdata.edit_bones.new(name);b.head=(x,0,0);b.tail=(x,0,1)
bpy.ops.object.mode_set(mode='OBJECT');rigdata.pose_position='REST'
body=mesh('QA_Body',[(0,0,0),(1,0,0),(0,1,0)],[(0,1,2)])
body.vertex_groups.new(name='A').add([0,2],1,'REPLACE');body.vertex_groups.new(name='B').add([1],1,'REPLACE');mod=body.modifiers.new('Skin','ARMATURE');mod.object=rig;mod.use_bone_envelopes=False
p=mesh('QA_Garment',[(.2,.2,.05),(.7,.1,.05),(.1,.6,.05)],[(0,1,2)])
for o in bpy.context.selected_objects:o.select_set(False)
p.select_set(True);bpy.context.view_layer.objects.active=p;bpy.context.view_layer.update()
s=bpy.context.scene.zk_fashion;s.skin_source=body
assert bpy.ops.zk.skin_reference()=={'FINISHED'},s.skin_report
new=bpy.context.object;assert new!=p and len(p.vertex_groups)==0 and len(p.modifiers)==0
for v in new.data.vertices:
    w={new.vertex_groups[g.group].name:g.weight for g in v.groups};assert abs(sum(w.values())-1)<1e-6;assert abs(w['B']-v.co.x)<1e-6
rigdata.pose_position='POSE';rig.pose.bones['B'].location=(.2,0,0);bpy.context.view_layer.update()
evaluated=new.evaluated_get(bpy.context.evaluated_depsgraph_get());assert any((a.co-b.co).length>1e-5 for a,b in zip(new.data.vertices,evaluated.data.vertices))
print('ZK native skin smoke PASS')
