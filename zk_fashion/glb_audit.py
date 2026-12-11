"""Preflight local GLB para los exportadores de ZK. No sustituye Studio."""
import argparse, collections, json, math, pathlib, struct, csv

def auditar(path):
    d=path.read_bytes(); magic,version,total=struct.unpack_from('<4sII',d); assert (magic,version,total)==(b'glTF',2,len(d)), 'Cabecera GLB inválida'
    n,kind=struct.unpack_from('<II',d,12); assert kind==0x4e4f534a
    j=json.loads(d[20:20+n]); size,kind=struct.unpack_from('<II',d,20+n); assert kind==0x004e4942; b=d[28+n:28+n+size]
    def acc(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]; assert v.get('buffer',0)==0 and not a.get('sparse'), 'Accessor no soportado'
        code={5126:'f',5125:'I',5123:'H',5121:'B'}[a['componentType']]; count={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]; fmt='<'+code*count; sz=struct.calcsize(fmt); stride=v.get('byteStride',sz); off=v.get('byteOffset',0)+a.get('byteOffset',0)
        assert stride>=sz and off>=0 and off+max(0,a['count']-1)*stride+sz<=len(b)
        return [struct.unpack_from(fmt,b,off+k*stride) for k in range(a['count'])]
    assert len(j['meshes'])==1 and len(j['meshes'][0]['primitives'])==1,'Se requiere un único mesh/primitiva para esta auditoría'
    p=j['meshes'][0]['primitives'][0]; assert p.get('mode',4)==4; attr=p['attributes']; pos=acc(attr['POSITION']); uv=acc(attr['TEXCOORD_0']); inds=[x[0] for x in acc(p['indices'])];assert len(inds)%3==0 and len(uv)==len(pos) and all(0<=i<len(pos) for i in inds)
    assert all(math.isfinite(x) for q in pos+uv for x in q),'Datos no finitos'; ids={}; welded=[]
    for q in pos:
        k=tuple(round(x*1e6) for x in q);welded.append(ids.setdefault(k,len(ids)))
    edges=collections.Counter(); directed=collections.Counter(); deg=uvdeg=0
    for k in range(0,len(inds),3):
        a,c,e=inds[k:k+3]; x,y,z=[pos[i] for i in (a,c,e)]; u=[y[i]-x[i] for i in range(3)];v=[z[i]-x[i] for i in range(3)]; cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]);deg+=math.hypot(*cross)<1e-10
        s,t,r=[uv[i] for i in (a,c,e)];uvdeg+=abs((t[0]-s[0])*(r[1]-s[1])-(t[1]-s[1])*(r[0]-s[0]))<1e-10
        tri=[welded[i] for i in (a,c,e)]
        for i in range(3):
            q=(tri[i],tri[(i+1)%3]);edges[tuple(sorted(q))]+=1;directed[q]+=1
    dims=[]
    for im in j.get('images',[]):
        if 'bufferView' not in im: dims.append(None);continue
        w=j['bufferViews'][im['bufferView']]; data=b[w.get('byteOffset',0):w.get('byteOffset',0)+w['byteLength']];dims.append(list(struct.unpack_from('>II',data,16)) if data.startswith(b'\x89PNG\r\n\x1a\n') else None)
    skin=bool(j.get('skins'));badweights=None
    if skin and 'WEIGHTS_0' in attr:
        w=acc(attr['WEIGHTS_0']);badweights=sum(any(not math.isfinite(x) or x<0 for x in q) or abs(sum(q)-1)>1e-4 for q in w)
    boundary=sum(v==1 for v in edges.values()); nonmanifold=sum(v>2 for v in edges.values()); orient=sum(v==2 and directed[k]!=1 for k,v in edges.items());tris=len(inds)//3; outside=sum(any(x< -1e-6 or x>1+1e-6 for x in q) for q in uv)
    names=[x.get('name','') for x in j.get('nodes',[])];cages=[x for x in names if x.endswith(('_InnerCage','_OuterCage'))]
    return {'archivo':path.name,'triangulos':tris,'limite_4000':tris<=4000,'vertices_exportados':len(pos),'vertices_unidos_aprox':len(ids),'bordes_abiertos':boundary,'aristas_no_manifold':nonmanifold,'aristas_orientacion_inconsistente':orient,'triangulos_degenerados':deg,'uv_degeneradas':uvdeg,'uv_fuera_0_1':outside,'hermeticidad_local':boundary==nonmanifold==orient==deg==0,'rig_presente':skin,'pesos_invalidos_float':badweights,'nombres_jaula_detectados':cages,'texturas_png_dimensiones':dims,'validacion_oficial':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('files',nargs='+',type=pathlib.Path);parser.add_argument('--out',default='Auditoria_UGC.json');a=parser.parse_args();rows=[]
    for p in a.files:
        try:rows.append(auditar(p))
        except Exception as e:rows.append({'archivo':p.name,'error':str(e) or type(e).__name__})
    result={'metodo':'GLB 2.0, una malla y primitiva triangulada; unión aproximada de posiciones a 1e-6 unidades para ignorar duplicados de UV. No comprueba autointersección, jaulas, escala, jerarquía Studio, moderación o calidad artística. Pesos: float de exportadores ZK.','resultados':rows}
    out=pathlib.Path(a.out);out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');keys=list(dict.fromkeys(k for r in rows for k in r))
    with out.with_suffix('.csv').open('w',newline='',encoding='utf-8-sig') as f:
        wr=csv.DictWriter(f,fieldnames=keys,delimiter=';');wr.writeheader();wr.writerows(rows)
    print(f'{len(rows)} modelos; {sum(r.get("hermeticidad_local",False) for r in rows)} herméticos según control local; {sum("error" in r for r in rows)} errores de lectura')
if __name__=='__main__':main()
