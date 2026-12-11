import bpy, json, numpy as np
from pathlib import Path
from bpy.props import StringProperty
from bpy_extras.io_utils import ExportHelper
from .fbx_package import package,candidate_names
from .preparation import validate_weights
from .preparation_ui import local_check
from .skinning import ROOT_NAMES
from .fit_ui import mesh_coords
from .caging_ui import signature, nearest,check_contacts
from .caging import geometry, sample_garment, distances


def verify(c):
    s=c.scene.zk_fashion;o=c.object
    if c.mode!='OBJECT' or not o or o.type!='MESH':raise ValueError('Selecciona la prenda candidata en Object Mode')
    text=bpy.data.texts.get('ZK_Preparacion.json')
    r=json.loads(text.as_string()) if text else {}
    if r.get('status')!='CANDIDATE_REVIEW' or r.get('candidate',{}).get('garment')!=o.name:raise ValueError('Prepara primero el candidato activo en Ajuste')
    if o.data.shape_keys or o.constraints or o.animation_data or len(o.modifiers)!=1:raise ValueError('Prenda: solo un modificador Armature, sin shape keys ni restricciones')
    mod=o.modifiers[0];rig=mod.object if mod.type=='ARMATURE' else None
    if not rig or rig.type!='ARMATURE' or rig.name!=r['candidate']['rig'] or rig.parent or rig.constraints or rig.data.pose_position!='REST' or o.parent not in (None,rig) or not mod.use_vertex_groups or mod.use_bone_envelopes or mod.vertex_group or mod.invert_vertex_group:raise ValueError('Rig de referencia en reposo, sin padre ni máscaras; revisa vinculación')
    allowed={b.name for b in rig.data.bones if b.use_deform and b.name.casefold() not in ROOT_NAMES}
    names={g.index:g.name for g in o.vertex_groups};weights=validate_weights([{names[g.group]:g.weight for g in v.groups if g.weight!=0} for v in o.data.vertices],allowed)
    cages=[bpy.data.objects.get(n) for n in candidate_names(o.name)]
    ref=s.cage_source
    if not ref or ref.type!='MESH' or not s.cage_confirm or ref.name!=r['stages'][0]['result']['cage_template']:raise ValueError('Confirma la misma plantilla de jaula utilizada en la preparación')
    if any(x is None or x.type!='MESH' or x.modifiers or x.vertex_groups or x.parent or x.constraints or x.animation_data or x.data.shape_keys for x in cages):raise ValueError('Se requieren ambas jaulas estáticas originales, sin padre ni modificadores')
    if [x.name for x in cages]!=r['candidate']['cages']:raise ValueError('Las jaulas no coinciden con el candidato')
    if any(x.name not in c.view_layer.objects or not x.visible_get() or x.hide_select or x.matrix_world.to_3x3().determinant()<=1e-12 for x in [o,rig,*cages]):raise ValueError('Objetos visibles, seleccionables y sin escala singular/invertida')
    sig=signature(ref.data)
    if not ref.data.uv_layers or any(signature(x.data)!=sig for x in cages):raise ValueError('Topología o UV de jaulas diferentes de la referencia')
    if not np.allclose(mesh_coords(cages[0]),mesh_coords(ref),rtol=0,atol=1e-6):raise ValueError('La jaula interna cambió de posición')
    a=local_check(c,o)
    if not a['accepted']:raise ValueError('; '.join(a['failures']))
    o.data.calc_loop_triangles();p=sample_garment(mesh_coords(o),np.array([tuple(t.vertices) for t in o.data.loop_triangles],int))
    checks=[]
    for x in cages:
        x.data.calc_loop_triangles();v=mesh_coords(x);f=np.array([tuple(t.vertices) for t in x.data.loop_triangles],int)
        _,_,scale,fn,_,_,_=geometry(v,f);check_contacts(v,f);d,_=distances(p,v,f,fn,nearest);checks.append((scale,float(d.min()),float(d.max())))
    scale=checks[0][0]
    if checks[0][1]<-scale*s.cage_inner_tol/100 or checks[1][2]+scale*s.cage_margin/100>scale*2e-6:raise ValueError('Cobertura muestreada de jaulas insuficiente; vuelve a preparar')
    # No claim of exact coverage, visual quality, or PBR preservation.
    warnings=list(a['warnings'])+['Revisar poses R15, cobertura real, escala, nombres de huesos, materiales y texturas en Studio.','Materiales procedurales y mapas PBR complejos requieren baking y revisión; FBX no garantiza su traslado.','Jaulas estáticas; la compatibilidad depende del importador y del rig oficial.']
    return o,rig,cages,{'garment':o.name,'armature':rig.name,'cages':[x.name for x in cages],'weights':weights,'cage_uv_topology_sha256':sig,'sample_count':len(p),'cage_signed_distance_extrema':checks,'geometry':a,'warnings':warnings,'official_cage_verified':False,'pose_validated':False}

class ZK_OT_fbx_candidate(bpy.types.Operator,ExportHelper):
    bl_idname='zk.export_layered_fbx';bl_label='Exportar paquete FBX candidato';filename_ext='.fbx'
    filter_glob:StringProperty(default='*.fbx',options={'HIDDEN'})
    def execute(self,c):
        s=c.scene.zk_fashion
        try:
            o,rig,cages,report=verify(c)
            dest=Path(bpy.path.abspath(self.filepath)).with_suffix('')
            def writer(path,opts):
                selected=list(c.selected_objects);active=c.view_layer.objects.active;group=None;old=[]
                try:
                    group=bpy.data.objects.new('ZK_Cages',None);c.collection.objects.link(group)
                    for x,parent in [(o,rig),*((x,group) for x in cages)]:
                        old.append((x,x.parent,x.parent_type,x.parent_bone,x.matrix_parent_inverse.copy(),x.matrix_basis.copy(),x.matrix_world.copy()))
                        world=x.matrix_world.copy();x.parent=parent;x.parent_type='OBJECT';x.matrix_world=world
                    c.view_layer.update()
                    if any(not np.allclose(np.array(x.matrix_world),np.array(world),rtol=0,atol=1e-5) for x,_,_,_,_,_,world in old):raise ValueError('El parentesco temporal alteró la transformación')
                    for x in list(c.selected_objects):x.select_set(False)
                    for x in [o,rig,*cages,group]:x.select_set(True)
                    if set(c.selected_objects)!=set([o,rig,*cages,group]):raise ValueError('Selección FBX incompleta')
                    c.view_layer.objects.active=o
                    if 'FINISHED' not in bpy.ops.export_scene.fbx(filepath=path,**opts):raise ValueError('Blender no completó la exportación FBX')
                finally:
                    for x,parent,kind,bone,inv,basis,_ in reversed(old):
                        x.parent=parent;x.parent_type=kind;x.parent_bone=bone;x.matrix_parent_inverse=inv;x.matrix_basis=basis
                    if group is not None:bpy.data.objects.remove(group,do_unlink=True)
                    for x in list(c.selected_objects):x.select_set(False)
                    for x in selected:x.select_set(True)
                    c.view_layer.objects.active=active;c.view_layer.update()
            result=package(dest,writer,report)
            s.fbx_report='FBX candidato guardado; valida en Studio.'
            t=bpy.data.texts.get('ZK_Exportacion.json') or bpy.data.texts.new('ZK_Exportacion.json');t.clear();t.write(json.dumps(result,ensure_ascii=False,indent=2))
            self.report({'INFO'},s.fbx_report);return {'FINISHED'}
        except Exception as ex:
            s.fbx_report=str(ex);self.report({'ERROR'},str(ex));return {'CANCELLED'}
CLASSES=(ZK_OT_fbx_candidate,)
