"""Compose frozen previous p602 source and exact prior MLS comparison
subsection in the existing staged scalable namespace."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
A=P/'archive-p602-proof-state-loopback'
def sources(write=False):
 for l in (A/'PACKAGE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(A/n)==h,n
 v=runpy.run_path(str(A/'stage.py'),run_name='prior_p602_source');v['sources'](False)
 files=[A/'PACKAGE-SHA256.txt',A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'ACTUAL-P602-BUNDLE.json',A/'VERIFICATION.json',P/'archive-smt-multipoint-stream/ACTUAL-MULTIPOINT-SMT.json',P/'archive-smt-multipoint-stream/PACKAGE-SHA256.txt',
  P/'archive-pruning-finality-authority/authority.blood',P/'archive-pruning-finality-authority/source.blood',P/'archive-pruning-finality-authority/source-receipt.json',
  P/'archive-wire-scaled-proof-geometry/generate.py',P/'archive-wire-scaled-proof-geometry/source-receipt.json',P/'current-mls-state-gate/mls_gate.blood',
  P/'archive-continuous-pruning-replay/source-receipt.json',P/'archive-continuous-pruning-replay/verification.log',P/'archive-continuous-pruning-full/source-receipt.json']
 files += [z for z in H.glob('*')if z.is_file() and z.suffix in ('.blood','.py')]+[H/'FIXTURES.json']
 s=''.join(f'{sha(z)}  {z.relative_to(R)}\n'for z in sorted(set(files)));p=H/'SOURCE-SHA256.txt'
 if write:p.write_text(s)
 else:assert p.read_text()==s,'source pin mismatch'
 print(len(s.splitlines()),'exact new source pins',flush=True)
def stage(root,write=False):
 v=runpy.run_path(str(A/'stage.py'),run_name='prior_p602_stage');v['stage'](root,False)
 w=root/'workspace.blood';m=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 for n in ('client','server'):m.remove(n);shutil.rmtree(root/n)
 (root/'common').rename(root/'p602');m[m.index('common')]='p602'
 (root/'p602/tests.blood').unlink()
 # Existing staged archive_projection has GateError and row_by_id;
 # add exact old MLS comparator types/shared archive-only functions only.
 x=(P/'current-mls-state-gate/mls_gate.blood').read_text()
 assert sha(P/'current-mls-state-gate/mls_gate.blood')=='357cdf0230866d55455cf658cbfb818ff359d6b2f763c24072676b12845b2fc3'
 types=x[x.index('@derive(Copy,Eq) pub enum MlsReason'):x.index('pub struct WireGeometry')]
 common=x[x.index('priv fn basic_same('):x.index('priv fn raw_consistent(')]
 math=x[x.index('priv fn simple('):x.index('priv fn relay_period(')]
 (root/'adapter/archive_mls.blood').write_text('namespace kaspa.scalable_proof\n'+types+common+math)
 a=P/'archive-pruning-finality-authority';aout=root/'archive-authority';aout.mkdir();m.append('archive-authority')
 for n in ('header.blood','hash.blood','parse.blood'):
  assert (a/n).read_bytes()==(root/'ibd/deps/block-transport/deps/peer-header/deps/header-parser'/n).read_bytes()
 assert (a/'work.blood').read_bytes()==(root/'work/work.blood').read_bytes()
 for n in ('authority.blood','source.blood'):shutil.copyfile(a/n,aout/n)
 (aout/'package.blood').write_text('Package{name:"kaspa_archive_pruning_finality_authority",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_block_work"}]}\n')
 d=root/'transition';d.mkdir();m.append('transition')
 for n in ('package.blood','transition.blood','pins.blood','tests.blood'):shutil.copyfile(H/n,d/n)
 w.write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 s=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());q=H/'STAGED-SHA256.txt'
 if write:q.write_text(s)
 else:assert q.read_text()==s,'staged source mismatch'
 print(len(s.splitlines()),'exact staged source pins',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage-only',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage_only.mkdir();stage(o.stage_only,o.write_pins)
