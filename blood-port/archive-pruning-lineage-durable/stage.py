"""Stage exact prior archived authenticated pruning transition and new
metadata-only lineage. No state/joint storage package imported."""
from pathlib import Path
import argparse,hashlib,json,shutil,sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
A=P/'archive-authenticated-pruning-transition'
def sources(write=False):
 for l in (A/'PACKAGE-SHA256.txt').read_text().splitlines():
    h,n=l.split('  ');assert sha(A/n)==h,n
 v=runpy.run_path(str(A/'stage.py'),run_name='prior_transition_source');v['sources'](False)
 files=[A/'PACKAGE-SHA256.txt',A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'VERIFICATION.json',A/'FIXTURES.json',A/'transition.blood',
        P/'archive-pruning-bundle-durable/disk.blood']
 files += [z for z in H.rglob('*')if z.is_file() and z.suffix in ('.blood','.py')]+[H/'FIXTURES.json']
 s=''.join(f'{sha(z)}  {z.relative_to(R)}\n'for z in sorted(set(files)));p=H/'SOURCE-SHA256.txt'
 if write:p.write_text(s)
 else:assert p.read_text()==s,'source pin mismatch'
 print(len(s.splitlines()),'exact new source pins',flush=True)
def stage(root,write=False):
 v=runpy.run_path(str(A/'stage.py'),run_name='prior_transition_stage');v['stage'](root,False)
 w=root/'workspace.blood';m=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 (root/'transition/tests.blood').unlink()
 for n in ('core','app'):shutil.copytree(H/n,root/n);m.append(n)
 w.write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 s=''.join(f'{sha(z)}  {z.relative_to(root)}\n'for z in sorted(root.rglob('*'))if z.is_file());q=H/'STAGED-SHA256.txt'
 if write:q.write_text(s)
 else:assert q.read_text()==s,'stage pin mismatch'
 print(len(s.splitlines()),'exact staged source pins',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage-only',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage_only.mkdir();stage(o.stage_only,o.write_pins)
