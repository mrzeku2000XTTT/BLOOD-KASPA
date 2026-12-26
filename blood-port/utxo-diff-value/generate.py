#!/usr/bin/env python3
"""Frozen original format bytes + independent Python/Rust std-only comparator."""
from pathlib import Path
import argparse,hashlib,json,random,subprocess,os,re,struct
H=Path(__file__).resolve().parent;R=H.parent.parent
sha=lambda b:hashlib.sha256(b).hexdigest();hx=lambda b:b.hex()or '-'
PINS={'consensus/core/src/utxo/utxo_diff.rs':'f4b41e69c9a5d9e6f4230ccbb1a08af2516914e3887dbc298f2cf82110ced3d6','consensus/core/src/utxo/pre_toccata.rs':'a04d514826eff9ff152416ac2f2a4fca47021c11c50041468a87b1e51960fdaf','consensus/core/src/utxo/utxo_collection.rs':'8bf2e12bf10bb890a9b6ababdd49cb44eb74e1789a6e2c4aaede97f30c28ade7','consensus/core/src/utxo/utxo_entry.rs':'beb798ab249fc407920869f77fccc6d0c9afaf871fe0d6ab0f715db1171e4263','consensus/core/src/tx.rs':'23a2a831a1670505927bf660ac12d8bd76d240903bce5605fb0dc8454237c695','consensus/core/src/tx/script_public_key.rs':'4c535653d5af61eba0ebe84311e2e5b651db245fcecb9503bd215f9e22775b6f','crypto/hashes/src/lib.rs':'e4105fddf80926de1b985f1a2d1749a251ae001ed3f7041e02987e2f96773696','utils/src/serde_bytes_fixed_ref/ser.rs':'b171991b7940501a09b86e4e54a6571e2931bb4c1b58ecab7dcee40ce57b4ca1','Cargo.lock':'49cba7d811f0ca791b14c616ae4133f46177a31f081091cf0a70be2a8d9c4bbf','consensus/src/model/stores/utxo_diffs.rs':'f98f7befcb7019617e8d40765c4b375723ec50e3671e33ceb9482ea2016a790e','blood-port/storage-value/package.blood':'3bfd78b1d55a6292aa4ad0916c52719b8b56e79b9f589215c2fe0347f060b5eb','blood-port/storage-value/value.blood':'66445159ee9a451c9e066a780690103aad1a459002673eca59c64bf0074ba7c7','blood-port/storage-value/value_tests.blood':'345a3049753b484bf8d3575f0162596e88eec11a50c56ec7ace73854addb77e3'}
def text(n):p=(R/n).read_bytes();assert sha(p)==PINS[n],n;return p.decode()
def block(s,start):
 a=s.index(start);p=s.index('{',a);level=1;i=p+1
 while level:
  level+=int(s[i]=='{')-int(s[i]=='}');i+=1
 return s[a:i]
def stage(p):
 p.mkdir()
 for n in PINS:text(n)
 pre=text('consensus/core/src/utxo/pre_toccata.rs');u=text('consensus/core/src/utxo/utxo_entry.rs');d=text('consensus/core/src/utxo/utxo_diff.rs');tx=text('consensus/core/src/tx.rs')
 def shape(s,name,derive):
  b=block(s,'pub struct '+name+' {');b='\n'.join(l for l in b.splitlines()if not l.strip().startswith('#['))
  return '#[derive('+derive+')]\n'+b+'\n'
 parts=[shape(tx,'TransactionOutpoint','Debug,Clone,Copy,PartialEq,Eq,Hash'),shape(u,'UtxoEntry','Debug,Clone,PartialEq,Eq'),shape(d,'UtxoDiff','Debug,Clone,PartialEq,Eq'),shape(pre,'PreToccataUtxoEntry','Debug,Clone,PartialEq,Eq'),shape(pre,'PreToccataUtxoDiff','Debug,Clone,PartialEq,Eq')]
 (p/'shapes.rs').write_text('\n'.join(parts))
 (p/'conversion.rs').write_text(block(pre,'impl From<PreToccataUtxoEntry> for UtxoEntry')+'\n'+block(pre,'impl From<PreToccataUtxoDiff> for UtxoDiff')+'\n')
 (p/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
 return {q.name:sha(q.read_bytes())for q in sorted(p.iterdir())}
def row(id,index,amount,version,script,daa,cb,cov=None):
 return dict(id=id.hex(),index=index,amount=amount,version=version,script=script.hex(),daa=daa,coinbase=bool(cb),covenant=cov.hex()if cov is not None else None)
def key(r):return bytes.fromhex(r['id'])+struct.pack('<I',r['index'])
def entry(r,legacy):
 p=struct.pack('<QHQ',r['amount'],r['version'],len(bytes.fromhex(r['script'])))+bytes.fromhex(r['script'])+struct.pack('<Q?',r['daa'],r['coinbase'])
 cov=r['covenant']
 if legacy:assert cov is None;return p
 return p+(b'\0'if cov is None else b'\1'+bytes.fromhex(cov))
def side(rows,legacy):return struct.pack('<Q',len(rows))+b''.join(key(r)+entry(r,legacy)for r in rows)
def wire(a,r,legacy,canonical=False):
 if canonical:a=sorted(a,key=key);r=sorted(r,key=key)
 assert len({key(x)for x in a})==len(a) and len({key(x)for x in r})==len(r)
 return side(a,legacy)+side(r,legacy)
def original_fixture():
 u=text('consensus/core/src/utxo/utxo_diff.rs');s=text('consensus/src/model/stores/utxo_diffs.rs')
 def extract(src):return bytes.fromhex(re.search(r'const PRE_TOCCATA_HEX: &str = "([0-9a-f]+)"',src).group(1))
 f=extract(u);assert f==extract(s)
 a=[row(b'\x11'*32,0,0x0123456789abcdef,0,bytes.fromhex('76a914010203'),42,True),row(b'\x33'*32,4,500,0,b'\xaa\xbb',100,False)]
 r=[row(b'\x44'*32,11,777,0,bytes.fromhex('deadbeef'),12,True),row(b'\x22'*32,7,2_000_000,0,b'\x51\x52',99,False)]
 assert wire(a,r,True)==f
 e=text('consensus/core/src/utxo/utxo_entry.rs')
 def ef(name):
  m=re.search(r'const '+name+r': &str = "([^"]+)"',e).group(1);return bytes.fromhex(m.replace('\\','').replace('\n','').replace(' ',''))
 some=dict(a[0],covenant='5a'*32)
 assert entry(a[0],True)==ef('PRE_TOCCATA_HEX') and entry(a[0],False)==ef('POST_TOCCATA_NONE_HEX') and entry(some,False)==ef('POST_TOCCATA_SOME_HEX')
 return a,r,some,dict(legacy_diff=f.hex(),legacy_diff_sha256=sha(f),legacy_entry=ef('PRE_TOCCATA_HEX').hex(),current_none_entry=ef('POST_TOCCATA_NONE_HEX').hex(),current_some_entry=ef('POST_TOCCATA_SOME_HEX').hex())
def cases():
 a,r,some,f=original_fixture()
 out=[('frozen-pre-toccata-diff',True,a,r),('current-outer-with-original-entry-fixtures',False,[some,a[1]],r),('empty-legacy',True,[],[]),('empty-current',False,[],[])]
 # Same raw hash with indices ordering by little-endian bytes, not numeric.
 same=[row(b'\xf1'*32,i,2**64-1,65535,b'',2**64-1,True,None)for i in [1,256,65536,0,2**32-1]]
 out.append(('raw-le-index-order-cross-side',False,same,[dict(same[1],daa=7,covenant='00'*32)]))
 rng=random.Random(0xB100D1)
 for i in range(24):
  legacy=i%2==0
  def make(n):return [row(rng.randbytes(32),rng.randrange(2**32),rng.randrange(2**64),rng.randrange(2**16),rng.randbytes(rng.randrange(30)),rng.randrange(2**64),bool(rng.randrange(2)),None if legacy or rng.randrange(2)==0 else rng.randbytes(32))for _ in range(n)]
  a=make(i%5);r=make((i*3)%5)
  if a and i%3==0:r.append(dict(a[-1],daa=(a[-1]['daa']+1)%(2**64)))
  rng.shuffle(a);rng.shuffle(r);out.append(('synthetic-'+str(i),legacy,a,r))
 return out,f
def oracle():
 c,f=cases();ins=[];outs=[];d=[]
 for name,legacy,a,r in c:
  ins.append(f'{"L"if legacy else"C"} {len(a)} {len(r)}')
  for v in a+r:ins.append(' '.join(map(str,[v['id'],v['index'],v['amount'],v['version'],v['script']or'-',v['daa'],int(v['coinbase']),v['covenant']or'-'])))
  raw=wire(a,r,legacy);canon=wire(a,r,legacy,True);mig=wire(a,r,False,True);outs.append(f'{raw.hex()} {canon.hex()} {mig.hex()}')
  d.append(dict(name=name,legacy=legacy,add=a,remove=r,ordered=raw.hex(),canonical=canon.hex(),migrated=mig.hex(),ordered_is_canonical=raw==canon))
 return ('\n'.join(ins)+'\n').encode(),('\n'.join(outs)+'\n').encode(),d,f
def blood(c):
 he=lambda x:f'hex(b"{x}")'
 def bv(x):return str(x).lower()
 def rec(x):return f'Record{{tx_id:{he(x["id"])},index:{x["index"]}u32,entry:kaspa.utxovalue.Entry{{amount:{x["amount"]}u64,version:{x["version"]}u16,script:{he(x["script"])},block_daa_score:{x["daa"]}u64,is_coinbase:{bv(x["coinbase"])},covenant_id:'+('.None'if x['covenant']is None else f'.Some({he(x["covenant"])})')+'}}'
 lines=['// Frozen original fixture plus deterministic synthetic exact expected bytes.','namespace kaspa.utxo_diff_value']
 for k in range(0,len(c),8):
  lines.append(f'test "outer UTXO diff exact source and comparator cases {k} to {min(k+7,len(c)-1)}"{{')
  for x in c[k:k+8]:
   lay='.Legacy'if x['legacy']else'.Current';a='['+','.join(map(rec,x['add']))+']';r='['+','.join(map(rec,x['remove']))+']'
   lines+=[' {',f' let d=Diff{{add:{a},remove:{r}}}',f' let original={he(x["ordered"])};let canonical={he(x["canonical"])}',f' assert encode_ordered(d,{lay})==.Ok(original.clone())&&encode_diff(d,{lay})==.Ok(canonical.clone())',f' let .Ok(v)=decode_diff(original,{lay}) else{{assert false;return}}',f' assert v.canonical_order=={bv(x["ordered_is_canonical"])}&&same_diff(v.diff,d)',f' assert encode_ordered(v.diff,{lay})==.Ok(original.clone())&&encode_diff(v.diff,{lay})==.Ok(canonical.clone())',f' let .Ok(w)=decode_diff(canonical,{lay}) else{{assert false;return}}',f' assert w.canonical_order&&encode_diff(w.diff,{lay})==.Ok(canonical.clone())']
   if x['legacy']:lines.append(f' assert migrate_to_current(original)==.Ok({he(x["migrated"])})')
   lines.append(' }')
  lines.append('}')
 return '\n'.join(lines)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--check',action='store_true');o=a.parse_args()
 extracted=stage(o.stage);i,e,c,f=oracle()
 subprocess.run([str(o.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o.stage/'reference.rs'),'-o',str(o.stage/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 native=subprocess.run([str((o.stage/'reference').resolve())],input=i,capture_output=True,check=True).stdout
 assert native==e,(next((a,b)for a,b in zip(native.splitlines(),e.splitlines())if a!=b),len(native),len(e))
 result=dict(scope='Original frozen Rust bincode fixtures + actual compiled original shadow conversion bodies with independent Rust std-only serializer and Python; not real bincode crate',source_pins=PINS,extracted_source_sha256=extracted,input_sha256=sha(i),rust_std_output_sha256=sha(native),frozen=f,cases=c)
 out={'oracle.json':json.dumps(result,sort_keys=True,indent=2)+'\n','fixtures.blood':blood(c),'SOURCE-SHA256.txt':''.join(f'{v}  {k}\n'for k,v in sorted(PINS.items()))}
 for n,b in out.items():
  p=H/n
  if o.check:assert p.read_text()==b,n
  else:p.write_text(b)
 print('Frozen original diff and 3 entry fixtures exact; independent Rust std/Python cases',len(c))
