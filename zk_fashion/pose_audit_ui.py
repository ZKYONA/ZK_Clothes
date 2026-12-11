import json
import bpy
import numpy as np
from .pose_audit import audit_pose,summarize

class ZK_OT_pose_audit(bpy.types.Operator):
    bl_idname='zk.pose_audit';bl_label='Auditar deformación en poses';bl_options={'REGISTER'}
    def execute(self,c):
        s=c.scene.zk_fashion;o=c.object;scene=c.scene
        original=(scene.frame_current,scene.frame_subframe); changed=False
        try:
            if c.mode!='OBJECT' or not o or o.type!='MESH' or o.data.shape_keys or len(o.modifiers)!=1 or o.modifiers[0].type!='ARMATURE':raise ValueError('Selecciona una prenda con solo Armature y sin shape keys en Object Mode')
            mod=o.modifiers[0];rig=mod.object
            if not mod.show_viewport or not rig or rig.type!='ARMATURE' or rig.data.pose_position!='POSE':raise ValueError('Activa Armature y Pose Position')
            if not 3<=len(o.data.vertices)<=100000 or len(o.data.edges)>300000 or len(o.data.polygons)>200000:raise ValueError('Prenda vacía o demasiado densa')
            if s.pose_use_range:
                start,end,step=s.pose_start,s.pose_end,s.pose_step
                if end<start or (end-start)//step+1+int((end-start)%step!=0)>32:raise ValueError('Rango inválido o superior a 32 muestras')
                frames=list(range(start,end+1,step));frames+=[] if frames[-1]==end else [end]
            else:frames=[original[0]+original[1]]
            def coords(mesh):
                a=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',a);return a.reshape(-1,3).astype(float)
            rest=coords(o.data);o.data.calc_loop_triangles();edges=[tuple(e.vertices) for e in o.data.edges];tri=[tuple(t.vertices) for t in o.data.loop_triangles];faces=[tuple(p.vertices) for p in o.data.polygons]
            # Use fixed rest triangulation: concave n-gons can triangulate differently when posed.
            samples=[]
            for frame in frames:
                if s.pose_use_range:changed=True;scene.frame_set(frame)
                dg=c.evaluated_depsgraph_get();ev=o.evaluated_get(dg);m=ev.to_mesh()
                try:
                    if m is None or len(m.vertices)!=len(rest) or [tuple(p.vertices) for p in m.polygons]!=faces or [tuple(e.vertices) for e in m.edges]!=edges:raise ValueError('La evaluación cambió la topología')
                    r=audit_pose(rest,coords(m),edges,tri,stretch=s.pose_stretch,compression=s.pose_compression)
                finally:ev.to_mesh_clear()
                samples.append((frame,r))
            summary=summarize(samples);report={'object':o.name,'rig':rig.name,'coordinate_space':'mesh_local','scope':'edge/area strain only; not collisions or catalogue validation','summary':summary,'samples':[{'frame':f,**r} for f,r in samples]}
            txt=bpy.data.texts.get('ZK_Poses.json') or bpy.data.texts.new('ZK_Poses.json');txt.clear();txt.write(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False))
            s.pose_report=f"{len(samples)} muestras · {len(summary['failed_frames'])} fuera de umbral · {summary['affected_vertex_count']} vértices"
            self.report({'INFO' if summary['within_thresholds'] else 'WARNING'},s.pose_report);return {'FINISHED'}
        except Exception as ex:
            s.pose_report=str(ex);self.report({'ERROR'},str(ex));return {'CANCELLED'}
        finally:
            if changed:scene.frame_set(original[0],subframe=original[1])

CLASSES=(ZK_OT_pose_audit,)
