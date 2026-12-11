"""Isolated silhouette image -> editable outline -> existing sewing panel."""
import bpy, json, math
from bpy_extras.io_utils import ImportHelper
from bpy.props import StringProperty
from .image_trace import mask_rgba,trace,to_pattern
from .sketch import validate,mesh
from .photo_mask import separate
from .photo_adaptive import separate_adaptive

class ZK_OT_trace_image(bpy.types.Operator,ImportHelper):
    bl_idname='zk.trace_image';bl_label='Imagen de silueta → curva';bl_options={'REGISTER','UNDO'}
    filename_ext='.png'
    filter_glob: StringProperty(default='*.png;*.jpg;*.jpeg;*.webp;*.bmp',options={'HIDDEN'})
    def execute(self,c):
        image=None;curve=None;obj=None;preview=None
        try:
            if c.mode!='OBJECT':raise ValueError('Usa Object Mode.')
            s=c.scene.zk_fashion;image=bpy.data.images.load(self.filepath,check_existing=False)
            w,h=image.size[:]
            if not w or not h or w*h>16000000:raise ValueError('Imagen vacía o mayor de 16 megapíxeles.')
            # Blender pixels use bottom-up rows and scene-linear values. Copy once.
            if len(image.pixels)!=w*h*4:raise ValueError('Se requiere imagen RGBA estándar.')
            from array import array
            data=array('f',[0])*len(image.pixels);image.pixels.foreach_get(data)
            scale=min(1,512/max(w,h));ww=max(1,round(w*scale));hh=max(1,round(h*scale));small=[]
            for y in range(hh):
                sy=min(h-1,int((y+.5)*h/hh))
                for x in range(ww):
                    sx=min(w-1,int((x+.5)*w/ww));i=4*(sy*w+sx);small.extend(data[i:i+4])
            segment=None
            if s.trace_mode=='BACKGROUND':mask,segment=separate(ww,hh,small,s.trace_bg_tolerance)
            elif s.trace_mode=='ADAPTIVE':mask,segment=separate_adaptive(ww,hh,small,s.trace_bg_tolerance)
            else:mask=mask_rgba(ww,hh,small,s.trace_mode,s.trace_threshold)
            poly,report=trace(ww,hh,mask,s.trace_points,s.trace_tolerance,s.trace_largest)
            if segment:report['segmentation']=segment
            pts=to_pattern(poly,s.trace_width);mesh(pts,s.sketch_density,s.budget)
            curve=bpy.data.curves.new('ZK Silueta editable','CURVE');curve.dimensions='3D';sp=curve.splines.new('POLY');sp.points.add(len(pts)-1);sp.use_cyclic_u=True
            for p,(x,z) in zip(sp.points,pts):p.co=(x,0,z,1)
            obj=bpy.data.objects.new('ZK Silueta imagen',curve);c.collection.objects.link(obj);obj.location=c.scene.cursor.location
            obj['zk_trace_report']=json.dumps(report);obj['zk_trace_source']=bpy.path.basename(self.filepath)
            if segment and s.trace_mask_preview:
                preview=bpy.data.images.new('ZK Mask · '+bpy.path.basename(self.filepath),width=ww,height=hh,alpha=True)
                pix=array('f',(v for m in mask for v in (float(m),float(m),float(m),1.0)))
                preview.pixels.foreach_set(pix);preview.update();preview.pack();preview.use_fake_user=True;obj['zk_trace_mask']=preview.name
            from . import choose
            choose(c,obj);s.trace_report=f"{report['points']} puntos · IoU {report['iou']:.1%} · {report['discarded_pixels']} px descartados";self.report({'INFO'},s.trace_report);return {'FINISHED'}
        except Exception as e:
            if preview is not None:bpy.data.images.remove(preview)
            if obj is not None:bpy.data.objects.remove(obj,do_unlink=True)
            if curve is not None and curve.users==0:bpy.data.curves.remove(curve)
            self.report({'ERROR'},str(e));return {'CANCELLED'}
        finally:
            if image is not None and image.users==0:bpy.data.images.remove(image)

class ZK_OT_trace_panel(bpy.types.Operator):
    bl_idname='zk.trace_panel';bl_label='Silueta editada → panel';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):return c.object and c.object.type=='CURVE' and c.mode=='OBJECT' and 'zk_trace_report' in c.object
    def execute(self,c):
        try:
            source=c.object
            if len(source.data.splines)!=1:raise ValueError('Usa una sola curva cerrada.')
            sp=source.data.splines[0]
            if sp.type!='POLY' or not sp.use_cyclic_u:raise ValueError('Se requiere una curva POLY cerrada.')
            coords=[source.matrix_world@p.co.to_3d() for p in sp.points];plane=coords[0].y
            if any(abs(p.y-plane)>1e-5 for p in coords):raise ValueError('Mantén el patrón en el plano XZ.')
            pts=[(p.x,p.z) for p in coords];validate(pts)
            from .draw_ui import make
            make(c,pts,set(),False,plane);c.object['zk_trace_source']=source.name;c.object['zk_trace_report']=source['zk_trace_report'];self.report({'INFO'},'Panel generado. Original editable conservado; marca aberturas en reeditar dibujo.');return {'FINISHED'}
        except Exception as e:self.report({'ERROR'},str(e));return {'CANCELLED'}
CLASSES=(ZK_OT_trace_image,ZK_OT_trace_panel)
