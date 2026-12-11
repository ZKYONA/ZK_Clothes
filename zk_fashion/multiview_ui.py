"""Two editable XZ outlines. Active front, other lateral. No semantic AI."""
import bpy,json
from .garment_ui import source,create
from .multiview import multiview

class ZK_OT_multiview(bpy.types.Operator):
    bl_idname='zk.multiview';bl_label='Frente + lateral → prenda 3D';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            front,sp,p,y=source(c);others=[o for o in c.selected_objects if o!=front]
            if len(others)!=1 or others[0].type!='CURVE':raise ValueError('Selecciona exactamente dos curvas: lateral y frente activo al final.')
            side=others[0]
            if len(side.data.splines)!=1:raise ValueError('Lateral: usa una única curva POLY cerrada.')
            spline=side.data.splines[0]
            if spline.type!='POLY' or not spline.use_cyclic_u:raise ValueError('Lateral: usa una curva POLY cerrada.')
            coords=[side.matrix_world@a.co.to_3d() for a in spline.points]
            if any(abs(a.y-coords[0].y)>1e-5 for a in coords):raise ValueError('Lateral: mantén el contorno en el plano XZ.')
            saved=json.loads(front.get('zk_loft_open','{}'))
            if saved.get('count')!=len(p):raise ValueError('Marca y confirma aberturas de la curva frontal primero.')
            s=c.scene.zk_fashion
            d=multiview(p,saved['edges'],[(a.x,a.z) for a in coords],s.mv_depth,s.mv_blend,s.thickness,s.sketch_density,s.budget,y,s.loft_back,s.loft_expected)
            o=create(c,d,front.name+' · Doble vista');o['zk_side_source']=side.name
            r=d['report'];s.mv_report=f"{r['triangles']} tris · error lateral {r['side_edge_mae_before']:.3f} → {r['side_edge_mae_after']:.3f}";self.report({'INFO'},s.mv_report);return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
CLASSES=(ZK_OT_multiview,)
