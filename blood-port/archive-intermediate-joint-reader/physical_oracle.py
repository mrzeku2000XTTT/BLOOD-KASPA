#!/usr/bin/env python3
"""Read independent actual KBBREDO1 physical rows and recompute root/maps.
No Blood output used as expected source. Native reader separately validates
same proof-bound original state; Python only comparison/oracle.
"""
from pathlib import Path
import hashlib,json,runpy,struct,zlib,gzip
H=Path(__file__).resolve().parent;P=H.parent;J=P/'archive-live-intermediate-joint-reorg'
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,s=8:n.to_bytes(s,'little');hx=bytes.fromhex
crc=lambda b:le(zlib.crc32(b)&0xffffffff,4)
def tree(prefix):
 out={}
 for f in prefix.parent.glob(prefix.name+'-*'):
  assert f.is_file() and not f.is_symlink();out[f.name[len(prefix.name)+1:]]=f.read_bytes()
 return out
def rows(image):
 assert image[:9]==b'KBP10DB!\1'and image[-4:]==crc(image[:-4]);rev=int.from_bytes(image[9:17],'little');n=int.from_bytes(image[17:21],'little');at=21;out={}
 for i in range(n):
  k,v=struct.unpack_from('<HI',image,at);at+=6;key=image[at:at+k];at+=k;data=image[at:at+v];at+=v
  assert key not in out;out[key]=data
 assert at==len(image)-4 and list(out)==sorted(out);return rev,out
def unpack_redo(raw,rev):
 assert raw[:8]==b'KBBREDO1';n,w=struct.unpack_from('<II',raw,8);assert 16+n+w==len(raw)
 old=raw[16:16+n];wal=raw[16+n:];old_rev,base=rows(old)
 assert wal[:8]==b'KBPWAL01'and int.from_bytes(wal[8:16],'little')==old_rev and wal[16:20]==crc(old[:-4]) and wal[20:24]==crc(wal[:20])
 if rev==0:assert old_rev==0 and len(wal)==24;return old,base
 assert old_rev+1==rev and len(wal)>24 and (len(wal)-24)%2==0 and all(0xa0<=x<=0xaf for x in wal[24:])
 frame=bytes(((wal[i]&15)<<4)|(wal[i+1]&15)for i in range(24,len(wal),2))
 assert frame[:4]==b'FRM1'and frame[8:12]==crc(frame[:8])and frame[-4:]==crc(frame[:-4])
 assert int.from_bytes(frame[4:8],'little')==len(frame)-16
 p=frame[12:-4];a,b=struct.unpack_from('<QQ',p,0);assert a==old_rev and b==rev and p[16:20]==crc(old[:-4]);rem,add,size=struct.unpack_from('<HHI',p,24);offset=32;prior=dict(base)
 def rec():
  nonlocal offset
  k,v=struct.unpack_from('<HI',p,offset);offset+=6;key=p[offset:offset+k];offset+=k;value=p[offset:offset+v];offset+=v;return key,value
 for _ in range(rem):
  k,v=rec();assert prior.pop(k)==v
 for _ in range(add):
  k,v=rec();assert k not in prior;prior[k]=v
 image=p[offset:];assert len(image)==size and p[20:24]==crc(image[:-4]);new_rev,result=rows(image);assert new_rev==rev and result==prior
 return image,result
def source_headers():
 s=json.loads((P/'archive-context-windows/source-receipt.json').read_text());a=P.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 with gzip.open(a,'rt')as f:config=json.loads(next(f));gen=json.loads(next(f))['header']['hash']
 assert config['skip_proof_of_work'];return [gen]+[x['id']for x in s['source_rows']]
def physical_decode(actual,doc):
 prior=runpy.run_path(str(P/'archive-ibd-durable-state/oracle.py'),run_name='independent_mu_oracle');ids=source_headers();proof=[]
 for g in doc['generations']:
  rev=g['revision'];ut=[];fm={};rm={};highest=None
  m=actual['manifest-'+g['digest']];assert sha(m)==g['stateGeneration'] and len(m)==801 and m[:8]==b'KBBSH001' and m[16]==4
  for i,name in enumerate(g['objects']):
   b,rs=unpack_redo(actual[name],rev);assert sha(b)==g['imageDigests'][i] and len(rs)==g['shardCounts'][i]
   for k,v in rs.items():
    assert k[0]==27 and 34<=len(k)<=37 and (k[1]>>4)==i and (len(k)==34 or k[-1]!=0)
    tx=k[1:33];ix=int.from_bytes(k[33:],'little');amt,sv,ln=struct.unpack_from('<QHQ',v,0);script=v[18:18+ln];daa,coin=struct.unpack_from('<QB',v,18+ln);assert len(v)==28+ln and v[-1]==0 and coin in (0,1)
    ut.append(tx+struct.pack('<IQQBHQ',ix,daa,amt,coin,sv,len(script))+script)
  assert len(ut)==g['count']and len(set(ut))==len(ut)and prior['muhash'](ut)==g['root']
  assert sha(b''.join(le(len(x))+x for x in sorted(ut)))==g['canonicalSortedDigest']
  j=actual['joint-manifest-'+g['jointGeneration']];assert sha(j)==g['jointGeneration'] and j[:8]==b'KBVJMAP1' and j[88:120]==hx(g['stateGeneration'])and j[152:184]==hx(g['pathPin'])and j[-32:]==hashlib.sha256(j[:-32]).digest()
  for slot,e in enumerate(g['mapPages']):
   b,rs=unpack_redo(actual['chain-page-'+e['digest']],e['revision']);assert sha(b)==e['image']==g['mapImageDigests'][slot] and len(rs)==e['count']
   for k,v in rs.items():
    if k[0]==20:
     n=int.from_bytes(k[1:],'little');assert len(k)==9 and len(v)==32 and n//128==slot and n not in fm;fm[n]=v.hex()
    elif k[0]==21:
     z=k[1:].hex();n=int.from_bytes(v,'little');assert slot==40+(k[1]>>2) and len(k)==33 and len(v)==8 and z not in rm;rm[z]=n
    else:assert k==b'\x16'and slot==0 and highest is None and len(v)==8;highest=int.from_bytes(v,'little')
  path=[ids[i]for i in g['selectedPath']];assert highest==len(path)-1==g['highest'] and fm==dict(enumerate(path))and rm=={i:n for n,i in enumerate(path)}
  pin=sha(b'KBVMAP01'+le(len(path))+b''.join(le(row)+hx(i)for row,i in zip(g['selectedPath'],path)));assert pin==g['pathPin']
  proof.append(dict(revision=rev,row=g['row'],root=g['root'],utxo_count=len(ut),ordered_row_digest=g['canonicalSortedDigest'],selected_count=len(path),path_pin=pin,selected_ids=path,state_generation=g['stateGeneration'],joint_generation=g['jointGeneration']))
 return proof
