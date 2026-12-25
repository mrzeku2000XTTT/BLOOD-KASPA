"""Independent actual original public-header archive proof-candidate wire.

This is NOT a captured peer proof or exact Rust minimal/pruned DB builder.
Complete genesis-rooted level ancestry for the real point602 of original
Custom450 max_block_level254/M16, then independent pinned-schema protoc.
"""
from pathlib import Path
import runpy,subprocess,sys,hashlib,json
H=Path(__file__).resolve().parent;P=H.parent;ROOT=P.parent
p=P/'archive-pruning-finality-authority/generate.py'
s=p.read_text().split('past=[];future=')[0];g={'__file__':str(p)};exec(compile(s,str(p),'exec'),g)
rows,raw,ids,index=(g[k]for k in ('rows','raw','ids','index'))
assert len(rows)==1200 and g['source_pin'](1200).hex()=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
p=P/'genesis-prefix-seq-replay/generate.py';s=p.read_text().split('parts=["// Independent')[0];q={'__file__':str(p)};exec(compile(s,str(p),'exec'),q)
proof=q['proof'];levels=[254]
for h in rows[1:603]:
 v,passed,lvl=proof(h);assert not passed;levels.append(lvl)
assert rows[1052]['pruningPoint']==ids[602].hex()
def parents(row,lev):
 if row==0:return []
 h=rows[row];return [index[bytes.fromhex(x)] for x in h['parentsByLevel'][lev]] if lev<len(h['parentsByLevel'])else[0]
def key(j):return int(rows[j]['blueWork'],16),ids[j]
PPOINT=602;ROUTE=87;LEVELS=255
expected=[]
for lev in range(LEVELS):
 tip=PPOINT if levels[PPOINT]>=lev else max(parents(PPOINT,lev),key=key)
 seen=set();todo=[tip]
 while todo:
  row=todo.pop()
  if row in seen:continue
  seen.add(row);assert levels[row]>=lev
  todo.extend(parents(row,lev))
 ordered=sorted(seen,key=key);assert ordered[0]==0 and ordered[-1]==tip
 assert all(p in seen for x in ordered for p in parents(x,lev))
 expected.append(ordered)
assert expected[0][-1]==PPOINT
# Exact canonical original header bytes -> independent protobuf compression
# using prior official schema parser and original protoc binary.
p=P/'peer-header-transport/verify_headers.py';hp=runpy.run_path(str(p),run_name='archive_header_wire')
hdr=lambda row:hp['header_text'](hp['parse_preimage'](raw[row]))
proto=sys.argv[sys.argv.index('--protoc')+1] if '--protoc' in sys.argv else '/usr/bin/vtkprotoc-pv5.13'
schema=ROOT/'protocol/p2p/proto'
def pack(text):return subprocess.check_output([proto,f'-I{schema}','--encode=protowire.KaspadMessage','messages.proto'],input=text.encode('ascii'))
def fields(buf):
 pos=0;out=[]
 def var():
  nonlocal pos
  n=0
  for j in range(0,70,7):
   assert pos<len(buf);x=buf[pos];pos+=1;n|=(x&127)<<j
   if x<128:return n
  raise ValueError('varint')
 while pos<len(buf):
  k=var();v=var();typ=k&7
  if typ==2:assert pos+v<=len(buf);v=buf[pos:pos+v];pos+=len(v)
  else:assert typ==0
  out.append((k>>3,v))
 return out
frames=[]
for lev in range(254,-1,-1):
 for offset in range(0,len(expected[lev]),64):
  rr=expected[lev][offset:offset+64]
  text='response_id: %d pruningPointProofChunk { level: %d '%(ROUTE,lev)+' '.join('chunk { '+hdr(j)+' }'for j in rr)+' }'
  frame=pack(text);outer=dict(fields(frame));assert outer[101]==ROUTE and len(outer)==2
  inner=fields(outer[64]);assert [v for k,v in inner if k==2]==([lev]if lev else[])
  assert len([v for k,v in inner if k==1])==len(rr)
  frames.append(frame)
frames.append(pack('response_id: %d pruningPointProofChunksEnd {}'%ROUTE));assert dict(fields(frames[-1]))=={101:ROUTE,65:b''}
sha=lambda x:hashlib.sha256(x).digest();le=lambda n:n.to_bytes(8,'little')
pin=sha(b'KBAPW001'+le(LEVELS)+le(ROUTE)+ids[PPOINT]+le(len(frames))+b''.join(le(len(x))+x for x in frames))
expected_rows=sha(b''.join(le(len(l))+b''.join(le(i)for i in l)for l in expected))
unique=sorted({x for l in expected for x in l})
receipt=dict(scope='Reconstructed genesis-rooted archival proof candidate wire; not captured historical peer, minimal proof builder or live proof',point=PPOINT,point_id=ids[PPOINT].hex(),source_header_pin=g['source_pin'](1200).hex(),source_advance=1052,profile={'max_block_level':254,'m':16,'k':20,'skip_pow':True},levels=255,route=ROUTE,frames=len(frames),wire_bytes=sum(map(len,frames)),wire_pin=pin.hex(),ordered_row_digest=expected_rows.hex(),unique=len(unique),refs=sum(map(len,expected)),counts=list(map(len,expected)),protoc=subprocess.check_output([proto,'--version'],text=True).strip(),actual_current_observer_expected_refusal='level254 outside fixed251 profile')
# Exact independently encoded wire frames, grouped to bound compilation.
parts=['namespace kaspa.archive_pruning_wire_history']
for j,f in enumerate(frames):parts.append(f'fn wire{j}()->Vec<u8>{{unhex(b"{f.hex()}")}}')
for start in range(0,len(frames),32):parts.append(f'fn chunk{start//32}()->Vec<Vec<u8>>{{['+','.join(f'wire{i}()'for i in range(start,min(start+32,len(frames))))+']}')
parts.append('fn fixture()->Vec<Vec<u8>>{let out:Vec<Vec<u8>>=[];'+''.join(f'for v in chunk{i}(){{out.push(v.clone())}};'for i in range((len(frames)+31)//32))+'out}')
source='\n'.join(parts)+'\n'
literal=lambda x:'['+','.join(map(str,x))+']'
e='namespace kaspa.archive_pruning_wire_history\n'
for key,x in [('expected_pin',pin),('expected_rows',expected_rows),('expected_point',ids[PPOINT]),('expected_source',g['source_pin'](1200))]:e+=f'priv fn {key}()->Vec<u8>{{{literal(x)}}}\n'
for k,x in [('frame_count',len(frames)),('references',receipt['refs']),('unique_count',len(unique))]:e+=f'priv fn {k}()->u64{{{x}}}\n'
for f,d in [('native-fixture.blood.source',source),('expected.blood',e),('source-receipt.json',json.dumps(receipt,indent=2)+'\n')]:
 dest=H/f
 if '--check'in sys.argv:assert dest.read_text()==d,f
 else:dest.write_text(d)
print(receipt)
