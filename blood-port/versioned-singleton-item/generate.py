#!/usr/bin/env python3
"""Actual pinned Rust item methods with synthetic in-memory adapter, independent Python model."""
from pathlib import Path
import argparse,hashlib,json,subprocess,os
H=Path(__file__).resolve().parent;R=H.parent.parent
sha=lambda b:hashlib.sha256(b).hexdigest();hx=lambda b:b.hex()or '-'
PINS={'database/src/item.rs':'e3358d4afa0fd188582426d990cc758e0df5094fff0456b9b54c4dabe464ea68','database/src/key.rs':'7e2c01d136087b60a560bae742a8b90f147aabf605c9f3ddc9a1980363a956e2','database/src/registry.rs':'d5b950840bae5aa1a23ab2abb0822a9b6f8ed98249882b342eb6cc7ef11db0f8','database/src/writer.rs':'a49b2078bc0c3f02202d19dd3316d93d585db188534ca21b4252bab00a0ad57f','consensus/src/model/stores/virtual_state.rs':'1151b8ccb2ea17e77d32dab746c7b00f13680300738d4863435bcceddc265d47'}
def text(n):p=(R/n).read_bytes();assert sha(p)==PINS[n],n;return p.decode()
def block(s,start):
 a=s.index(start);p=s.index('{',a);level=1;i=p+1
 while level:
  level+=int(s[i]=='{')-int(s[i]=='}');i+=1
 return s[a:i]
def stage(p):
 p.mkdir();s=text('database/src/key.rs');(p/'dbkey.rs').write_text(s[s.index('#[derive(Clone)]'):s.index('impl Display for DbKey')])
 r=text('database/src/registry.rs');(p/'registry.rs').write_text('pub const SEPARATOR: u8 = u8::MAX;\n'+block(r,'#[repr(u8)]')+'\n')
 src=text('consensus/src/model/stores/virtual_state.rs');line=next(x for x in src.splitlines()if x.startswith('pub const POST_TOCCATA_VIRTUAL_STATE_VERSION'));assert line.endswith('= 1;');(p/'version.rs').write_text(line+'\n')
 s=text('database/src/item.rs');(p/'item.rs').write_text(s[s.index('pub struct CachedDbItem<T,'):s.index('#[derive(Clone, Copy, Hash, PartialEq, Eq)]\nstruct EmptyKey')])
 (p/'writer_trait.rs').write_text(block(text('database/src/writer.rs'),'pub trait DbWriter')+'\n');(p/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
 return {q.name:sha(q.read_bytes())for q in sorted(p.iterdir())}
def val(n):return bytes([0xbb,n])
def old(n):return bytes([0xaa,n])
def join(xs):return ','.join(xs)or '-'
def cases():
 out=[]
 # exact VirtualState, previous version, plain, and suffix-alias control.
 for i,(prefix,curr,legacy)in enumerate([(b'\x1c',1,None),(b'\x1c',2,1),(b'\xff\x00',None,None),(b'\x01',255,255)]):
  live=prefix if curr is None else prefix+bytes([curr]);lg=None if curr is None else (prefix if legacy is None else prefix+bytes([legacy]))
  for state,rs,cache in [('empty',{},None),('live',{live:val(12)},None),('bad-live',{live:b'\xcc'},None),('warm-bad-live',{live:b'\xcc'},99),('warm-empty',{},7)] + ([] if lg is None or lg==live else [('legacy',{lg:old(250)},None),('bad-legacy',{lg:b'\xcc'},None),('dual',{live:val(8),lg:old(3)},None),('bad-live-with-legacy',{live:b'\xcc',lg:old(3)},None),('warm-legacy',{lg:old(3)},30)]):
   rs=dict(rs);other=b'\x80\x80';assert other not in (live,lg);rs[other]=b'\x55'
   for action,n in [('read',0),('write',77),('remove',0),('update',17)]:
    out.append((i,state,prefix,curr,legacy,cache,0,action,n,rs))
    # Representative failures on all state transitions, not read-only
    # controls with no writes. Original attempt counter only put/delete.
    if state in ('legacy','dual','live','warm-empty','bad-live-with-legacy') and action!='read' or state=='legacy' and action=='read':
     out.append((i,state,prefix,curr,legacy,cache,1,action,n,rs))
     if action=='remove' or state=='legacy' and action=='read':out.append((i,state,prefix,curr,legacy,cache,2,action,n,rs))
 return out
def oracle():
 lines=[];outputs=[];records=[]
 for i,state,p,c,l,cache,fail,act,n,initial in cases():
  live=p if c is None else p+bytes([c]);lg=None if c is None else p if l is None else p+bytes([l]);m=dict(initial);reads=[];ops=[];steps=[];result=None;error=None
  def get(k):reads.append(k);return m.get(k)
  def put(k,b):steps.append(dict(kind=0,key=k.hex(),value=b.hex()))
  def delete(k):steps.append(dict(kind=1,key=k.hex(),value=None))
  def setcache(x):steps.append(dict(kind=2,key='',value=val(x).hex()if x is not None else None))
  src='none';before=None
  if act in ('read','update'):
   if cache is not None:before=cache;src='cache'
   else:
    b=get(live)
    if b is not None:
     src='live'
     if len(b)==2 and b[0]==0xbb:before=b[1]
     else:error='decode'
    elif lg is not None:
     b=get(lg)
     if b is not None:
      src='legacy'
      if len(b)==2 and b[0]==0xaa:before=(b[1]+10)%256
      else:error='decode'
    if before is None and error is None:error='missing'
   if error is None:
    if act=='read':
     result=before
     if src=='legacy':put(live,val(before));delete(lg);setcache(before)
     elif src=='live':setcache(before)
    else:result=(before+n)%256;setcache(result);put(live,val(result))
  elif act=='write':setcache(n);put(live,val(n))
  else:
   setcache(None);delete(live)
   if lg is not None:delete(lg)
  finalcache=cache;count=0
  for s in steps:
   b=bytes.fromhex(s['value'])if s['value']is not None else None;k=bytes.fromhex(s['key'])
   if s['kind']==2:finalcache=b[1]if b else None;continue
   count+=1;ops.append('p:'+hx(k)+':'+hx(b)if s['kind']==0 else 'd:'+hx(k))
   if count==fail:error='io';break
   if s['kind']==0:m[k]=b
   else:m.pop(k,None)
  outcome=error or ('ok:'+hx(val(result))if result is not None else 'ok:-')
  lines.append(' '.join(['S',hx(p),str(c)if c is not None else '-',str(l)if l is not None else '-',str(cache)if cache is not None else '-',str(fail),act,str(n),*[hx(k)+':'+hx(v)for k,v in sorted(initial.items())]]))
  outputs.append(' '.join([hx(live),hx(lg)if lg is not None else '-',outcome,hx(val(finalcache))if finalcache is not None else '-',join(map(hx,reads)),join(ops),join(hx(k)+':'+hx(b)for k,b in sorted(m.items()))]))
  records.append(dict(layout=i,state=state,prefix=p.hex(),current=c,legacy_suffix=l,live=live.hex(),legacy=lg.hex()if lg is not None else None,cache=val(cache).hex()if cache is not None else None,action=act,argument=n,fail=fail,initial=[dict(key=k.hex(),raw=b.hex())for k,b in sorted(initial.items())],reads=[k.hex()for k in reads],source=src,decoded_before=val(before).hex()if before is not None else None,steps=steps,plan_result=val(result).hex()if result is not None else None,outcome=outcome,final_cache=val(finalcache).hex()if finalcache is not None else None,final_rows=[dict(key=k.hex(),raw=b.hex())for k,b in sorted(m.items())],attempted=ops))
 return ('\n'.join(lines)+'\n').encode(),('\n'.join(outputs)+'\n').encode(),records
def blood(d):
 he=lambda x:f'hex(b"{x}")'; opt=lambda x:'.None'if x is None else f'.Some({he(x)})'; u=lambda x:'.None'if x is None else f'.Some({x}u8)'
 lines=['// Generated synthetic codec-tag fixtures, independent Python and compiled original Rust.','namespace kaspa.singleton_item']
 # Chunk fixture functions to avoid enormous native lowering.
 for group in range(0,len(d),16):
  lines.append(f'test "compiled singleton original trace cases {group} to {min(group+15,len(d)-1)}"{{')
  for x in d[group:group+16]:
   lay=f'plain({he(x["prefix"])})'if x['current']is None else f'versioned({he(x["prefix"])},{x["current"]}u8,{u(x["legacy_suffix"])})'
   rows='['+','.join(f'Physical{{key:{he(z["key"])},raw:{he(z["raw"])}}}'for z in x['initial'])+']'
   expected_rows='['+','.join(f'Physical{{key:{he(z["key"])},raw:{he(z["raw"])}}}'for z in x['final_rows'])+']'
   readkeys='['+','.join(he(z)for z in x['reads'])+']'
   steps='['+','.join(f'Step{{kind:{z["kind"]}u8,key:{he(z["key"])},value:{opt(z["value"])}}}'for z in x['steps'])+']'
   writes='['+','.join('"'+z+'"'for z in x['attempted'])+']'
   source={ 'none':'.None','cache':'.Cache','live':'.Live','legacy':'.Legacy'}[x['source']]
   action=x['action'];a=f'read_plan(l,s)' if action=='read' else f'write_plan(l,s,[187u8,{x["argument"]}u8])' if action=='write' else 'remove_plan(l,s)' if action=='remove' else f'update_plan(l,s,{opt(x["decoded_before"])},{opt(x["plan_result"])})'
   plan_error='.Some(.Missing)'if x['outcome']=='missing' else '.Some(.Decode)'if x['outcome']=='decode'else '.None'
   lines+=[' {',f' let .Some(l)={lay} else{{assert false;return}}',f' assert live_key(l)=={he(x["live"])}&&legacy_key(l)=={opt(x["legacy"])}',f' let rows:Vec<Physical>={rows}',f' let s=Snapshot{{cache:{opt(x["cache"])},rows:rows.clone(),decodes:stub_claims(l,rows)}}',f' let .Ok(p)={a} else{{assert false;return}}',f' let q=report(p);assert q.reads=={readkeys}&&q.origin=={source}&&q.failure=={plan_error}&&q.value=={opt(x["plan_result"])}',f' assert steps_equal(q.steps,{steps})',f' let trace=simulate(p,s,{x["fail"]}u64)',f' assert trace.outcome=="{x["outcome"]}"&&trace.cache=={opt(x["final_cache"])}&&trace.attempted=={writes}',f' assert same_rows(trace.rows,{expected_rows})',' }']
  lines.append('}')
 return '\n'.join(lines)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--check',action='store_true');o=a.parse_args()
 extracted=stage(o.stage);i,e,d=oracle()
 subprocess.run([str(o.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o.stage/'reference.rs'),'-o',str(o.stage/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 native=subprocess.run([str((o.stage/'reference').resolve())],input=i,capture_output=True,check=True).stdout
 assert native==e,(next((a,b)for a,b in zip(native.splitlines(),e.splitlines())if a!=b),len(native),len(e))
 result=dict(scope='Actual pinned original CachedDbItem with synthetic in-memory codec tags and write-failure model; no physical DB',source_pins=PINS,extracted_source_sha256=extracted,input_sha256=sha(i),original_output_sha256=sha(native),cases=d)
 out={'oracle.json':json.dumps(result,sort_keys=True,indent=2)+'\n','fixtures.blood':blood(d),'SOURCE-SHA256.txt':''.join(f'{v}  {k}\n'for k,v in sorted(PINS.items()))}
 for n,b in out.items():
  p=H/n
  if o.check:assert p.read_text()==b,n
  else:p.write_text(b)
 print('Compiled original singleton traces exact',len(d),'I/O failure cases',sum(x['outcome']=='io'for x in d))
