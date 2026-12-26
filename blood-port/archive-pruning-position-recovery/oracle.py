#!/usr/bin/env python3
"""Independent canonical marker/source/image oracle from pinned actual prior typed corpus."""
from pathlib import Path
import argparse,hashlib,json,struct
H=Path(__file__).resolve().parent;P=H.parent
Q=P/'pruning-utxo-position-advance-differential';F=json.loads((Q/'FIXTURES.json').read_text())
sha=lambda b:hashlib.sha256(b).digest();hx=bytes.fromhex;le=lambda n:struct.pack('<Q',n)
def vec(v):return le(len(v))+b''.join(le(len(x))+x for x in v)
def nums(r):return le(len(r))+b''.join(le(x)for x in r)
def decode(f):
 raw=(f/'advance.bin').read_bytes();assert sha(raw).hex()==F['wire_sha256'];assert raw[:8]==b'KBPPUT01'
 pos=40
 def u():
  nonlocal pos
  x=struct.unpack_from('<Q',raw,pos)[0];pos+=8;return x
 def vr():
  nonlocal pos
  v=[]
  for _ in range(u()):
   n=u();v.append(raw[pos:pos+n]);pos+=n
  return v
 assert u()==206;rows={x[:36]:x for x in vr()};images={}
 rec={r['row']:r for r in F['roots']}
 def image(n):
  r=rec[n];b=vec([rows[k]for k in sorted(rows)]);assert sha(b).hex()==r['state'];assert len(rows)==r['count']
  return b'KBPPRST1'+hx(F['header_sha256'])+hx(F['wire_sha256'])+le(n)+hx(r['id'])+hx(r['root'])+b
 images[206]=image(206)
 assert u()==135
 for e in F['edges']:
  a,b=u(),u();assert (a,b)==(e['parent'],e['child']);add,rem=vr(),vr();assert sha(vec(add)+vec(rem)).hex()==e['delta']
  for x in rem:assert rows.pop(x[:36])==x
  for x in add:assert x[:36]not in rows;rows[x[:36]]=x
  assert raw[pos:pos+64]==hx(e['state']+e['physical']);pos+=64;images[b]=image(b)
 assert pos==len(raw)
 head=(f/'headers.bin').read_bytes();assert sha(head).hex()==F['header_sha256'];assert head[:8]==b'KBPFAU01';p=16;ids={}
 for i in range(1200):
  ids[i]=head[p:p+32];n=struct.unpack_from('<Q',head,p+32)[0];p+=40+n
 assert p==len(head)
 return rec,images,ids
def build(inp,mode):
 rec,images,ids=inp;old=rec[206];path=F['route'];cut=F['cuts'][0];a=path[1:cut+1];b=path[cut+1:];rt=0 if mode==0 else 206;root=rt if mode==0 else 402
 roads=[(206,402,855,[402],a)]+([(402,602,1052,[602],b)]if mode==0 else [])
 source=b'KBPRSRC1'+hx('27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2')+hx(F['header_sha256'])+hx(F['wire_sha256'])+le(mode)+hx(old['id']+old['root']+old['state']+old['physical'])+le(old['count'])+le(len(roads))
 for start,end,sink,points,route in roads:source+=le(start)+le(end)+le(sink)+ids[sink]+nums(points)+nums(route)
 binding=sha(source);specs=[(0,206,206,rt,rt,657,[0,206]),(1,402,206,root,rt,855,[0,206,402])]
 specs += [(2,402,r,root,rt,855,[0,206,402])for r in a]
 if mode==0:specs+=[(1,602,402,0,0,1052,[0,206,402,602])]+[(2,602,r,0,0,1052,[0,206,402,602])for r in b]
 prev=bytes(32);markers=[];uniq=set()
 for rev,(op,point,pos,ret,ck,sink,hist)in enumerate(specs):
  r=rec[pos];im=images[pos];ip=sha(im);uniq.add(ip)
  m=b'KBPPRM01'+binding+le(rev)+prev+b''.join(le(x)for x in [op,point,pos,ret,ck,sink])+ids[point]+hx(r['id']+r['root']+r['state']+r['physical'])+ip+le(r['count'])+le(len(im))+nums(hist);m+=sha(m);d=sha(m)
  markers.append(dict(revision=rev,point=point,position=pos,retention=ret,checkpoint=ck,phase=op,history=hist,marker=d.hex(),previous=prev.hex(),image=ip.hex(),image_bytes=len(im),marker_bytes=len(m)));prev=d
 return dict(mode=mode,binding=binding.hex(),manifest_bytes=len(source),markers=markers,unique_images=len(uniq),files=len(uniq)+len(markers)+2)
def generate(f,write):
 inp=decode(f);res=dict(scope='Actual original archived canonical selected state and metadata-only evidence recovery; no runtime/current authority or physical pruning',input=F['wire_sha256'],archive=build(inp,0),retention=build(inp,1))
 d=json.dumps(res,indent=2,sort_keys=True)+'\n'
 if write:(H/'ORACLE.json').write_text(d)
 else:assert d==(H/'ORACLE.json').read_text()
 b=['namespace kaspa.scalable_proof']
 for n in ['archive','retention']:
  x=res[n];b.append(f'priv fn recovery_{n}_binding()->Vec<u8>{{unhex(b"{x["binding"]}")}}')
  b.append(f'priv fn recovery_{n}_markers()->Vec<Vec<u8>>{{['+','.join(f'unhex(b"{m["marker"]}")'for m in x['markers'])+']}')
  b.append(f'priv fn recovery_{n}_images()->Vec<Vec<u8>>{{['+','.join(f'unhex(b"{m["image"]}")'for m in x['markers'])+']}')
 t='\n'.join(b)+'\n'
 if write:(H/'gold.blood').write_text(t)
 else:assert t==(H/'gold.blood').read_text()
 print('actual independent recovery manifests',res['archive']['binding'],res['archive']['markers'][-1]['marker'],res['archive']['files'],res['retention']['binding'],res['retention']['markers'][-1]['marker'],flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--fixture',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();generate(x.fixture,x.write)
