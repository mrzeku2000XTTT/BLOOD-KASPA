#!/usr/bin/env python3
"""Pinned original method extractor and independent public byte oracle."""
from pathlib import Path
import argparse,hashlib,json,random,subprocess,os
H=Path(__file__).resolve().parent;R=H.parent.parent
sha=lambda b:hashlib.sha256(b).hexdigest();hx=lambda b:b.hex()or '-'
PINS={'database/src/key.rs':'7e2c01d136087b60a560bae742a8b90f147aabf605c9f3ddc9a1980363a956e2','database/src/access.rs':'575a7692985cf92dbf7c710c6dc0a9da15e91a1a59022b2d94159f58a6aa4bc5','database/src/registry.rs':'d5b950840bae5aa1a23ab2abb0822a9b6f8ed98249882b342eb6cc7ef11db0f8','database/src/writer.rs':'a49b2078bc0c3f02202d19dd3316d93d585db188534ca21b4252bab00a0ad57f','consensus/src/model/stores/utxo_diffs.rs':'f98f7befcb7019617e8d40765c4b375723ec50e3671e33ceb9482ea2016a790e'}
def text(n):p=(R/n).read_bytes();assert sha(p)==PINS[n],n;return p.decode()
def block(s,start):
 a=s.index(start);p=s.index('{',a);level=1;i=p+1
 while level:
  level+=int(s[i]=='{')-int(s[i]=='}');i+=1
 return s[a:i]
def stage(p):
 p.mkdir()
 s=text('database/src/key.rs')
 k=s[s.index('#[derive(Clone)]'):s.index('impl Display for DbKey')]
 (p/'dbkey.rs').write_text(k)
 r=text('database/src/registry.rs');registry=block(r,'#[repr(u8)]');(p/'registry.rs').write_text('pub const SEPARATOR: u8 = u8::MAX;\n'+registry+'\n')
 v=text('consensus/src/model/stores/utxo_diffs.rs');line=next(x for x in v.splitlines()if x.startswith('pub const POST_TOCCATA_UTXO_DIFFS_VERSION'));assert line.endswith('= 1;');(p/'version.rs').write_text(line+'\n')
 s=text('database/src/access.rs');m=[block(s,x)for x in ('pub fn has(&self, key:', 'pub fn read(&self, key:', 'fn read_versioned(', 'fn build_write_key(', 'fn delete_both_layouts(')]
 (p/'access_methods.rs').write_text('impl<TKey,TData:Clone,TLegacy> CachedDbAccess<TKey,TData,TLegacy>{\n'+'\n'.join(m)+'\n}\n')
 (p/'writer_trait.rs').write_text(block(text('database/src/writer.rs'),'pub trait DbWriter')+'\n')
 (p/'reference.rs').write_bytes((H/'reference.rs').read_bytes())
 return {x.name:sha(x.read_bytes())for x in sorted(p.iterdir())}
def cases():
 rng=random.Random(0xB100D);builders=[]
 for i in range(12):
  p=[b'',b'\x19',b'\xff\xff',b'\x05\xff\x02'][i%4];k=rng.randbytes(i*3);b=rng.randbytes(i%5);z=rng.randbytes(i%9);s=rng.randbytes(i%3)
  builders.append((p,k,b,z,s))
 vals=[]
 for i in range(16):
  p=[b'\x19',b'\x05\xff',b'\x01\x00',b'\xff'][i%4];key=([b'\x00'*32,b'\xff'*32,bytes(range(32)),bytes(range(31,-1,-1))][i]if i<4 else rng.randbytes([1,4,32,64][i%4]));suffix=[1,0,255,7][i%4];base=p+key;live=base+bytes([suffix]);bad=base+bytes([(suffix+1)%256]);long=live+b'\x00'
  # Neighboring store/logical keys can never match exact fixed-width prefix.
  neighbor=base[:-1]+bytes([base[-1]^1]);others=[(neighbor+bytes([suffix]),b'\xbb'),(p+b'\xfe'*(len(key)+2),b'\xbb')]
  others=[x for x in others if not x[0].startswith(base)]
  for label,version,rows in [('empty',suffix,[]),('legacy',suffix,[(base,b'\xaa')]),('current',suffix,[(live,b'\xbb')]),('unknown',suffix,[(bad,b'\xbb')]),('long',suffix,[(long,b'\xbb')]),('dual',suffix,[(live,b'\xbb'),(base,b'\xaa')]),('dual-tail',suffix,[(live,b'\xbb'),(bad,b'\xbb')]),('plain-exact',None,[(base,b'\xbb')]),('plain-suffix-only',None,[(live,b'\xbb')])]:
   rows=others+rows;assert len({x[0]for x in rows})==len(rows);rng.shuffle(rows);vals.append((i,label,p,key,version,rows))
 # Explicit concrete prefix 25 and suffix 1 across every 32B hash.
 for i,key in enumerate([b'\x00'*32,b'\xff'*32,bytes(range(32)),bytes(range(31,-1,-1))]):
  base=b'\x19'+key;vals.append((16+i,'utxo-diff',b'\x19',key,1,[(base+b'\x01',b'\xbb')]))
 return builders,vals
def oracle():
 b,v=cases();ins=[];outs=[];bs=[];vs=[]
 for p,k,bucket,z,s in b:
  ins.append(' '.join(['B',*map(hx,[p,k,bucket,z,s])]))
  full=p+k+bucket+z+s;first=len(p);before=first+len(bucket)+len(z);w=p+k+s;u=p+bytes([len(bucket)])+k
  outs.append(f'B {hx(full)} {first} {before} {before} {hx(w)} {first} {hx(u)} {first+1+len(k)}')
  bs.append(dict(prefix=p.hex(),key=k.hex(),bucket=bucket.hex(),add_key=z.hex(),suffix=s.hex(),full=full.hex(),initial_prefix=first,final_prefix=before,suffixed=w.hex(),suffixed_prefix=first,bucketed=u.hex(),bucketed_prefix=first+1+len(k)))
 for i,label,p,key,suffix,rows in v:
  ins.append(' '.join(['V',hx(p),hx(key),str(suffix)if suffix is not None else '-',*[hx(k)+':'+hx(z)for k,z in rows]]))
  base=p+key;w=base if suffix is None else base+bytes([suffix]);delkeys=[base]if suffix is None else [w,base]
  matches=sorted(k for k,d in rows if (k==base if suffix is None else k.startswith(base)))
  if not matches:out='missing'
  elif suffix is None:out='current'
  elif len(matches[0])==len(base):out='legacy'
  elif len(matches[0])!=len(base)+1:out='length'
  elif matches[0][-1]!=suffix:out='version'
  else:out='current'
  strict='ambiguous'if len(matches)>1 else out
  outs.append(f'V {int(bool(matches))} {out} {hx(w)} {len(p)} '+','.join(map(hx,delkeys)))
  # Independent mathematical shortest prefix successor (None for no finite cap)
  end=None
  for j in range(len(base)-1,-1,-1):
   if base[j]!=255:end=base[:j]+bytes([base[j]+1]);break
  vs.append(dict(index=i,label=label,prefix=p.hex(),key=key.hex(),suffix=suffix,rows=[k.hex()for k,d in rows],has=bool(matches),original=out,strict=strict,write=w.hex(),prefix_len=len(p),delete=[x.hex()for x in delkeys],upper=end.hex()if end is not None else None))
 return ('\n'.join(ins)+'\n').encode(),('\n'.join(outs)+'\n').encode(),dict(scope='Actual original pinned DbKey and CachedDbAccess row-key methods using synthetic ordered in-memory adapter; no physical storage or bincode',source_pins=PINS,build_cases=bs,version_cases=vs)
def blood(d):
 def he(x):return f'hex(b"{x}")'
 lines=['// Deterministic public byte fixtures from Python and actually compiled original methods.','namespace kaspa.versioned_keys','test "exact original DbKey prefix accounting fixtures"{']
 for x in d['build_cases']:
  p,k,b,z,s=[he(x[y])for y in ('prefix','key','bucket','add_key','suffix')]
  lines+=[' {',f' let .Some(a)=new_key({p},{k}) else{{assert false;return}}',f' assert prefix_len(a)=={x["initial_prefix"]}',f' let .Some(q)=add_bucket(a,{b}) else{{assert false;return}}',f' let .Some(q)=add_key(q,{z}) else{{assert false;return}}',f' let .Some(q)=add_suffix(q,{s}) else{{assert false;return}}',f' assert bytes(q)=={he(x["full"])}&&prefix_len(q)=={x["final_prefix"]}',f' let .Some(w)=new_with_suffix({p},{k},{s}) else{{assert false;return}}',f' assert bytes(w)=={he(x["suffixed"])}&&prefix_len(w)=={x["suffixed_prefix"]}',f' let .Some(u)=new_with_bucket({p},[{len(bytes.fromhex(x["bucket"]))}u8],{k}) else{{assert false;return}}',f' assert bytes(u)=={he(x["bucketed"])}&&prefix_len(u)=={x["bucketed_prefix"]}',' }']
 lines+=['}','test "compiled original versioned row key policy plus explicit duplicate refusal"{']
 for x in d['version_cases']:
  suffix='.None' if x['suffix'] is None else f'.Some({x["suffix"]}u8)';key=he(x['key']);rows='['+','.join(he(z)for z in x['rows'])+']';ds='['+','.join(he(z)for z in x['delete'])+']';upper='.None'if x['upper']is None else f'.Some({he(x["upper"])})'
  outcome={'missing':'.Err(.Missing)','legacy':'.Ok(.Legacy)','current':'.Ok(.Current)','version':'.Err(.Version)','length':'.Err(.Length)','ambiguous':'.Err(.Ambiguous)'}[x['strict']]
  lines+=[' {',f' let .Some(a)=layout({he(x["prefix"])},{len(bytes.fromhex(x["key"]))},{suffix}) else{{assert false;return}}',f' let rows:Vec<Vec<u8>>={rows}',f' assert has(a,{key},rows)==.Ok({str(x["has"]).lower()})',f' assert classify(a,{key},rows) is {outcome}',f' let .Ok(w)=write_key(a,{key}) else{{assert false;return}}',f' assert bytes(w)=={he(x["write"])}&&prefix_len(w)=={x["prefix_len"]}',f' assert delete_keys(a,{key})==.Ok({ds})',f' let .Ok(r)=scan_bounds(a,{key}) else{{assert false;return}}',f' assert r.upper=={upper}',f' assert insert_key(a,{key},rows) is .'+('Err(.AlreadyExists)'if x['has'] else 'Ok'), ' }']
 return '\n'.join(lines+['}'])+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--check',action='store_true');o=a.parse_args()
 extracted=stage(o.stage);i,expected,d=oracle()
 subprocess.run([str(o.rustc.resolve()),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(o.stage/'reference.rs'),'-o',str(o.stage/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 native=subprocess.run([str((o.stage/'reference').resolve())],input=i,capture_output=True,check=True).stdout
 assert native==expected,(next((a,b)for a,b in zip(native.splitlines(),expected.splitlines())if a!=b),len(native),len(expected))
 d.update(extracted_source_sha256=extracted,input_sha256=sha(i),original_output_sha256=sha(native))
 out={'oracle.json':json.dumps(d,sort_keys=True,indent=2)+'\n','fixtures.blood':blood(d),'SOURCE-SHA256.txt':''.join(f'{v}  {k}\n'for k,v in sorted(PINS.items()))}
 for n,b in out.items():
  p=H/n
  if o.check:assert p.read_text()==b,n
  else:p.write_text(b)
 print('Compiled original byte/policy match',len(d['build_cases']),len(d['version_cases']),'explicit stricter duplicate cases',sum(x['strict']=='ambiguous'for x in d['version_cases']))
