#!/usr/bin/env python3
"""Exact published schema2 body-group source62 base + consolidated corrected ordinary cold candidate owner.
No compiler, executable, DB/checkpoint, mount, subprocess, network.
Default verifies bytes in memory, optional explicit fresh source directory.
"""
import argparse,hashlib,json,os,re,stat
from pathlib import Path,PurePosixPath
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
MAX_FILE=16*1024**2
MAX_TOTAL=64*1024**2
def require(ok,msg):
 if not ok:raise ValueError(msg)
def root(p):
 a=Path(os.path.abspath(p));require(a.resolve(strict=True)==a and stat.S_ISDIR(a.lstat().st_mode),'ordinary non-symlink root required');return a
def parts(name):
 p=PurePosixPath(name)
 require(str(p)==name and not p.is_absolute()and p.parts and all(re.fullmatch(r'[A-Za-z0-9._-]+',s)and s not in ('.','..')for s in p.parts),'unsafe source path')
 return p.parts
def read(r,n,h=None):
 p=r
 for s in parts(n)[:-1]:
  p=p/s;require(stat.S_ISDIR(p.lstat().st_mode),'unsafe source parent')
 p=p/parts(n)[-1];st=p.lstat();require(stat.S_ISREG(st.st_mode)and st.st_size<=MAX_FILE,'invalid source file')
 stamp=lambda s:(s.st_mode,s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 fd=os.open(p,os.O_RDONLY|getattr(os,'O_NOFOLLOW',0))
 with os.fdopen(fd,'rb')as f:
  require(stamp(os.fstat(f.fileno()))==stamp(st),'source changed before read')
  b=f.read(MAX_FILE+1)
  require(stamp(os.fstat(f.fileno()))==stamp(st),'source changed while reading')
 require(len(b)==st.st_size and stamp(p.lstat())==stamp(st),'source identity changed')
 if h is not None:require(sha(b)==h,'source pin failed '+n)
 return b
def ledger(m):
 return ''.join(f'{h}  {n}\n'for n,h in sorted(m.items())).encode()
def parse(b):
 p={}
 for l in b.decode('utf-8').splitlines():
  h,n=l.split('  ',1);parts(n);require(n not in p and re.fullmatch(r'[0-9a-f]{64}',h),'invalid source ledger');p[n]=h
 require(ledger(p)==b,'noncanonical source ledger order');return p
def verify_tree(r,pins):
 dirs={'/'.join(parts(n)[:j])for n in pins for j in range(1,len(parts(n)))}
 data={};total=0
 def walk(folder,prefix):
  nonlocal total
  for x in sorted(folder.iterdir()):
   n=prefix+x.name;st=x.lstat()
   if stat.S_ISDIR(st.st_mode):
    require(n in dirs,'undeclared source directory');walk(x,n+'/')
   else:
    require(n in pins and stat.S_ISREG(st.st_mode),'unknown or unsafe source file')
    b=read(r,n,pins[n]);total+=len(b);require(total<=MAX_TOTAL,'source aggregate exceeds cap');data[n]=b
 walk(r,'');require(set(pins)==set(data),'source inventory incomplete');return data
def verify_packet(expected):
 require(re.fullmatch(r'[0-9a-f]{64}',expected),'explicit exact packet manifest required')
 m=read(H,'PACKAGE-SHA256.txt',expected);pins=parse(m)
 require('PACKAGE-SHA256.txt' not in pins,'manifest cycle')
 verify_tree(H,pins|{'PACKAGE-SHA256.txt':expected});return pins
def compose(mode,base,expected):
 pins=verify_packet(expected);d=json.loads(read(H,'SOURCE-STAGE-DELTA.json'))
 s=d[mode]
 before=parse(read(H,'BASE-'+mode.upper()+'-SHA256.txt',s['base_ledger_sha256']))
 after=parse(read(H,'PROPOSED-'+mode.upper()+'-SHA256.txt',s['proposed_ledger_sha256']))
 old=verify_tree(root(base),before)
 overlay={n:read(H,'overlay/'+n,pins['overlay/'+n])for n in s['added']+s['changed_stage_only']}
 new=old|overlay
 require({n:sha(b)for n,b in new.items()}==after,'exact overlay source composition mismatch')
 require(sorted(set(new)-set(old))==s['added']and sorted(n for n,b in old.items()if new[n]!=b)==s['changed_stage_only'],'unexpected changed paths')
 require(len(old)==s['base_files'] and len(new)==s['proposed_files']and sum(map(len,new.values()))==s['bytes'],'source counts')
 require(all(new[n]==b for n,b in old.items()if (n.endswith('package.blood')or n=='workspace.blood')and n!='catalog/package.blood'),'unexpected manifest change')
 a=b'Dep{name:"kaspa_header_parser"},';z=a+b'Dep{name:"kaspa_block_validation"},'
 require(old['catalog/package.blood'].count(a)==1 and new['catalog/package.blood']==old['catalog/package.blood'].replace(a,z,1),'catalogue isolation dependency mismatch')
 return old,new,after,s
def main():
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--expected-manifest',required=True);a.add_argument('--base-stage',required=True,type=Path)
 a.add_argument('--variant',required=True,choices=['focused','full-pure','full-native']);a.add_argument('--output',type=Path);x=a.parse_args()
 old,new,after,s=compose(x.variant,x.base_stage,x.expected_manifest)
 if x.output is not None:
  out=Path(os.path.abspath(x.output));parent=root(out.parent);require(parent==out.parent and not os.path.lexists(out),'fresh explicit source directory required')
  for inp in [root(x.base_stage),H]:require(out!=inp and inp not in out.parents and out not in inp.parents,'output overlaps input')
  out.mkdir(mode=0o700,exist_ok=False)
  for n,b in sorted(new.items()):
   p=out.joinpath(*parts(n));p.parent.mkdir(parents=True,exist_ok=True)
   with p.open('xb')as f:f.write(b)
  require(verify_tree(out,after)==new,'materialized source mismatch')
  require(verify_tree(root(x.base_stage),{n:sha(b)for n,b in old.items()})==old,'base changed')
 print(json.dumps({'status':'EXACT_SOURCE_ONLY_CONSOLIDATED_ORDINARY_COLD_OWNER','variant':x.variant,'source_paths':len(new),'source_ledger_sha256':s['proposed_ledger_sha256'],'materialized':x.output is not None,'actual_compiler':False,'actual_runtime':False,'current_authority':False},sort_keys=True))
if __name__=='__main__':main()
