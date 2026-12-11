import bpy,json
import numpy as np
from .fit_ui import mesh_coords,static
from .caging_ui import signature
from .intersections import scan
from .skinning import ROOT_NAMES
from .preparation import preflight,validate_weights,run_stages


def publish(c,r):
    t=bpy.data.texts.get('ZK_Preparacion.json') or bpy.data.texts.new('ZK_Preparacion.json')
    t.clear();t.write(json.dumps(r,ensure_ascii=False,indent=2));c.scene.zk_fashion.prep_report=r['status']+(' · '+r['error'] if 'error' in r else '')


def select(c,o):
    for x in list(c.selected_objects):x.select_set(False)
    o.select_set(True);c.view_layer.objects.active=o;c.view_layer.update()


def local_check(c,o):
    from . import audit
    o.data.calc_loop_triangles();f=np.array([tuple(t.vertices) for t in o.data.loop_triangles],int)
    a=audit(c,o);r=scan(mesh_coords(o),f,limit=250000)
    summary={k:r[k] for k in ('classified_counts','contact_pairs','complete_within_scope','degenerate_skipped','tested_pairs','scope')}
    return {'audit':a,'contacts':summary,**preflight(a,summary)}


class ZK_OT_preflight(bpy.types.Operator):
    bl_idname='zk.prepare_check';bl_label='Comprobar prenda antes de preparar'
    def execute(self,c):
        try:
            if c.mode!='OBJECT' or not static(c.object):raise ValueError('Selecciona malla estática en Object Mode')
            r=local_check(c,c.object);r.update({'status':'PREFLIGHT_OK' if r['accepted'] else 'REJECTED','garment':c.object.name});publish(c,r)
            self.report({'INFO'} if r['accepted'] else {'WARNING'},c.scene.zk_fashion.prep_report);return {'FINISHED'}
        except Exception as exc:
            publish(c,{'status':'REJECTED','error':str(exc),'official_validation':False});self.report({'ERROR'},str(exc));return {'CANCELLED'}


class ZK_OT_prepare(bpy.types.Operator):
    bl_idname='zk.prepare_layered';bl_label='Preparar candidato de ropa en capas';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        s=c.scene.zk_fashion;original=c.object;before={x.as_pointer() for x in bpy.data.objects};meshes={x.as_pointer() for x in bpy.data.meshes}
        selected=list(c.selected_objects);active=c.view_layer.objects.active;state={'garment':original}
        r={'schema':'zk.preparation.1','original':original.name if original else None,'fit_requested':s.prep_fit,'checks':{},'pose_validated':False,'official_cage_verified':False,'cages_rigged':False,'exported':False,'manual_steps':['Inspeccionar colisiones y capas','Comprobar poses R15','Verificar jaulas y vinculación requerida','Exportar FBX y validar en Roblox Studio']}
        def rollback():
            for x in list(bpy.data.objects):
                if x.as_pointer() not in before:bpy.data.objects.remove(x,do_unlink=True)
            for m in list(bpy.data.meshes):
                if m.as_pointer() not in meshes and m.users==0:bpy.data.meshes.remove(m)
            for x in list(c.selected_objects):x.select_set(False)
            for x in selected:x.select_set(True)
            c.view_layer.objects.active=active;c.view_layer.update()
        def refs():
            if c.mode!='OBJECT' or not static(original) or original.vertex_groups or original.parent or original.constraints or original.animation_data:raise ValueError('Prenda activa estática, sin pesos ni modificadores, en Object Mode')
            body=s.skin_source;ref=s.cage_source
            if not body or body.type!='MESH' or not ref or ref.type!='MESH' or not s.cage_confirm or len({original,body,ref})!=3:raise ValueError('Elige cuerpo riggeado y plantilla de jaula distinta y confirma su procedencia')
            if s.prep_fit and (not static(s.fit_source) or not static(s.fit_target) or len({original,body,ref,s.fit_source,s.fit_target})!=5):raise ValueError('Ajuste opcional: dos cuerpos estáticos distintos de las otras referencias')
            return {'body':body.name,'cage_template':ref.name}
        def call_copy(op,label):
            old=state['garment'];select(c,old);existing={x.as_pointer() for x in bpy.data.objects}
            result=op('EXEC_DEFAULT',False)
            new=c.object
            if 'FINISHED' not in result or not new or new.as_pointer() in existing or new.type!='MESH':raise ValueError(label+' no creó una copia válida')
            state['garment']=new;return {'copy':new.name}
        def fit():return call_copy(bpy.ops.zk.fit_reference,'Ajuste')
        def check():
            v=local_check(c,state['garment']);r['checks']=v
            if not v['accepted']:raise ValueError('; '.join(v['failures']))
            return v
        def skin():return call_copy(bpy.ops.zk.skin_reference,'Skinning')
        def cage():
            o=state['garment'];select(c,o);existing={x.as_pointer() for x in bpy.data.objects}
            if 'FINISHED' not in bpy.ops.zk.cage_reference('EXEC_DEFAULT',False):raise ValueError('No se crearon las jaulas')
            new=[bpy.data.objects.get(o.name+suffix) for suffix in ('_InnerCage','_OuterCage')]
            if any(x is None or x.as_pointer() in existing or x.type!='MESH' for x in new):raise ValueError('Par de jaulas incompleto')
            state['cages']=new;return {'inner':new[0].name,'outer':new[1].name}
        def verify():
            o=state['garment'];rig=s.skin_source.modifiers[0].object
            if len(o.modifiers)!=1 or o.modifiers[0].type!='ARMATURE' or o.modifiers[0].object!=rig:raise ValueError('Rig final no coincide con referencia')
            allowed={b.name for b in rig.data.bones if b.use_deform and b.name.casefold() not in ROOT_NAMES}
            names={g.index:g.name for g in o.vertex_groups};rows=[{names[g.group]:g.weight for g in v.groups if g.weight!=0} for v in o.data.vertices]
            out=validate_weights(rows,allowed);sig=signature(s.cage_source.data)
            if any(signature(x.data)!=sig for x in state['cages']):raise ValueError('Topología/UV final de jaulas no coincide')
            if not np.allclose(mesh_coords(state['cages'][0]),mesh_coords(s.cage_source),rtol=0,atol=1e-6):raise ValueError('Jaula interna cambió de posición')
            select(c,o)
            for x in state['cages']:x.select_set(True)
            r['candidate']={'garment':o.name,'rig':rig.name,'cages':[x.name for x in state['cages']]}
            return {**out,'cage_signature':sig}
        stages=[('Referencias',refs)]+([('Ajuste opcional',fit)] if s.prep_fit else [])+[('Preflight geométrico',check),('Skinning',skin),('Jaulas',cage),('Verificación final',verify)]
        ok=run_stages(stages,rollback,r);publish(c,r)
        self.report({'INFO'} if ok else {'WARNING'},s.prep_report)
        # FINISHED on rejection preserves diagnostic text and supports undo after rollback.
        return {'FINISHED'}

CLASSES=(ZK_OT_preflight,ZK_OT_prepare)
