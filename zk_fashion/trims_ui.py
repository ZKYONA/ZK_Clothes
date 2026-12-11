"""Generate separate mesh details from selected vertices/edges of a static garment."""
import bpy
from .trims import edge_path,zipper,cord,buttons

class ZK_OT_trim(bpy.types.Operator):
    bl_idname='zk.fashion_trim';bl_label='Generar detalle 3D';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):return c.object and c.object.type=='MESH' and c.mode=='OBJECT'
    def execute(self,c):
        try:
            source=c.object;s=c.scene.zk_fashion
            if source.modifiers or source.data.shape_keys or source.vertex_groups:raise ValueError('Usa una copia estática sin modificadores, pesos ni shape keys.')
            mat=source.matrix_world.to_3x3().inverted().transposed()
            v=[tuple(source.matrix_world@p.co) for p in source.data.vertices]
            if s.trim_kind=='BUTTON':
                ids=[p.index for p in source.data.vertices if p.select];fun=buttons;args=(s.trim_width*.5,s.trim_clearance)
            else:
                ids=edge_path(v,[tuple(e.vertices) for e in source.data.edges if e.select]);fun=zipper if s.trim_kind=='ZIP' else cord
                args=(s.trim_width,s.trim_pitch,s.trim_clearance) if s.trim_kind=='ZIP' else (s.trim_width*.25,s.trim_clearance)
            normals=[tuple((mat@source.data.vertices[i].normal).normalized()) for i in ids]
            m,r=fun([v[i] for i in ids],normals,*args)
            mesh=bpy.data.meshes.new('ZK Detalle '+s.trim_kind);mesh.from_pydata(m.v,[],m.f);mesh.update();uv=mesh.uv_layers.new(name='UVMap')
            for name,col,metal,rough in [('ZK Cinta / hilo',(.055,.035,.03,1),0,.8),('ZK Metal cepillado',(.55,.35,.14,1),.87,.31),('ZK Herraje',(.32,.20,.10,1),.72,.27)]:
                ma=bpy.data.materials.new(name);ma.use_nodes=True;bs=ma.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=col;bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough;ma.diffuse_color=col;mesh.materials.append(ma)
            for p,u,k in zip(mesh.polygons,m.u,m.mat):
                p.material_index=k
                for i,co in zip(p.loop_indices,u):uv.data[i].uv=co
            obj=bpy.data.objects.new(source.name+'_ZK_'+s.trim_kind,mesh);c.collection.objects.link(obj);obj['zk_trim_source']=source.name;obj['zk_trim_note']='Detalle estático para high-poly/baking; UV por cara superpuestas; no UGC directo.'
            from . import choose
            choose(c,obj);self.report({'INFO'},f'{r["triangles"]} triángulos de detalle. Original intacto; bakea antes de exportar UGC.');return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
CLASSES=(ZK_OT_trim,)
