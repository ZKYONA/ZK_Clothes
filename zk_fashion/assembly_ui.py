"""Interactive sewing of independently drawn planar panels in Blender."""
import bpy, json, math
from mathutils import Vector, Matrix
from bpy_extras import view3d_utils as vu
from .assembly import assemble, demo_tee
from .sketch import mesh


def get_panel(o):
    if o.type!='MESH' or o.get('zk_pattern')!='sketch_panel' or o.modifiers:raise ValueError('Selecciona solo paneles individuales dibujados en ZK, sin modificadores.')
    d=json.loads(o['zk_sketch']);pts=d['points'];density=int(d['report']['actual_density']);p,f,u,ch,r=mesh(pts,density,200000)
    if len(p)!=len(o.data.vertices) or f!=[tuple(q.vertices) for q in o.data.polygons]:raise ValueError('Topología modificada: redibuja el panel.')
    # Positions can be transformed or edited without changing topology. UV repacked on assembly.
    v=[tuple(o.matrix_world@a.co) for a in o.data.vertices]
    if bool(o.get('zk_flip',False)) != (o.matrix_world.to_3x3().determinant()<0):f=[q[::-1] for q in f]
    return {'name':o.name,'v':v,'f':f,'u':u,'chains':ch,'density':density,'points':pts}

class ZK_OT_panel_flip(bpy.types.Operator):
    bl_idname='zk.panel_flip';bl_label='Invertir cara de panel (frente / espalda)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            o=c.object;get_panel(o);o['zk_flip']=not bool(o.get('zk_flip',False));self.report({'INFO'},'Orientación para costura: '+('invertida' if o['zk_flip'] else 'original'))
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        return {'FINISHED'}

class ZK_OT_panel_mirror(bpy.types.Operator):
    bl_idname='zk.panel_mirror';bl_label='Duplicar simétrico en X del cursor';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        try:
            o=c.object;get_panel(o);x=c.scene.cursor.location.x;M=Matrix.Translation((2*x,0,0))@Matrix.Diagonal((-1,1,1,1));n=o.copy();n.data=o.data.copy();n.name=o.name+'_Espejo';c.collection.objects.link(n);n.matrix_world=M@o.matrix_world
            from . import choose
            choose(c,n);self.report({'INFO'},'Panel simétrico independiente; original intacto.')
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        return {'FINISHED'}

class ZK_OT_sew_drawn(bpy.types.Operator):
    bl_idname='zk.sew_drawn';bl_label='Coser paneles por bordes';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):return c.area and c.area.type=='VIEW_3D' and c.mode=='OBJECT' and 2<=len(c.selected_objects)<=12
    def invoke(self,c,event):
        self.area=c.area;self.region=next((r for r in c.area.regions if r.type=='WINDOW'),None);self.rv=c.space_data.region_3d
        if self.region is None or self.rv is None:return {'CANCELLED'}
        try:
            self.objects=sorted(c.selected_objects,key=lambda o:o.name);self.panels=[get_panel(o) for o in self.objects]
            if len(set(p['density'] for p in self.panels))!=1:raise ValueError('Todos los paneles deben tener la misma densidad efectiva.')
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
        self.view=self.rv.view_matrix.copy();self.proj=self.rv.perspective_matrix.copy();self.size=(self.region.width,self.region.height);self.pairs=[];self.first=None;self.hover=None
        self.handle=bpy.types.SpaceView3D.draw_handler_add(self.preview,(),'WINDOW','POST_PIXEL');c.window_manager.modal_handler_add(self);self.status();return {'RUNNING_MODAL'}
    def status(self):
        self.area.header_text_set(f'ZK Costuras · {len(self.pairs)} pares · Clic en dos bordes · Backspace: deshacer · Enter: coser · Esc: cancelar');self.area.tag_redraw()
    def finish(self):
        if getattr(self,'handle',None):bpy.types.SpaceView3D.draw_handler_remove(self.handle,'WINDOW');self.handle=None
        self.area.header_text_set(None);self.area.tag_redraw()
    def cancel(self,c):self.finish()
    def points(self,key):
        j,k=key;p=self.panels[j];return [vu.location_3d_to_region_2d(self.region,self.rv,Vector(p['v'][i])) for i in p['chains'][k]]
    def keys(self):return [(j,k) for j,p in enumerate(self.panels) for k in range(len(p['chains']))]
    def pick(self,m):
        def distance(a,b):
            dx,dy=b[0]-a[0],b[1]-a[1];den=dx*dx+dy*dy
            t=min(1,max(0,((m[0]-a[0])*dx+(m[1]-a[1])*dy)/den)) if den>1e-9 else 0
            return math.dist(m,(a[0]+t*dx,a[1]+t*dy))
        used={k for pair in self.pairs for k in pair};candidates=[]
        for k in self.keys():
            if k in used:continue
            ps=self.points(k);ds=[distance(a,b) for a,b in zip(ps,ps[1:]) if a is not None and b is not None]
            if ds:candidates.append((min(ds),k))
        if not candidates:return None
        d,k=min(candidates);return k if d<18 else None
    def preview(self):
        if bpy.context.area!=self.area or bpy.context.region!=self.region:return
        import gpu,blf
        from gpu_extras.batch import batch_for_shader
        shader=gpu.shader.from_builtin('UNIFORM_COLOR');used={k for pair in self.pairs for k in pair}
        def lines(ps,col):
            data=[tuple(x) for a,b in zip(ps,ps[1:]) if a is not None and b is not None for x in (a,b)]
            if data:shader.bind();shader.uniform_float('color',col);batch_for_shader(shader,'LINES',{'pos':data}).draw(shader)
        def center(k):
            p=self.points(k);p=[q for q in p if q is not None];return sum(p[1:],p[0].copy())/len(p) if p else None
        for k in self.keys():
            col=(.38,.85,.62,1) if k in used else (1,.65,.2,1) if k==self.first or k==self.hover else (.7,.75,.8,1);lines(self.points(k),col)
            pos=center(k)
            if pos is not None:blf.position(0,pos.x+4,pos.y+4,0);blf.size(0,11);blf.draw(0,f'{k[0]+1}:{k[1]+1}')
        for a,b in self.pairs:lines([center(a),center(b)],(.38,.85,.62,1))
    def modal(self,c,event):
        if c.area!=self.area or c.mode!='OBJECT' or set(c.selected_objects)!=set(self.objects) or self.rv.view_matrix!=self.view or self.rv.perspective_matrix!=self.proj or (self.region.width,self.region.height)!=self.size:
            self.finish();self.report({'WARNING'},'Vista o selección cambió. Reinicia la herramienta.');return {'CANCELLED'}
        if event.type in {'ESC','RIGHTMOUSE'} and event.value=='PRESS':self.finish();return {'CANCELLED'}
        if event.type=='BACK_SPACE' and event.value=='PRESS':
            if self.first is not None:self.first=None
            elif self.pairs:self.pairs.pop()
        if event.type in {'MOUSEMOVE','LEFTMOUSE'}:
            m=(event.mouse_x-self.region.x,event.mouse_y-self.region.y);self.hover=self.pick(m) if 0<=m[0]<self.region.width and 0<=m[1]<self.region.height else None
            if event.type=='LEFTMOUSE' and event.value=='PRESS' and self.hover is not None:
                if self.first==self.hover:self.first=None
                elif self.first is None:self.first=self.hover
                elif self.first[0]==self.hover[0]:self.report({'WARNING'},'Selecciona borde de otro panel.')
                else:self.pairs.append((self.first,self.hover));self.first=None
        if event.type in {'RET','NUMPAD_ENTER'} and event.value=='PRESS':
            try:
                if self.first is not None:raise ValueError('Completa o cancela el borde pendiente.')
                # Re-read actual objects to avoid stale vertices; interaction is modal.
                panels=[get_panel(o) for o in self.objects];s=c.scene.zk_fashion;v,e,f,p,u,r,_=assemble(panels,self.pairs,s.budget)
                from . import make_pattern
                o=make_pattern(c,'ZK_Prenda_MultiPanel',v,e,f,p,u);o['zk_pattern']='sketch_assembly';o['zk_seams']=json.dumps(e);o['zk_original_faces']=json.dumps(f);o['zk_assembly']=json.dumps({'sources':[x.name for x in self.objects],'pairs':self.pairs,'report':r});
            except Exception as e:self.report({'ERROR'},str(e));return {'RUNNING_MODAL'}
            self.finish();self.report({'INFO'},f"{r['panels']} paneles · {r['expected_openings']} aberturas · {r['predicted_closed_triangles']} tris previstos. Simula con originales fuera de colisión.");return {'FINISHED'}
        self.status();return {'RUNNING_MODAL'}

class ZK_OT_assembly_demo(bpy.types.Operator):
    bl_idname='zk.assembly_demo';bl_label='Ejemplo camiseta de 4 paneles';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        if c.mode!='OBJECT':return {'CANCELLED'}
        try:
            s=c.scene.zk_fashion;panels,pairs=demo_tee(min(s.sketch_density,1));v,e,f,p,u,r,_=assemble(panels,pairs,s.budget)
            from . import make_pattern
            pos=c.scene.cursor.location;v=[tuple(Vector(x)+pos) for x in v];o=make_pattern(c,'ZK_Demo_4Paneles',v,e,f,p,u);o['zk_pattern']='sketch_assembly';o['zk_seams']=json.dumps(e);o['zk_original_faces']=json.dumps(f);o['zk_assembly']=json.dumps({'sources':[],'pairs':pairs,'report':r})
        except Exception as ex:self.report({'ERROR'},str(ex));return {'CANCELLED'}
        self.report({'INFO'},'Ejemplo sin simular. Coloca cuerpo con colisión y reproduce la timeline.');return {'FINISHED'}

CLASSES=(ZK_OT_panel_flip,ZK_OT_panel_mirror,ZK_OT_sew_drawn,ZK_OT_assembly_demo)
