"""Non-destructive rest-space styling for trousers (Blender local Z up)."""
import bpy,json
from .silhouette import sculpt,transform_normal
class ZK_OT_silhouette(bpy.types.Operator):
    bl_idname='zk.trouser_silhouette';bl_label='Crear pantalón Atelier en copia';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        src=c.object;obj=mesh=None
        try:
            if c.mode!='OBJECT' or src is None or src.type!='MESH':raise ValueError('Selecciona un pantalón en Object Mode.')
            if src.data.shape_keys or any(m.type!='ARMATURE' for m in src.modifiers):raise ValueError('Aplica modificadores no rig / elimina shape keys en una copia primero.')
            if not src.data.uv_layers.active:raise ValueError('Se requiere UV activa.')
            # Blender local XYZ -> glTF convention; use only trousers oriented local Z up.
            to=lambda p:(p[0],p[2],-p[1]);back=lambda p:(p[0],-p[2],p[1]);points=[to(v.co) for v in src.data.vertices];src.data.calc_loop_triangles();tri=[tuple(f.vertices) for f in src.data.loop_triangles]
            s=c.scene.zk_fashion;q,b,r=sculpt(points,tri,s.silhouette_style,s.silhouette_strength)
            normals=[to(n.vector) for n in src.data.corner_normals];ln=[transform_normal(points[loop.vertex_index],n,b,s.silhouette_style,r['applied_strength']) for loop,n in zip(src.data.loops,normals)]
            mesh=src.data.copy();obj=src.copy();obj.data=mesh;obj.name=src.name+' · Atelier '+s.silhouette_style;c.collection.objects.link(obj)
            for v,p in zip(mesh.vertices,q):v.co=back(p)
            mesh.update();mesh.normals_split_custom_set([back(n) for n in ln]);mesh.update()
            obj['zk_silhouette_report']=json.dumps(r);obj['zk_silhouette_source']=src.name
            from . import choose
            choose(c,obj);s.silhouette_report=f"{r['changed_vertices']} vértices · {r['applied_strength']:.0%} intensidad · comprobar ajuste/rig";return {'FINISHED'}
        except Exception as e:
            if obj is not None:bpy.data.objects.remove(obj,do_unlink=True)
            if mesh is not None and mesh.users==0:bpy.data.meshes.remove(mesh)
            self.report({'ERROR'},str(e));return {'CANCELLED'}
CLASSES=(ZK_OT_silhouette,)
