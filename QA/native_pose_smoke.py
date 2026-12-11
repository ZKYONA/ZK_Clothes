# Prepared, not run: blender --background --factory-startup --python native_pose_smoke.py -- /path/to/extracted/addon
import bpy,sys,json
sys.path.insert(0,sys.argv[sys.argv.index('--')+1]);import zk_fashion
zk_fashion.register()
a=bpy.data.armatures.new('QA_Rig');rig=bpy.data.objects.new('QA_Rig',a);bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for name,x in [('A',0),('B',1)]:
    b=a.edit_bones.new(name);b.head=(x,0,0);b.tail=(x,0,1)
bpy.ops.object.mode_set(mode='OBJECT');a.pose_position='POSE'
m=bpy.data.meshes.new('QA_Cloth');m.from_pydata([(0,0,0),(1,0,0),(0,1,0),(1,1,0)],[],[(0,1,2),(1,3,2)]);m.update()
o=bpy.data.objects.new('QA_Cloth',m);bpy.context.collection.objects.link(o)
o.vertex_groups.new(name='A').add([0,2],1,'REPLACE');o.vertex_groups.new(name='B').add([1,3],1,'REPLACE');mod=o.modifiers.new('Skin','ARMATURE');mod.object=rig
for obj in bpy.context.selected_objects:obj.select_set(False)
o.select_set(True);bpy.context.view_layer.objects.active=o
sc=bpy.context.scene;s=sc.zk_fashion;bone=rig.pose.bones['B'];bone.location=(0,0,0);bone.keyframe_insert(data_path='location',frame=1);bone.location=(3,0,0);bone.keyframe_insert(data_path='location',frame=10)
sc.frame_set(1);assert bpy.ops.zk.pose_audit()=={'FINISHED'},s.pose_report
assert json.loads(bpy.data.texts['ZK_Poses.json'].as_string())['summary']['within_thresholds']
s.pose_use_range=True;s.pose_start=1;s.pose_end=10;s.pose_step=9
sc.frame_set(4,subframe=.25);assert bpy.ops.zk.pose_audit()=={'FINISHED'},s.pose_report
r=json.loads(bpy.data.texts['ZK_Poses.json'].as_string());assert r['summary']['failed_frames']==[10],r
assert sc.frame_current==4 and abs(sc.frame_subframe-.25)<1e-6
assert len(o.data.vertices)==4 and len(o.modifiers)==1
print('ZK native pose smoke PASS')
