import json
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from .fit_ui import mesh_coords
from .skinning import transfer_weights, ROOT_NAMES

class ZK_OT_skin(bpy.types.Operator):
    bl_idname='zk.skin_reference'; bl_label='Transferir pesos y vincular rig (copia)'; bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        s=c.scene.zk_fashion; clone=None; mesh=None
        try:
            o=c.object; body=s.skin_source
            if c.mode!='OBJECT' or not o or o.type!='MESH' or not body or body.type!='MESH' or body==o: raise ValueError('Object Mode: selecciona prenda activa y cuerpo riggeado distinto')
            if o.modifiers or o.vertex_groups or o.data.shape_keys or o.parent or o.constraints or o.animation_data: raise ValueError('Usa una prenda estática, sin pesos ni modificadores')
            if len(body.modifiers)!=1 or body.modifiers[0].type!='ARMATURE' or body.data.shape_keys: raise ValueError('El cuerpo requiere solo un modificador Armature y no shape keys')
            mod=body.modifiers[0]; rig=mod.object
            if not rig or rig.type!='ARMATURE' or rig.data.pose_position!='REST' or not mod.use_vertex_groups or mod.use_bone_envelopes or mod.vertex_group or mod.invert_vertex_group: raise ValueError('Usa un rig en Rest Position con pesos de vértice, sin máscaras ni envolventes')
            if max(len(x.data.vertices) for x in (o,body))>100000 or not len(o.data.vertices): raise ValueError('Límite: 100.000 vértices por objeto; prenda no vacía')
            allowed={b.name for b in rig.data.bones if b.use_deform and b.name.casefold() not in ROOT_NAMES}
            all_bones={b.name for b in rig.data.bones}; group_names={g.index:g.name for g in body.vertex_groups if g.name in all_bones}
            weights=[{group_names[g.group]:g.weight for g in v.groups if g.group in group_names} for v in body.data.vertices]
            src=mesh_coords(body); p=mesh_coords(o); body.data.calc_loop_triangles(); tri=[tuple(t.vertices) for t in body.data.loop_triangles]
            if not tri or len(tri)>200000 or not np.isfinite(src).all() or not np.isfinite(p).all(): raise ValueError('Geometría de referencia inválida o demasiado densa')
            limit=float(np.linalg.norm(np.ptp(src,axis=0)))*s.skin_distance/100
            if limit<=1e-9: raise ValueError('Referencia sin dimensiones')
            tree=BVHTree.FromPolygons(src.tolist(),tri,all_triangles=True)
            hits=[]
            for i,co in enumerate(p):
                loc,_,idx,dist=tree.find_nearest(co.tolist(),limit)
                if idx is None: raise ValueError(f'Vertice {i} fuera del radio: alinea la prenda')
                hits.append((idx,tuple(loc),float(dist)))
            result,r=transfer_weights(src,tri,weights,hits,allowed,limit,s.skin_loss/100)
            mesh=o.data.copy();clone=o.copy();clone.data=mesh;clone.name=o.name+'_ZK_SKIN';c.collection.objects.link(clone)
            groups={name:clone.vertex_groups.new(name=name) for name in r['bones_used']}
            for i,w in enumerate(result):
                for name,x in w.items():groups[name].add([i],x,'REPLACE')
            arm=clone.modifiers.new('ZK Skin · referencia','ARMATURE');arm.object=rig;arm.use_vertex_groups=True;arm.use_bone_envelopes=False
            c.view_layer.update()
            names={g.index:g.name for g in clone.vertex_groups}; err=0.; max_inf=0
            for v in mesh.vertices:
                active=[(names[g.group],g.weight) for g in v.groups if g.weight>0]
                if not active or len(active)>4 or any(n not in allowed for n,_ in active): raise ValueError('La copia no cumple control de influencias')
                err=max(err,abs(sum(x for _,x in active)-1));max_inf=max(max_inf,len(active))
            if err>1e-5: raise ValueError('La copia no cumple normalización')
            r.update({'source':body.name,'rig':rig.name,'garment':o.name,'copy':clone.name,'actual_max_influences':max_inf,'actual_normalization_error':err,'r15_validated':False,'cages_validated':False,'pose_validated':False})
            t=bpy.data.texts.get('ZK_Pesos.json') or bpy.data.texts.new('ZK_Pesos.json');t.clear();t.write(json.dumps(r,indent=2,ensure_ascii=False))
            s.skin_report=f"{len(result)} vértices · {max_inf} influencias máx. · pérdida {r['max_loss']:.1%}"
            for obj in c.selected_objects:obj.select_set(False)
            clone.select_set(True);c.view_layer.objects.active=clone
            self.report({'INFO'},'Copia vinculada; cambia el rig a Pose Position para probar movimiento');return {'FINISHED'}
        except Exception as ex:
            if clone is not None:bpy.data.objects.remove(clone,do_unlink=True)
            if mesh is not None and mesh.users==0:bpy.data.meshes.remove(mesh)
            s.skin_report=str(ex);self.report({'ERROR'},str(ex));return {'CANCELLED'}

CLASSES=(ZK_OT_skin,)
