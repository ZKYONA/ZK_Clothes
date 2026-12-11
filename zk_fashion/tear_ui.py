import bpy, json
from .tear import cut

class ZK_OT_tear(bpy.types.Operator):
    bl_idname='zk.tear_cloth';bl_label='Crear rotura con reborde (copia)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        o=c.object;s=c.scene.zk_fashion
        try:
            if not o or o.type!='MESH' or o.mode!='OBJECT':raise ValueError('Selecciona una malla triangulada en Object Mode')
            m=o.data
            if m.shape_keys or any(mod.type!='ARMATURE' for mod in o.modifiers):raise ValueError('Aplica modificadores de geometría antes de cortar; shape keys no compatibles')
            if len(m.uv_layers)!=1 or any(len(p.vertices)!=3 for p in m.polygons):raise ValueError('Se requiere malla triangulada con una UV y vértices soldados')
            f=[tuple(p.vertices) for p in m.polygons];v=[tuple(x.co) for x in m.vertices];sel=[p.index for p in m.polygons if p.select]
            keep,rim,r=cut(v,f,sel,s.tear_gap,s.budget)
            new=m.copy();out=o.copy();out.data=new
            # Rebuild only topology; retain all existing vertices / vertex-group indices.
            uv=m.uv_layers.active;old_uv=[tuple(tuple(uv.data[i].uv) for i in p.loop_indices) for p in m.polygons]
            new.clear_geometry();new.from_pydata(v,[],[f[i] for i in keep]+rim);new.update()
            for mat in m.materials:
                if mat and mat.name not in new.materials:new.materials.append(mat)
            nuv=new.uv_layers.active or new.uv_layers.new(name=uv.name)
            # Narrow strip sampled within atlas; may overlap an existing chart.
            for p,i in zip(new.polygons,keep):
                p.material_index=m.polygons[i].material_index;p.use_smooth=m.polygons[i].use_smooth
                for li,q in zip(p.loop_indices,old_uv[i]):nuv.data[li].uv=q
            count=len(rim)//2
            for k,p in enumerate(list(new.polygons)[len(keep):]):
                a=(k//2+.1)/count;b=(k//2+.9)/count
                coords=((a,.491),(b,.491),(b,.509)) if k%2==0 else ((a,.491),(b,.509),(a,.509))
                for li,q in zip(p.loop_indices,coords):nuv.data[li].uv=q
                p.material_index=m.polygons[sel[0]].material_index
            # Mesh reconstruction drops vertex deform data; restore by original index.
            for vert in m.vertices:
                for g in vert.groups:out.vertex_groups[g.group].add([vert.index],g.weight,'REPLACE')
            out.name=o.name+' · Tear';out['zk_tear_report']=json.dumps(r);c.collection.objects.link(out)
            for obj in c.selected_objects:obj.select_set(False)
            out.select_set(True);c.view_layer.objects.active=out;s.tear_report=f"Hueco: {r['hole_boundary_vertices']} vértices · {r['triangles_after']} tris. Revisa UV y ajuste."
            self.report({'INFO'},s.tear_report);return {'FINISHED'}
        except Exception as e:
            s.tear_report=str(e);self.report({'ERROR'},str(e));return {'CANCELLED'}
CLASSES=(ZK_OT_tear,)
