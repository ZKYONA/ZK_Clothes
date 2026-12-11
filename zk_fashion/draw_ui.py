"""Blender modal sketch tool. Geometry can be tested separately in sketch.py."""
import bpy, json, math
from mathutils import Vector
from bpy_extras import view3d_utils as vu
from bpy.props import BoolProperty
from .sketch import build, validate, TEE, TEE_OPEN
from .tailoring import stitch, closed_shell
from collections import Counter

def make(c,pts,opens,pair,plane):
    from . import choose, material, cloth
    s=c.scene.zk_fashion
    v,e,f,p,u,r=build(pts,s.sketch_density,s.budget,pair,opens,s.sketch_depth,plane)
    me=bpy.data.meshes.new('ZK Trazo');me.from_pydata(v,e,f);me.update();o=bpy.data.objects.new('ZK Trazo cosido' if pair else 'ZK Panel dibujado',me);c.collection.objects.link(o)
    uv=me.uv_layers.new(name='UVMap')
    for l in me.loops:uv.data[l.index].uv=u[l.vertex_index]
    me.materials.append(material(s.fabric));o['zk_sketch']=json.dumps({'points':pts,'open_edges':sorted(opens),'pair':pair,'plane':plane,'report':r});o['zk_pattern']='sketch_pair' if pair else 'sketch_panel'
    if pair:
        o['zk_seams']=json.dumps(e);o['zk_original_faces']=json.dumps(f)
        g=o.vertex_groups.new(name='ZK_Pin');
        if p:g.add(p,1,'REPLACE')
        cloth(o,s.fabric,g.name if p else '',True);c.scene.frame_set(1)
    choose(c,o);return r

class ZK_OT_sketch(bpy.types.Operator):
    bl_idname='zk.sketch';bl_label='Dibujar contorno → polígonos';bl_options={'REGISTER','UNDO'}
    reuse: BoolProperty(name='Redibujar contorno guardado',default=False,options={'SKIP_SAVE'})
    def invoke(self,c,event):
        if c.area.type!='VIEW_3D' or c.mode!='OBJECT':self.report({'ERROR'},'Usa vista 3D y Object Mode.');return {'CANCELLED'}
        self.region=next((r for r in c.area.regions if r.type=='WINDOW'),None);self.rv=c.space_data.region_3d;self.area=c.area;self.plane=c.scene.cursor.location.y
        if not self.region or not self.rv:return {'CANCELLED'}
        self.points=[];self.opens=set();self.closed=False;self.drag=False;self.last=None;self.move=None;self.pair=c.scene.zk_fashion.sketch_pair;self.cursor=None
        if self.reuse:
            try:
                data=json.loads(c.object['zk_sketch']);pts=data['points'];validate(pts);self.points=[tuple(p) for p in pts];self.opens=set(data['open_edges']);self.pair=bool(data['pair']);self.plane=float(data['plane']);self.closed=True
            except Exception:
                self.report({'ERROR'},'Selecciona un dibujo ZK 0.3 válido.');return {'CANCELLED'}
        self.handle=bpy.types.SpaceView3D.draw_handler_add(self.preview,(), 'WINDOW','POST_PIXEL');c.window_manager.modal_handler_add(self);self.status();return {'RUNNING_MODAL'}
    def status(self):
        self.area.header_text_set(('O: abertura · P: panel/doble · Arrastra punto · Enter: crear · Esc: cancelar' if self.closed else 'Clic / arrastra: dibujar · Backspace: borrar · Enter: cerrar contorno · Esc: cancelar'))
        self.area.tag_redraw()
    def finish(self):
        if getattr(self,'handle',None):bpy.types.SpaceView3D.draw_handler_remove(self.handle,'WINDOW');self.handle=None
        self.area.header_text_set(None);self.area.tag_redraw()
    def cancel(self,c):self.finish()
    def screen(self,p):return vu.location_3d_to_region_2d(self.region,self.rv,Vector((p[0],self.plane,p[1])))
    def project(self,m):
        a=vu.region_2d_to_origin_3d(self.region,self.rv,m,clamp=10000);b=vu.region_2d_to_vector_3d(self.region,self.rv,m)
        if abs(b.y)<1e-5:return None
        t=(self.plane-a.y)/b.y
        if t<0 and self.rv.is_perspective:return None
        q=a+t*b;return (q.x,q.z)
    def preview(self):
        if bpy.context.area!=self.area or bpy.context.region!=self.region:return
        import gpu,blf
        from gpu_extras.batch import batch_for_shader
        ps=[self.screen(p) for p in self.points];shader=gpu.shader.from_builtin('UNIFORM_COLOR')
        def line(a,b,col):
            if a is None or b is None:return
            batch=batch_for_shader(shader,'LINES',{'pos':[tuple(a),tuple(b)]});shader.bind();shader.uniform_float('color',col);batch.draw(shader)
        for i in range(len(ps) if self.closed else max(0,len(ps)-1)):line(ps[i],ps[(i+1)%len(ps)],(1,.28,.18,1) if i in self.opens else (.35,.9,.7,1))
        if ps and not self.closed:line(ps[-1],self.cursor,(.8,.8,.8,1))
        for p in ps:
            if p is None:continue
            x,y=p;line((x-4,y),(x+4,y),(1,.85,.45,1));line((x,y-4),(x,y+4),(1,.85,.45,1))
        blf.position(0,20,45,0);blf.size(0,15);blf.color(0,1,.88,.65,1);blf.draw(0,f'ZK SKETCH  |  {len(ps)} puntos  |  '+('doble panel · ' if self.pair else 'panel único · ')+('rojo = abertura' if self.closed else 'dibuja en vista frontal'))
    def modal(self,c,event):
        if c.area!=self.area or c.mode!='OBJECT':self.finish();return {'CANCELLED'}
        m=(event.mouse_x-self.region.x,event.mouse_y-self.region.y);inside=0<=m[0]<self.region.width and 0<=m[1]<self.region.height;self.cursor=m if inside else None
        if event.type in {'ESC','RIGHTMOUSE'} and event.value=='PRESS':self.finish();return {'CANCELLED'}
        if event.type in {'MIDDLEMOUSE','WHEELUPMOUSE','WHEELDOWNMOUSE','NUMPAD1','NUMPAD3','NUMPAD7','NUMPAD5'}:return {'PASS_THROUGH'}
        if event.type=='P' and event.value=='PRESS':
            self.pair=not self.pair;self.report({'INFO'},'Frente + espalda' if self.pair else 'Panel individual');self.status();return {'RUNNING_MODAL'}
        if event.type in {'RET','NUMPAD_ENTER'} and event.value=='PRESS':
            try:
                validate(self.points)
                if not self.closed:self.closed=True;self.drag=False;self.status();return {'RUNNING_MODAL'}
                r=make(c,self.points,self.opens,self.pair,self.plane)
            except ValueError as ex:self.report({'WARNING'},str(ex));return {'RUNNING_MODAL'}
            self.finish();self.report({'INFO'},f"{r['surface_triangles']} tris de tela; {r['predicted_closed_triangles']} con grosor; calidad {r['pattern_mean_before']:.2f} → {r['pattern_mean_after']:.2f}.");return {'FINISHED'}
        if event.type=='BACK_SPACE' and event.value=='PRESS':
            if self.closed:self.closed=False;self.opens.clear()
            elif self.points:self.points.pop()
            self.status();return {'RUNNING_MODAL'}
        if event.type=='O' and event.value=='PRESS' and self.closed and inside:
            ps=[self.screen(p) for p in self.points]
            def dist(i):
                a,b=ps[i],ps[(i+1)%len(ps)]
                if a is None or b is None:return 1e9
                a,b=Vector(a),Vector(b);d=b-a;t=max(0,min(1,(Vector(m)-a).dot(d)/max(d.length_squared,1e-8)));return (Vector(m)-a-t*d).length
            i=min(range(len(ps)),key=dist)
            if dist(i)<30:self.opens.symmetric_difference_update({i})
        if event.type=='LEFTMOUSE':
            if event.value=='RELEASE':self.drag=False;self.move=None
            elif event.value=='PRESS' and inside:
                if self.closed:
                    ps=[self.screen(p) for p in self.points];ds=[(Vector(m)-p).length if p is not None else 1e9 for p in ps];i=min(range(len(ds)),key=ds.__getitem__);self.move=i if ds[i]<18 else None
                else:self.drag=True;self.last=m;self.add(m)
        if event.type=='MOUSEMOVE' and inside:
            if self.move is not None:
                q=self.project(m)
                if q is not None:self.points[self.move]=q
            elif self.drag and self.last and math.dist(m,self.last)>=18:self.last=m;self.add(m)
        self.area.tag_redraw();return {'RUNNING_MODAL'}
    def add(self,m):
        p=self.project(m)
        if p is None:return
        if len(self.points)>=96:return
        if not self.points or math.dist(p,self.points[-1])>.001:self.points.append(p)

class ZK_OT_sketch_demo(bpy.types.Operator):
    bl_idname='zk.sketch_demo';bl_label='Ejemplo de contorno de polera';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        if c.mode!='OBJECT':return {'CANCELLED'}
        try:make(c,[(x+c.scene.cursor.location.x,z+c.scene.cursor.location.z) for x,z in TEE],TEE_OPEN,True,c.scene.cursor.location.y)
        except ValueError as ex:self.report({'ERROR'},str(ex));return {'CANCELLED'}
        return {'FINISHED'}

class ZK_OT_sketch_close(bpy.types.Operator):
    bl_idname='zk.sketch_close';bl_label='Crear copia con grosor del dibujo';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        from . import active_mesh,choose
        o=active_mesh(c);s=c.scene.zk_fashion
        if not o or o.get('zk_pattern') not in ('sketch_pair','sketch_panel','sketch_assembly'):self.report({'ERROR'},'Selecciona un dibujo ZK original.');return {'CANCELLED'}
        pair=o['zk_pattern'] in ('sketch_pair','sketch_assembly')
        if pair and (len(o.modifiers)!=1 or o.modifiers[0].type!='CLOTH'):self.report({'ERROR'},'La pareja original necesita solo Cloth.');return {'CANCELLED'}
        ev=o.evaluated_get(c.evaluated_depsgraph_get());me=ev.to_mesh()
        try:
            f=[tuple(p.vertices) for p in o.data.polygons];v=[tuple(p.co) for p in me.vertices]
            if len(v)!=len(o.data.vertices) or f!=[tuple(p.vertices) for p in me.polygons] or not o.data.uv_layers.active:raise ValueError('Topología o UV modificadas.')
            uv=[tuple(tuple(o.data.uv_layers.active.data[i].uv) for i in q.loop_indices) for q in o.data.polygons]
            r={}
            if pair:
                if f!=[tuple(x) for x in json.loads(o['zk_original_faces'])]:raise ValueError('Topología original alterada; vuelve a dibujar.')
                v,f,r=stitch(v,f,json.loads(o['zk_seams']),s.seam_gap)
                if o['zk_pattern']=='sketch_assembly' and r['boundary_loops']!=json.loads(o['zk_assembly'])['report']['expected_openings']:raise ValueError('Número de aberturas cambió.')
            v,f,uv,report=closed_shell(v,f,uv,s.thickness)
            if report['triangles']>s.budget:raise ValueError('Copia excede presupuesto.')
        except Exception as ex:self.report({'ERROR'},str(ex));return {'CANCELLED'}
        finally:ev.to_mesh_clear()
        mesh=bpy.data.meshes.new(o.name+'_Grosor');mesh.from_pydata(v,[],f);mesh.update();new=bpy.data.objects.new(o.name+'_Grosor',mesh);c.collection.objects.link(new);new.matrix_world=o.matrix_world.copy();layer=mesh.uv_layers.new(name='UVMap')
        for poly,coords in zip(mesh.polygons,uv):
            for i,coord in zip(poly.loop_indices,coords):layer.data[i].uv=coord
        for mat in o.data.materials:mesh.materials.append(mat)
        new['zk_seam_report']=json.dumps({**r,**report});choose(c,new);return {'FINISHED'}

CLASSES=(ZK_OT_sketch,ZK_OT_sketch_demo,ZK_OT_sketch_close)
