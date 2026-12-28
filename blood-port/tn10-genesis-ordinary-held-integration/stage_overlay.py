#!/usr/bin/env python3
"""Materialize the exact *source-only* consolidated overlay. Never build/test.

Focused stage is reconstructible from a checkout whose exact canonical
source bytes match CANONICAL-PINS.json. Full stages consume an existing
exact PR154 source stage (no executable or private raw artifact included).
All old source is read only. Only an explicitly new output directory is
written. No network, subprocess, compiler, package fetch or shell execution.
"""
import argparse,hashlib,json,pathlib,re,stat
P=pathlib.Path;HERE=P(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
git=lambda b:hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def safe(root,name):
 p=P(name)
 if p.is_absolute()or not p.parts or any(x in ('..','.','')for x in p.parts):raise ValueError(f'invalid relative path: {name}')
 q=root/p
 if not q.resolve().is_relative_to(root.resolve()):raise ValueError(f'outside input root: {name}')
 for part in [q,*q.parents]:
  if part==root:break
  if part.is_symlink():raise ValueError(f'symlink not allowed: {name}')
 return q
def read(root,name):
 q=safe(root,name)
 if not q.is_file()or not stat.S_ISREG(q.stat().st_mode):raise ValueError(f'missing regular source: {name}')
 return q.read_bytes()
def ledger(raw):
 d={}
 for line in raw.decode().splitlines():
  z,n=line.split('  ',1)
  if not re.fullmatch('[0-9a-f]{64}',z)or n in d:raise ValueError('invalid or duplicate ledger row')
  d[n]=z
 return d
def serial(d):return ''.join(f'{sha(b)}  {n}\n' for n,b in sorted(d.items())).encode()
def filemap(root):
 if not root.is_dir()or root.is_symlink():raise ValueError('source root missing or symlink')
 out={}
 for p in root.rglob('*'):
  if p.is_symlink():raise ValueError(f'symlink in stage: {p.relative_to(root)}')
  if p.is_file():
   n=p.relative_to(root).as_posix();out[n]=read(root,n)
  elif not p.is_dir():raise ValueError(f'non-regular stage path: {p.relative_to(root)}')
 return out
def verify_packet():
 m=read(HERE,'PACKAGE-SHA256.txt');pins=ledger(m)
 available={p.relative_to(HERE).as_posix()for p in HERE.rglob('*')if p.is_file()and p.name!='PACKAGE-SHA256.txt'}
 if set(pins)!=available:raise ValueError('missing or undeclared packet file')
 for n,z in pins.items():
  if sha(read(HERE,n))!=z:raise ValueError(f'packet hash mismatch: {n}')
 return sha(m)
def verify_map(d,expected,label):
 want=ledger(expected);actual={n:sha(b)for n,b in d.items()}
 if actual!=want:
  errors=[n for n in sorted(set(want)|set(actual)) if actual.get(n)!=want.get(n)]
  raise ValueError(f'{label}: source mismatch at {errors[:12]} (total {len(errors)})')
 if serial(d)!=expected:raise ValueError(f'{label}: ledger order mismatch')
def canonical_reader(repo,pins):
 cache={}
 def get(name):
  if name in cache:return cache[name]
  spec=pins.get(name)
  if spec is None:raise ValueError(f'undeclared checkout source {name}')
  b=read(repo,name)
  if len(b)!=spec['bytes']or sha(b)!=spec['sha256']or git(b)!=spec['git_blob']:raise ValueError(f'checkout source hash mismatch: {name}')
  cache[name]=b;return b
 return get
def line(source,name):
 lines=[v for v in source.splitlines()if v.startswith('fn '+name+'(')]
 if len(lines)!=1:raise ValueError(f'expected exactly one prior source fixture: {name}')
 return lines[0]
def generated(name,get):
 # Derive existing source fixture text from exact public checkout files;
 # no new proof generation/evaluation or private capture is consumed.
 if name=='focused-existing-fixture':
  b=get('blood-port/tn10-window-acquisition/oracle_tests.blood').decode()
  x=get('blood-port/tn10-window-acquisition/native_fixture_tests.blood').decode()
  names=['initial8_source','initial8_rows','good7','expanded78_source','expanded78_rows','expanded678_source','expanded678_rows']
  text='namespace kaspa.tn10_node_startup\n'
  text+='fn unhex(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for i in 0..s.len()/2{let a=s[2*i];let b=s[2*i+1];v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move v}\n'
  for n in names:text+=line(b+'\n'+x,n)+'\n'
  text+=line(get('blood-port/tn10-node-pipeline/fixtures_tests.blood').decode(),'body8')+'\n'
  text+=line(get('blood-port/tn10-local-predecessor-authority/oracle_tests.blood').decode(),'actual_capture')+'\n'
  return text.encode()
 old=get('blood-port/tn10-genesis-linear-header-validator/oracle_tests.blood').decode()
 if name=='ordinary-fixed-fixtures':
  text='namespace kaspa.tn10_node_startup\n// Three exact prior retained fixed preimages/IDs (no construction/search).\n'
  for n in ['real_0','real_8','unmined_candidate']:
   text+=line(old,n).replace('fn '+n+'()','fn ordinary_fixture_'+n+'()',1)+'\n'
  return text.encode()
 if name=='dual-fixed-fixtures':
  text='namespace kaspa.dual_node\n// UNRUN native tests only: byte-exact prior source54 fixed IDs/preimages.\n// No construction/search or claimed genuine first child.\n'
  for n,m in [('unmined_candidate','native_first_child_proof_negative'),('real_8','native_first_child_detached')]:
   xs=[bytes.fromhex(x)for x in re.findall(r'unhex\(b"([0-9a-f]+)"\)',line(old,n))]
   if len(xs)!=2 or len(xs[0])!=32:raise ValueError('unexpected prior fixed fixture shape')
   a,b=('['+','.join(map(str,v))+']'for v in xs)
   text+=f'priv fn {m}()->kaspa.tn10_bundle.Input{{kaspa.tn10_bundle.Input{{id:{a},preimage:{b}}}}}\n'
  return text.encode()
 raise ValueError(f'unknown generated source {name}')
def compose(repo,mode,base_stage=None):
 mp=json.loads(read(HERE,'SOURCE-MAP.json'));pins=json.loads(read(HERE,'CANONICAL-PINS.json'));stats=json.loads(read(HERE,'STAGE-DELTA.json'))
 get=canonical_reader(repo,pins)
 def material(entry):
  k=entry['kind']
  if k=='canonical':return get(entry['path'])
  if k=='packet':return read(HERE,entry['path'])
  if k=='generated':return generated(entry['name'],get)
  raise ValueError('unknown declared source kind')
 if mode=='focused':
  if base_stage is not None:raise ValueError('focused base is reconstructed from pinned checkout, no external stage needed')
  base={n:material(e)for n,e in mp['focused_base'].items()}
 else:
  if base_stage is None:raise ValueError('full mode requires exact existing source-only PR154 base --base-stage')
  base=filemap(base_stage)
 base_ledger=read(HERE,'BASE-'+mode.upper()+'-SHA256.txt')
 verify_map(base,base_ledger,'exact predecessor')
 new=base|{n:material(e)for n,e in mp['overlays'][mode].items()}
 want=read(HERE,'PROPOSED-'+mode.upper()+'-SHA256.txt')
 verify_map(new,want,'consolidated source')
 st=stats[mode]
 if sha(base_ledger)!=st['base_ledger_sha256']or sha(want)!=st['proposed_ledger_sha256']:raise ValueError('stage ledger pin mismatch')
 if sorted(n for n in base if new[n]!=base[n])!=st['changed_stage_only']or sorted(set(new)-set(base))!=st['added']:raise ValueError('unexpected source overlay delta')
 if len(new)!=st['proposed_files']or len(base)!=st['base_files']or sum(map(len,new.values()))!=st['bytes']:raise ValueError('source size/count mismatch')
 return new,st
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--repo',required=True,type=P,help='BLOOD-KASPA checkout containing blood-port/')
 ap.add_argument('--variant',choices=['focused','full-pure','full-native'],required=True)
 ap.add_argument('--base-stage',type=P,help='exact existing PR154 configured source-only stage for full variants')
 ap.add_argument('--out',type=P,help='fresh directory to materialize; omit for verify only')
 ap.add_argument('--verify-all-canonical',action='store_true',help='also check all canonical source pins before proceeding')
 a=ap.parse_args();packet=verify_packet();repo=a.repo.resolve()
 if a.verify_all_canonical:
  pins=json.loads(read(HERE,'CANONICAL-PINS.json'));get=canonical_reader(repo,pins)
  for n in pins:get(n)
 d,st=compose(repo,a.variant,a.base_stage.resolve()if a.base_stage else None)
 if a.out:
  out=a.out.absolute()
  if out.exists()or out.is_symlink():raise ValueError('output exists; choose new explicit directory')
  out.mkdir(parents=True)
  for n,b in d.items():
   p=safe(out,n);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  verify_map(filemap(out),read(HERE,'PROPOSED-'+a.variant.upper()+'-SHA256.txt'),'materialized source')
 print(json.dumps({'status':'SOURCE_ONLY_STAGE_VERIFIED','variant':a.variant,'packet_manifest_sha256':packet,'source_paths':len(d),'stage_ledger_sha256':st['proposed_ledger_sha256'],'materialized':a.out is not None,'actual_compiler':False,'actual_runtime':False,'current_admission':False},sort_keys=True))
if __name__=='__main__':main()
