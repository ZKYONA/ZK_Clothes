# Prepared, NOT executed. blender --background --python QA/native_prepare_smoke.py -- /path/to/extracted/addon
import bpy,sys,json
sys.path.insert(0,sys.argv[sys.argv.index('--')+1]);import zk_fashion
zk_fashion.register()
def mesh(name,vs,fs):
    m=bpy.data.meshes.new(name);m.from_pydata(vs,[],fs);m.update();o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    uv=m.uv_layers.new(name='QA_UV')
    for poly in m.polygons:
        for i,j in enumerate(poly.loop_indices):uv.data[j].uv=((.1,.1),(.8,.1),(.1,.8))[i]
    return o
v=[(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
f=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
body=mesh('QA_Body',v,f);cage=mesh('QA_Template',v,f);cloth=mesh('QA_Cloth',[tuple(a*1.02 for a in p) for p in v],f)
rigdata=bpy.data.armatures.new('QA_Rig');rig=bpy.data.objects.new('QA_Rig',rigdata);bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT');bone=rigdata.edit_bones.new('Body');bone.head=(0,0,0);bone.tail=(0,0,1);bpy.ops.object.mode_set(mode='OBJECT');rigdata.pose_position='REST'
body.vertex_groups.new(name='Body').add(list(range(8)),1,'REPLACE');mod=body.modifiers.new('Skin','ARMATURE');mod.object=rig;mod.use_bone_envelopes=False
for o in bpy.context.selected_objects:o.select_set(False)
cloth.select_set(True);bpy.context.view_layer.objects.active=cloth;bpy.context.view_layer.update()
s=bpy.context.scene.zk_fashion;s.skin_source=body;s.cage_source=cage;s.cage_confirm=False
before=set(bpy.data.objects.keys());bpy.ops.zk.prepare_layered();r=json.loads(bpy.data.texts['ZK_Preparacion.json'].as_string());assert r['status']=='REJECTED' and set(bpy.data.objects.keys())==before
s.cage_confirm=True;bpy.ops.zk.prepare_layered();r=json.loads(bpy.data.texts['ZK_Preparacion.json'].as_string());assert r['status']=='CANDIDATE_REVIEW',r
assert not cloth.vertex_groups and not cloth.modifiers and r['official_validation'] is False and len(r['candidate']['cages'])==2
print('Native integrated synthetic smoke PASS; no Roblox certification')
import tempfile,pathlib
candidate=bpy.data.objects[r['candidate']['garment']];cs=[bpy.data.objects[n] for n in r['candidate']['cages']]
parents=[x.parent for x in [candidate,*cs]];names=set(bpy.data.objects.keys())
with tempfile.TemporaryDirectory() as d:
    target=pathlib.Path(d)/'QA_export.fbx';res=bpy.ops.zk.export_layered_fbx(filepath=str(target));assert 'FINISHED' in res,res
    folder=target.with_suffix('');manifest=json.loads((folder/'ZK_Exportacion.json').read_text());assert (folder/'Accessory.fbx').stat().st_size>64 and not manifest['official_validation']
    assert set(bpy.data.objects.keys())==names and [x.parent for x in [candidate,*cs]]==parents
print('Native FBX smoke candidate only; no round-trip or Studio validation')
