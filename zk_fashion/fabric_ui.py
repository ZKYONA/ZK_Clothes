"""Reusable UV-based image materials; new object and material, original stays intact."""
import bpy
from pathlib import Path
FABRICS=('Cotton','Denim','Satin','Knit','Sport','Leather')
ROOT=Path(__file__).parent/'fabrics'
class ZK_OT_fabric_copy(bpy.types.Operator):
    bl_idname='zk.fabric_copy';bl_label='Aplicar tejido en copia';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        src=c.object
        if c.mode!='OBJECT' or src is None or src.type!='MESH' or not src.data.uv_layers.active:
            self.report({'ERROR'},'Selecciona una malla con UV en Object Mode.');return {'CANCELLED'}
        s=c.scene.zk_fashion;k=s.fabric_image_key
        if k not in FABRICS:return {'CANCELLED'}
        # One material for the full copy by design; replaces existing finishes on that copy only.
        m=None;obj=None;mesh=None;loaded=[]
        try:
            m=bpy.data.materials.new('ZK / '+k);m.use_nodes=True;ns=m.node_tree.nodes;ls=m.node_tree.links;p=ns.get('Principled BSDF');uv=ns.new('ShaderNodeUVMap');uv.uv_map=src.data.uv_layers.active.name;uv.location=(-750,200)
            def tex(suffix,space,xy):
                im=bpy.data.images.load(str(ROOT/f'{k}_{suffix}.png'),check_existing=False);loaded.append(im);im.colorspace_settings.name=space;im.pack();t=ns.new('ShaderNodeTexImage');t.image=im;t.label=suffix;t.location=xy;ls.new(uv.outputs['UV'],t.inputs['Vector']);return t
            col=tex('Color','sRGB',(-500,300));normal=tex('Normal','Non-Color',(-500,0));orm=tex('ORM','Non-Color',(-500,-300));nm=ns.new('ShaderNodeNormalMap');nm.location=(-180,0);nm.inputs['Strength'].default_value=s.fabric_normal_strength;sep=ns.new('ShaderNodeSeparateColor');sep.mode='RGB';sep.location=(-180,-300)
            ls.new(col.outputs['Color'],p.inputs['Base Color']);ls.new(normal.outputs['Color'],nm.inputs['Color']);ls.new(nm.outputs['Normal'],p.inputs['Normal']);ls.new(orm.outputs['Color'],sep.inputs['Color']);ls.new(sep.outputs['Green'],p.inputs['Roughness']);ls.new(sep.outputs['Blue'],p.inputs['Metallic']);p.location=(100,160);ns.get('Material Output').location=(430,160)
            obj=src.copy();mesh=src.data.copy();obj.data=mesh;obj.name=src.name+' · '+k;c.collection.objects.link(obj);mesh.materials.clear();mesh.materials.append(m)
            for f in mesh.polygons:f.material_index=0
            for ob in c.selected_objects:ob.select_set(False)
            obj.select_set(True);c.view_layer.objects.active=obj;obj['zk_fabric_preset']=k;s.fabric_image_report='Copia creada con 3 mapas PNG empaquetados; original intacto.';return {'FINISHED'}
        except Exception as e:
            if obj:bpy.data.objects.remove(obj,do_unlink=True)
            if mesh and mesh.users==0:bpy.data.meshes.remove(mesh)
            if m and m.users==0:bpy.data.materials.remove(m)
            for im in loaded:
                if im.users==0:bpy.data.images.remove(im)
            self.report({'ERROR'},str(e));return {'CANCELLED'}
CLASSES=(ZK_OT_fabric_copy,)
