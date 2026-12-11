"""Native Blender curve editing, quad refinement copies and decorative stitching."""
import bpy, math, json
from mathutils import Vector
from bpy.props import BoolProperty
from .atelier import outline,quad_refine,stitch_segments
from .sketch import TEE, validate

class ZK_OT_bezier_seed(bpy.types.Operator):
    bl_idname='zk.bezier_seed';bl_label='Crear patrón Bézier editable';bl_options={'REGISTER','UNDO'}
    reuse: BoolProperty(default=False,options={'SKIP_SAVE'})
    def execute(self,c):
        try:
            if c.mode!='OBJECT':raise ValueError('Usa Object Mode.')
            pts=TEE;source=None;source_plane=0.0
            if self.reuse:
                source=c.object;data=json.loads(source['zk_sketch']);pts=data['points'];validate(pts);source_plane=float(data['plane'])
            if len(pts)>32:raise ValueError('Reduce a 32 anclas antes de convertir.')
            curve=bpy.data.curves.new('ZK Patrón Bézier','CURVE');curve.dimensions='3D';curve.resolution_u=12
            sp=curve.splines.new('BEZIER');sp.bezier_points.add(len(pts)-1);sp.use_cyclic_u=True
            cursor=c.scene.cursor.location
            for p,(x,z) in zip(sp.bezier_points,pts):
                p.co=(x,source_plane,z);p.handle_left_type='VECTOR';p.handle_right_type='VECTOR'
            o=bpy.data.objects.new('ZK Patrón Bézier',curve);c.collection.objects.link(o);o.location=cursor if source is None else (0,0,0)
            if source is not None:o.matrix_world=source.matrix_world.copy()
            from . import choose
            choose(c,o);self.report({'INFO'},'Tab: editar curva. V: tipo de manija. Regresa a Object Mode para convertir.');return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_bezier_panel(bpy.types.Operator):
    bl_idname='zk.bezier_panel';bl_label='Curva → panel de tela';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):return c.object and c.object.type=='CURVE' and c.mode=='OBJECT'
    def execute(self,c):
        try:
            o=c.object;s=c.scene.zk_fashion
            if len(o.data.splines)!=1:raise ValueError('Usa una sola curva cerrada.')
            sp=o.data.splines[0]
            if sp.type!='BEZIER' or not sp.use_cyclic_u:raise ValueError('La curva debe ser Bézier y cerrada.')
            knots=[[tuple(o.matrix_world@p) for p in (k.co,k.handle_left,k.handle_right)] for k in sp.bezier_points]
            plane=knots[0][0][1]
            if any(abs(p[1]-plane)>1e-5 for k in knots for p in k):raise ValueError('Mantén anclas y manijas en un plano frontal XZ.')
            pts=outline([[(p[0],p[2]) for p in k] for k in knots],s.curve_samples)
            # Independent panels: use existing validated sewing topology; preserve source curve.
            from .draw_ui import make
            make(c,pts,set(),False,plane);c.object['zk_curve_source']=o.name;c.object['zk_curve_samples']=s.curve_samples
            self.report({'INFO'},'Panel generado; curva original intacta.');return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_quad_copy(bpy.types.Operator):
    bl_idname='zk.quad_copy';bl_label='Copia en quads para escultura';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):return c.object and c.object.type=='MESH' and c.mode=='OBJECT'
    def execute(self,c):
        try:
            o=c.object;me=o.data
            if o.modifiers or o.vertex_groups or me.shape_keys:raise ValueError('Usa una copia estática sin modificadores, pesos ni shape keys. No se altera el original.')
            if len(me.uv_layers)!=1:raise ValueError('Se requiere una sola capa UV.')
            me.calc_loop_triangles();uv=me.uv_layers.active.data
            tris=list(me.loop_triangles);v=[tuple(p.co) for p in me.vertices];f=[tuple(t.vertices) for t in tris];u=[[tuple(uv[i].uv) for i in t.loops] for t in tris]
            vv,ff,uu,parents=quad_refine(v,f,u,c.scene.zk_fashion.quad_limit)
            out=bpy.data.meshes.new('ZK Quads');out.from_pydata(vv,[],ff);out.update();layer=out.uv_layers.new(name='UVMap')
            for mat in me.materials:out.materials.append(mat)
            for p,q,j in zip(out.polygons,uu,parents):
                src=me.polygons[tris[j].polygon_index];p.material_index=src.material_index;p.use_smooth=src.use_smooth
                for k,co in zip(p.loop_indices,q):layer.data[k].uv=co
            n=bpy.data.objects.new(o.name+'_Quads',out);c.collection.objects.link(n);n.matrix_world=o.matrix_world.copy();n['zk_quad_source']=o.name;n['zk_quad_note']='Refinamiento, no retopología ni exportación UGC'
            from . import choose
            choose(c,n);self.report({'INFO'},f'{len(ff)} quads; copia para esculpir. No exportar directamente sin optimizar.');return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

class ZK_OT_decorative_stitch(bpy.types.Operator):
    bl_idname='zk.decorative_stitch';bl_label='Puntadas sobre aristas seleccionadas';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):return c.object and c.object.type=='MESH' and c.mode=='OBJECT'
    def execute(self,c):
        try:
            o=c.object;s=c.scene.zk_fashion
            if o.modifiers:raise ValueError('Usa malla estática; las aristas se leen antes de modificadores.')
            edges=[tuple(e.vertices) for e in o.data.edges if e.select];normal=o.matrix_world.to_3x3().inverted().transposed()
            v=[tuple(o.matrix_world@p.co+(normal@p.normal).normalized()*s.stitch_offset) for p in o.data.vertices]
            dashes=stitch_segments(v,edges,s.stitch_spacing,s.stitch_length)
            curve=bpy.data.curves.new('ZK Puntadas','CURVE');curve.dimensions='3D';curve.bevel_depth=s.stitch_radius;curve.bevel_resolution=1;curve.use_fill_caps=True
            for pts in dashes:
                sp=curve.splines.new('POLY');sp.points.add(len(pts)-1)
                for p,q in zip(sp.points,pts):p.co=(*q,1)
            mat=bpy.data.materials.new('ZK Hilo');mat.diffuse_color=(.72,.56,.34,1);curve.materials.append(mat)
            n=bpy.data.objects.new(o.name+'_Puntadas',curve);c.collection.objects.link(n);n['zk_stitch_source']=o.name
            from . import choose
            choose(c,n);self.report({'INFO'},f'{len(dashes)} puntadas independientes para acabado o baking.');return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}

CLASSES=(ZK_OT_bezier_seed,ZK_OT_bezier_panel,ZK_OT_quad_copy,ZK_OT_decorative_stitch)
