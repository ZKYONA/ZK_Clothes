import json
import bpy
from .weight_refine import refine, ROOT

class ZK_OT_refine_weights(bpy.types.Operator):
    bl_idname='zk.refine_weights';bl_label='Suavizar pesos (copia protegida)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        s=c.scene.zk_fashion;clone=None;mesh=None
        try:
            o=c.object
            if c.mode!='OBJECT' or not o or o.type!='MESH':raise ValueError('Selecciona prenda riggeada en Object Mode')
            if len(o.modifiers)!=1 or o.modifiers[0].type!='ARMATURE' or o.data.shape_keys or o.constraints or o.animation_data:raise ValueError('Requiere malla simple con un único Armature')
            mod=o.modifiers[0];rig=mod.object
            if not rig or rig.type!='ARMATURE' or not mod.use_vertex_groups or mod.use_bone_envelopes or mod.vertex_group or mod.invert_vertex_group:raise ValueError('Armature con pesos de vértice sin máscaras')
            allowed={b.name for b in rig.data.bones if b.use_deform and b.name.casefold() not in ROOT}
            groups={g.index:g.name for g in o.vertex_groups}
            if any(g.lock_weight or g.name not in allowed for g in o.vertex_groups):raise ValueError('No se admiten grupos bloqueados o ajenos al esqueleto')
            weights=[{groups[g.group]:g.weight for g in v.groups if g.weight>0} for v in o.data.vertices]
            locked=[v.index for v in o.data.vertices if v.select] if s.weight_protect_selected else []
            result,r=refine(weights,[tuple(e.vertices) for e in o.data.edges],allowed,locked=locked,iterations=s.weight_iterations,strength=s.weight_strength,max_change=s.weight_change)
            if not r['changed']:raise ValueError('No se encontró una mejora dentro de los límites')
            mesh=o.data.copy();clone=o.copy();clone.data=mesh;clone.name=o.name+'_ZK_WEIGHTS';c.collection.objects.link(clone)
            clone.vertex_groups.clear();new={name:clone.vertex_groups.new(name=name) for name in sorted({k for w in result for k in w})}
            for i,w in enumerate(result):
                for k,v in w.items():new[k].add([i],v,'REPLACE')
            c.view_layer.update()
            for v in mesh.vertices:
                w=[g.weight for g in v.groups if g.weight>0]
                if not 1<=len(w)<=4 or abs(sum(w)-1)>1e-5:raise ValueError('Fallo de verificación de pesos en copia')
            r.update({'original':o.name,'copy':clone.name,'scope':'regularización de pesos, no optimización por pose'})
            t=bpy.data.texts.get('ZK_RefinadoPesos.json') or bpy.data.texts.new('ZK_RefinadoPesos.json');t.clear();t.write(json.dumps(r,indent=2,ensure_ascii=False))
            s.weight_report=f"{r['changed']} vértices · energía {r['energy_before']:.4f} → {r['energy_after']:.4f}"
            for obj in c.selected_objects:obj.select_set(False)
            clone.select_set(True);c.view_layer.objects.active=clone
            return {'FINISHED'}
        except Exception as ex:
            if clone is not None:bpy.data.objects.remove(clone,do_unlink=True)
            if mesh is not None and mesh.users==0:bpy.data.meshes.remove(mesh)
            s.weight_report=str(ex);self.report({'WARNING'},str(ex));return {'CANCELLED'}

CLASSES=(ZK_OT_refine_weights,)
