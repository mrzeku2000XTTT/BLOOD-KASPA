#!/usr/bin/env python3
"""Pin actual original batch methods and build independent immutable model."""
from pathlib import Path
import argparse,hashlib,json,subprocess,os
H=Path(__file__).resolve().parent;R=H.parent.parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda b:hashlib.sha256(b).digest();hx=lambda b:b.hex()or '-';le=lambda n,w=8:int(n).to_bytes(w,'little')
PINS={'database/src/key.rs':'7e2c01d136087b60a560bae742a8b90f147aabf605c9f3ddc9a1980363a956e2','database/src/access.rs':'575a7692985cf92dbf7c710c6dc0a9da15e91a1a59022b2d94159f58a6aa4bc5','database/src/registry.rs':'d5b950840bae5aa1a23ab2abb0822a9b6f8ed98249882b342eb6cc7ef11db0f8','database/src/writer.rs':'a49b2078bc0c3f02202d19dd3316d93d585db188534ca21b4252bab00a0ad57f','consensus/src/model/stores/utxo_diffs.rs':'f98f7befcb7019617e8d40765c4b375723ec50e3671e33ceb9482ea2016a790e','blood-port/versioned-store-keys/PACKAGE-SHA256.txt':'1550118d2d6cb710e77fc1489c123b7a8ae5c84ce5327303a2f292dbd07117d4','blood-port/utxo-diff-value/PACKAGE-SHA256.txt':'fd3723b0e5b1b6217106ba29dd6f64e461b9e787e71b459f2ce0c9d39a46e29f','blood-port/utxo-diff-value/oracle.json':'05ae9e175c18ed379fb90c2446fb0aa13a6cb9caf1b3b2339f41ff699aab6696','blood-port/storage-value/value.blood':'66445159ee9a451c9e066a780690103aad1a459002673eca59c64bf0074ba7c7','blood-port/storage-value/package.blood':'3bfd78b1d55a6292aa4ad0916c52719b8b56e79b9f589215c2fe0347f060b5eb','blood-port/storage-value/value_tests.blood':'345a3049753b484bf8d3575f0162596e88eec11a50c56ec7ace73854addb77e3'}
def text(n):p=(R/n).read_bytes();assert sha(p)==PINS[n],n;return p.decode()
def block(s,start):
 a=s.index(start);p=s.index('{',a);level=1;i=p+1
 while level:
  level+=int(s[i]=='{')-int(s[i]=='}');i+=1
 return s[a:i]
def stage(p):
 p.mkdir()
 for n in PINS:text(n)
 for pkg in ('versioned-store-keys','utxo-diff-value'):
  for l in text('blood-port/'+pkg+'/PACKAGE-SHA256.txt').splitlines():
   z,n=l.split('  ');assert sha((P/pkg/n).read_bytes())==z
 s=text('database/src/key.rs');(p/'dbkey.rs').write_text(s[s.index('#[derive(Clone)]'):s.index('impl Display for DbKey')])
 r=text('database/src/registry.rs');(p/'registry.rs').write_text('pub const SEPARATOR: u8 = u8::MAX;\n'+block(r,'#[repr(u8)]')+'\n')
 t=text('consensus/src/model/stores/utxo_diffs.rs');line=next(x for x in t.splitlines()if x.startswith('pub const POST_TOCCATA_UTXO_DIFFS_VERSION'));assert line.endswith('= 1;');(p/'version.rs').write_text(line+'\n')
 (p/'store.rs').write_text('impl DbUtxoDiffsStore{\n'+block(t,'pub fn insert_batch(')+'\n'+block(t,'pub fn delete_batch(')+'\n}\n')
 s=text('database/src/access.rs');m=[block(s,x)for x in ('pub fn has(&self, key:', 'pub fn write(&self,', 'pub fn delete(&self,', 'fn build_write_key(', 'fn delete_both_layouts(')];(p/'access.rs').write_text('impl<TKey:Ord,TData> CachedDbAccess<TKey,TData>{\n'+'\n'.join(m)+'\n}\n')
 w=text('database/src/writer.rs');(p/'writer.rs').write_text(block(w,'pub trait DbWriter')+'\n'+w[w.index('pub struct BatchDbWriter'):w.index('impl<T: DbWriter> DbWriter for &mut T')])
 (p/'reference.rs').write_bytes((H/'reference.rs').read_bytes());return {x.name:sha(x.read_bytes())for x in sorted(p.iterdir())}
def hash(n):return bytes([n])*32
def key(n,tail=b''):return b'\x19'+hash(n)+tail
def live(n):return key(n,b'\x01')
def cases():
 d=json.loads(text('blood-port/utxo-diff-value/oracle.json'))['cases']
 legacy=bytes.fromhex(d[0]['ordered']);current=bytes.fromhex(d[0]['migrated']);post=bytes.fromhex(d[1]['canonical']);empty=bytes.fromhex(d[3]['canonical']);other=b'\x1c\x01';ov=b'\x7f'
 return [
  ('insert-absent',True,{},[('I',1,post)]),
  ('delete-legacy',True,{key(1):legacy},[('D',1,None)]),
  ('delete-dual-retain-unknown',True,{key(2):legacy,live(2):post,key(2,b'\x07'):b'\xfe',other:ov},[('D',2,None)]),
  ('explicit-direct-migration',True,{key(3):legacy,other:ov},[('M',3,current)]),
  ('mixed-distinct',True,{key(3):legacy,key(2):legacy,live(2):post,key(2,b'\x07'):b'\xfe',other:ov},[('M',3,current),('D',2,None),('I',1,post)]),
  ('no-op-delete-and-empty-insert',True,{other:ov},[('D',5,None),('I',4,empty)]),
  ('legacy-existing-insert-refused',False,{key(1):legacy},[('I',1,post)]),
  ('unknown-existing-insert-refused',False,{key(1,b'\x03'):b'\xfe'},[('I',1,post)]),
  ('pending-delete-then-insert-legacy-refused',False,{key(1):legacy},[('D',1,None),('I',1,post)]),
  ('pending-duplicate-insert-refused-by-cache',False,{},[('I',1,post),('I',1,current)]),
  ('uncommitted-delete-absent-then-insert-original-allows',False,{},[('D',1,None),('I',1,post)])
 ]
def join(v):return ','.join(v)or '-'
def sortedrows(m):return [dict(key=k.hex(),raw=v.hex())for k,v in sorted(m.items())]
def rowstr(m):return join(hx(k)+':'+hx(v)for k,v in sorted(m.items()))
def opstr(ops):return join('d:'+hx(k)if v is None else 'p:'+hx(k)+':'+hx(v)for k,v in ops)
def opdict(ops):return [dict(key=k.hex(),value=v.hex()if v is not None else None)for k,v in ops]
def content(m):return h(b'KBDIFROW'+le(len(m),2)+b''.join(le(len(k),2)+k+le(len(v),4)+v for k,v in sorted(m.items())))
def gen(rev,c):return sha(b'KBDIFGEN'+le(rev)+c)
def oracle():
 ins=[];outs=[];records=[]
 for i,(name,safe,base,cmds)in enumerate(cases()):
  ins.append(f'{len(base)} {len(cmds)}');ins.extend(hx(k)+' '+hx(v)for k,v in sorted(base.items()))
  cache=set();ops=[];results=[]
  for kind,n,v in cmds:
   ins.append(' '.join([kind,hash(n).hex(),hx(v)if v is not None else'-']))
   if kind=='I':
    if n in cache or any(k.startswith(key(n))for k in base):results.append('exists');continue
    cache.add(n);ops.append((live(n),v))
   elif kind=='D':cache.discard(n);ops.extend([(live(n),None),(key(n),None)])
   else:ops.extend([(live(n),None),(key(n),None),(live(n),v)])
   results.append('ok')
  next=dict(base);inv=[]
  for k,v in ops:
   if k in next:inv.append((k,next[k]))
   elif v is not None:inv.append((k,None))
   if v is None:next.pop(k,None)
   else:next[k]=v
  inv=inv[::-1]
  outs.append(' '.join([join(results),opstr(ops),rowstr(base),join(hash(n).hex()for n in sorted(cache)),rowstr(next)]))
  rev=100+i;bc=content(base);nc=content(next)
  restored=dict(next)
  for k,v in inv:
   if v is None:restored.pop(k,None)
   else:restored[k]=v
  assert base==restored
  records.append(dict(name=name,safe=safe,revision=rev,base=sortedrows(base),commands=[dict(kind=k,hash=hash(n).hex(),raw=v.hex()if v is not None else None)for k,n,v in cmds],original_results=results,original_precommit_cache=[hash(n).hex()for n in sorted(cache)],ops=opdict(ops),inverse=opdict(inv),post=sortedrows(next),base_content=bc.hex(),next_content=nc.hex(),base_generation=gen(rev,bc),next_generation=gen(rev+1,nc),rollback_generation=gen(rev+2,bc)))
 return ('\n'.join(ins)+'\n').encode(),('\n'.join(outs)+'\n').encode(),records
def blood(d):
 he=lambda x:f'hex(b"{x}")'
 def rows(xs):return '['+','.join('Physical{key:'+he(x['key'])+',raw:'+he(x['raw'])+'}'for x in xs)+']'
 def ops(xs):return '['+','.join('Op{key:'+he(x['key'])+',value:'+('.None'if x['value']is None else '.Some('+he(x['value'])+')')+'}'for x in xs)+']'
 lines=['// Exact previous public UTXO diff fixtures and independent batch images.','namespace kaspa.diff_versioned_batch']
 for x in d:
  if not x['safe']:continue
  lines.append('test "'+x['name']+' immutable key/value batch and inverse"{')
  lines.append(f' let .Ok(base)=image({x["revision"]}u64,{rows(x["base"])}) else{{assert false;return}}')
  lines.append(f' assert generation_pin(base)=={he(x["base_generation"])}&&content_pin(base)=={he(x["base_content"])}')
  lines.append(' let req:Vec<Request>=[]')
  for a in x['commands']:
   if a['kind']=='I':
    lines.append(f' let .Ok(d)=kaspa.utxo_diff_value.decode_diff({he(a["raw"])},.Current) else{{assert false;return}}')
    lines.append(' req.push(Request{kind:0,hash:'+he(a['hash'])+',diff:.Some(d.diff.clone())})')
   else:lines.append(' req.push(Request{kind:'+('1'if a['kind']=='D'else'2')+',hash:'+he(a['hash'])+',diff:.None})')
  lines+=[' let .Ok(p)=prepare(base,req) else{assert false;return}',' let q=report(p)',f' assert ops_equal(q.ops,{ops(x["ops"])})&&ops_equal(q.inverse,{ops(x["inverse"])})',f' assert q.next_generation=={he(x["next_generation"])}&&q.next_content=={he(x["next_content"])}&&!q.physical_write_allowed&&!q.current_admission_allowed',f' for i in 0..q.ops.len()+1{{assert commit(base,p,.Some(i)) is .Err(.Interrupted);assert generation_pin(base)=={he(x["base_generation"])}}}',' let .Ok(after)=commit(base,p,.None) else{assert false;return}',f' assert same_rows(rows(after),{rows(x["post"])})&&generation_pin(after)=={he(x["next_generation"])}',' assert commit(after,p,.None) is .Err(.Stale)',' for i in 0..q.inverse.len()+1{assert rollback(after,p,.Some(i)) is .Err(.Interrupted)}',' let .Ok(restored)=rollback(after,p,.None) else{assert false;return}',f' assert same_rows(rows(restored),{rows(x["base"])})&&content_pin(restored)==content_pin(base)&&generation_pin(restored)=={he(x["rollback_generation"])}',' assert generation_pin(restored)!=generation_pin(base)&&commit(restored,p,.None) is .Err(.Stale)&&rollback(restored,p,.None) is .Err(.Stale)','}']
 return '\n'.join(lines)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--check',action='store_true');o=a.parse_args()
 extracted=stage(o.stage);i,e,d=oracle()
 subprocess.run([str(o.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o.stage/'reference.rs'),'-o',str(o.stage/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 native=subprocess.run([str((o.stage/'reference').resolve())],input=i,capture_output=True,check=True).stdout
 assert native==e,(next((a,b)for a,b in zip(native.splitlines(),e.splitlines())if a!=b),len(native),len(e))
 result=dict(scope='Actual original high-level batch key/cache order and direct lower-level compare with preencoded public fixture values; independent immutable Blood batch/inverse model',source_pins=PINS,extracted_source_sha256=extracted,input_sha256=sha(i),original_output_sha256=sha(native),cases=d)
 out={'oracle.json':json.dumps(result,sort_keys=True,indent=2)+'\n','fixtures.blood':blood(d),'SOURCE-SHA256.txt':''.join(f'{v}  {k}\n'for k,v in sorted(PINS.items()))}
 for n,b in out.items():
  p=H/n
  if o.check:assert p.read_text()==b,n
  else:p.write_text(b)
 print('Actual original queue trace cases',len(d),'immutable batch/inverse',sum(x['safe']for x in d))
