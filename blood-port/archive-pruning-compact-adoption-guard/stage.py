"""Strict additive guard staging; no mutations of pinned prior source."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
A=P/'archive-authenticated-pruning-transition';L=P/'archive-pruning-lineage-durable';Q=P/'pruning-proof-rust-reference-differential'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sources(write=False):
 for d,manifest in ((A,"PACKAGE-SHA256.txt"),(L,"PACKAGE-SHA256.txt"),(Q,"SOURCE-SHA256.txt")):
  for l in (d/manifest).read_text().splitlines():
   h,n=l.split('  ');assert sha(d/n)==h,n
 v=runpy.run_path(str(A/'stage.py'),run_name='prior_transition_source');v['sources'](False)
 verify_oracle()
 files=[A/'PACKAGE-SHA256.txt',A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'VERIFICATION.json',A/'FIXTURES.json',A/'transition.blood',
        L/'PACKAGE-SHA256.txt',L/'VERIFICATION.json',L/'core/lineage.blood',
        Q/'SOURCE-SHA256.txt',Q/'compact_mls.blood',Q/'VERIFICATION.json']
 files += [z for z in H.rglob('*')if z.is_file() and z.suffix in ('.blood','.py')]+[H/'ORACLE.json']
 s=''.join(f'{sha(z)}  {z.relative_to(R)}\n'for z in sorted(set(files)));p=H/'SOURCE-SHA256.txt'
 if write:p.write_text(s)
 else:assert p.read_text()==s,'source pin mismatch'
 print(len(s.splitlines()),'exact new source pins',flush=True)
def verify_oracle():
 assert sha(Q/'compact_mls.blood')=='d0828261ffdfca8197d31fecd5aee8c4cb74a4e7c87db3f00af2d53c7f3faf46'
 o=json.load(open(H/'ORACLE.json'));r=json.load(open(Q/'VERIFICATION.json'))
 assert sha(Q/'VERIFICATION.json')==o['compiled_original_report_sha256']
 assert r['output_comparison_sha256']==o['compiled_original_comparison_sha256']=='e432c9fbcf05570a39060206c569ee8ce8a248da3b6c0c206bfa1910013cf1e1'
 assert r['source']==o['canonical_source_sha256']
 selected=[x for x in r['comparisons'] if (x['defender'],x['challenger']) in [(1,2),(2,1),(1,1),(2,2)]]
 assert len(selected)==4 and selected==o['comparisons']
 assert [r['descriptors'][i]['point'] for i in (1,2)]==[402,602]
 f=json.load(open(A/'FIXTURES.json'))
 assert f['comparison']==o['local_full_projection_comparison'] and f['pins']['transition']==o['local_full_projection_transition']
def stage(root,write=False):
 v=runpy.run_path(str(A/'stage.py'),run_name='prior_transition_stage');v['stage'](root,False)
 w=root/'workspace.blood';m=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 (root/'transition/tests.blood').unlink()
 assert sha(Q/'compact_mls.blood')=='d0828261ffdfca8197d31fecd5aee8c4cb74a4e7c87db3f00af2d53c7f3faf46'
 shutil.copyfile(Q/'compact_mls.blood',root/'adapter/compact_mls.blood')
 d=root/'guard';d.mkdir();m.append('guard')
 for f in ('guard.blood','pins.blood','tests.blood','package.blood'):shutil.copyfile(H/f,d/f)
 w.write_text('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n')
 s=''.join(f'{sha(z)}  {z.relative_to(root)}\n'for z in sorted(root.rglob('*'))if z.is_file());q=H/'STAGED-SHA256.txt'
 if write:q.write_text(s)
 else:assert q.read_text()==s,'stage pin mismatch'
 print(len(s.splitlines()),'exact staged source pins',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage-only',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage_only.mkdir();stage(o.stage_only,o.write_pins)
