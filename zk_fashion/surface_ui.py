"""Draw directly on the evaluated surface of the selected mesh in Blender."""
import bpy, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras import view3d_utils as vu
from .surface import conform

class ZK_OT_surface_draw(bpy.types.Operator):
    bl_idname='zk.surface_draw';bl_label='Dibujar sobre avatar 3D';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):return c.area is not None and c.area.type=='VIEW_3D' and c.mode=='OBJECT' and c.object is not None and c.object.type=='MESH'
    def invoke(self,c,event):
        self.area=c.area;self.region=next((r for r in c.area.regions if r.type=='WINDOW'),None);self.rv=c.space_data.region_3d
        if self.region is None or self.rv is None:return {'CANCELLED'}
        self.target=c.object;self.size=(self.region.width,self.region.height);self.view=self.rv.view_matrix.copy();self.proj=self.rv.perspective_matrix.copy()
        ev=self.target.evaluated_get(c.evaluated_depsgraph_get());me=ev.to_mesh()
        try:
            verts=[ev.matrix_world@v.co for v in me.vertices];me.calc_loop_triangles();faces=[tuple(p.vertices) for p in me.loop_triangles]
            if not faces:raise ValueError('La malla no tiene caras.')
            # Preserve outward face normals for negatively scaled objects.
            if ev.matrix_world.to_3x3().determinant()<0:faces=[q[::-1] for q in faces]
            self.bvh=BVHTree.FromPolygons(verts,faces,all_triangles=True)
        except Exception as ex:self.report({'ERROR'},str(ex));return {'CANCELLED'}
        finally:ev.to_mesh_clear()
        self.points=[];self.drag=False;self.last=None;self.closed=False;self.move=None;self.cursor=None
        self.handle=bpy.types.SpaceView3D.draw_handler_add(self.preview,(), 'WINDOW','POST_PIXEL');c.window_manager.modal_handler_add(self);self.status();return {'RUNNING_MODAL'}
    def status(self):
        self.area.header_text_set('ZK · '+('Arrastra puntos · Enter: generar · Backspace: reabrir · Esc: cancelar' if self.closed else 'Clic/arrastra contorno sobre cuerpo · Enter: cerrar · Backspace: borrar · Esc: cancelar'))
        self.area.tag_redraw()
    def finish(self):
        if getattr(self,'handle',None):bpy.types.SpaceView3D.draw_handler_remove(self.handle,'WINDOW');self.handle=None
        self.area.header_text_set(None);self.area.tag_redraw()
    def cancel(self,c):self.finish()
    def hit(self,p):
        m=(p[0]*1000,p[1]*1000)
        a=vu.region_2d_to_origin_3d(self.region,self.rv,m,clamp=10000);d=vu.region_2d_to_vector_3d(self.region,self.rv,m)
        pos,n,idx,dist=self.bvh.ray_cast(a,d)
        if pos is None or n.dot(d)>-.12:return None
        return tuple(pos),tuple(n)
    def preview(self):
        if bpy.context.area!=self.area or bpy.context.region!=self.region:return
        import gpu,blf
        from gpu_extras.batch import batch_for_shader
        shader=gpu.shader.from_builtin('UNIFORM_COLOR');p=[(x*1000,y*1000) for x,y in self.points];lines=[]
        for i in range(len(p) if self.closed else max(0,len(p)-1)):lines.extend((p[i],p[(i+1)%len(p)]))
        if p and not self.closed and self.cursor:lines.extend((p[-1],self.cursor))
        for x,y in p:lines.extend(((x-4,y),(x+4,y),(x,y-4),(x,y+4)))
        if lines:
            shader.bind();shader.uniform_float('color',(.32,.95,.72,1));batch_for_shader(shader,'LINES',{'pos':lines}).draw(shader)
        blf.position(0,20,45,0);blf.size(0,15);blf.draw(0,f'ZK SURFACE · {len(p)} puntos · '+('Enter: generar' if self.closed else 'Enter: cerrar'))
    def modal(self,c,event):
        if c.area!=self.area or c.mode!='OBJECT' or c.object!=self.target or (self.region.width,self.region.height)!=self.size or self.rv.view_matrix!=self.view or self.rv.perspective_matrix!=self.proj:
            self.finish();self.report({'WARNING'},'Vista/objetivo cambió; vuelve a iniciar.');return {'CANCELLED'}
        m=(event.mouse_x-self.region.x,event.mouse_y-self.region.y);inside=0<=m[0]<self.region.width and 0<=m[1]<self.region.height;self.cursor=m if inside else None
        p=tuple(x/1000 for x in m)
        if event.type in {'ESC','RIGHTMOUSE'} and event.value=='PRESS':self.finish();return {'CANCELLED'}
        if event.type in {'RET','NUMPAD_ENTER'} and event.value=='PRESS':
            from .sketch import validate
            try:
                validate(self.points)
                if not self.closed:self.closed=True;self.drag=False;self.status();return {'RUNNING_MODAL'}
                s=c.scene.zk_fashion;v,f,u,sv,sf,su,r=conform(self.points,self.hit,s.sketch_density,s.budget,s.surface_clearance,s.thickness,s.surface_angle,s.surface_tolerance)
                from . import material,choose
                me=bpy.data.meshes.new('ZK Surface');me.from_pydata(sv,[],sf);me.update();uv=me.uv_layers.new(name='UVMap')
                for poly,coords in zip(me.polygons,su):
                    for li,coord in zip(poly.loop_indices,coords):uv.data[li].uv=coord
                me.materials.append(material(s.fabric));o=bpy.data.objects.new('ZK Surface Patch',me);c.collection.objects.link(o);o['zk_pattern']='surface_patch';o['zk_surface_report']=json.dumps(r);o['zk_surface_target']=self.target.name;o['zk_surface_outline']=json.dumps(self.points);choose(c,o)
            except Exception as ex:self.report({'WARNING'},str(ex));return {'RUNNING_MODAL'}
            self.finish();self.report({'INFO'},f"{r['triangles']} triángulos · parche cerrado; ajuste experimental");return {'FINISHED'}
        if event.type=='BACK_SPACE' and event.value=='PRESS':
            if self.closed:self.closed=False
            elif self.points:self.points.pop()
            self.status();return {'RUNNING_MODAL'}
        if event.type=='LEFTMOUSE':
            if event.value=='RELEASE':self.drag=False;self.move=None
            elif event.value=='PRESS' and inside:
                if self.closed:
                    ds=[math.dist(p,q) for q in self.points];i=min(range(len(ds)),key=ds.__getitem__);self.move=i if ds[i]<.018 else None
                else:self.drag=True;self.last=m;self.add(p)
        if event.type=='MOUSEMOVE' and inside:
            if self.move is not None and self.hit(p) is not None:self.points[self.move]=p
            elif self.drag and self.last and math.dist(m,self.last)>=18:self.last=m;self.add(p)
        self.area.tag_redraw();return {'RUNNING_MODAL'}
    def add(self,p):
        if len(self.points)<96 and (not self.points or math.dist(p,self.points[-1])>.002) and self.hit(p) is not None:self.points.append(p)
CLASSES=(ZK_OT_surface_draw,)
