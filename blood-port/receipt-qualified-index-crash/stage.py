"""Reuse the exact staged source from prior owner. Fault hooks are lab-only."""
import argparse,hashlib,pathlib as P,runpy
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b)
def stage(root,accepted,join,partition,prior,d,lab=True):
 for line in (H/'PRIOR-SHA256.txt').read_text().splitlines():
  pin,name=line.split('  ');assert sha(prior/name)==pin,name
 runpy.run_path(str(prior/'stage.py'),run_name='prior_index')['stage'](root,accepted,join,partition,d)
 p=d/'index/active.blood';p.write_text(p.read_text()+'\n'+(H/'owner-reconcile.blood.fragment').read_text())
 if not lab:return
 # The original append/checkpoint routines are still called. The pauses are
 # precisely AFTER stable I/O returns, lab cwd only.
 p=d/'journal/disk.blood';s=p.read_text()+'\n'+(H/'lab-barrier.blood.fragment').read_text()
 s=once(s,'            done = done+width','''            done = done+width
            if at+width==1024&&done<staged.frame.len(){lab_barrier(b"partial")}
            if done==staged.frame.len(){lab_barrier(b"complete")}''')
 s=once(s,'    if !write_stable(wal_path,wal_header(current.snapshot))','    lab_barrier(b"rollover")\n    if !write_stable(wal_path,wal_header(current.snapshot))')
 p.write_text(s)
 p=d/'index/package.blood';s=p.read_text();s=once(s,'    caps:[.Fs]','    caps:[.Fs,.Env,.Stdio]');p.write_text(s)
 (d/'index/crash_driver.blood').write_text((H/'driver.blood.entry').read_text())
 # Prior test-mode staging imports standalone generated test fixtures under
 # ordinary names. Rename only those test-only sources for native build.
 for pkg,names in {'budget':['legacy','vectors'],'exec':['legacy','vectors'],'guard':['vectors'],'headerbound':['join_vectors','vectors'],'lane':['legacy','vectors']}.items():
  for n in names:
   p=d/pkg/(n+'.blood');p.rename(p.with_name(n+'_tests.blood'))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path);p.add_argument('--blood-port',type=P.Path,required=True);p.add_argument('--accepted',type=P.Path,required=True);p.add_argument('--join',type=P.Path,required=True);p.add_argument('--partition',type=P.Path,required=True);p.add_argument('--prior',type=P.Path,required=True);p.add_argument('--owner-only',action='store_true');a=p.parse_args();stage(a.blood_port.resolve(),a.accepted.resolve(),a.join.resolve(),a.partition.resolve(),a.prior.resolve(),a.dest.resolve(),not a.owner_only)
