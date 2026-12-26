"""Strict two previously verified source graphs; dedup shared exact packages."""
from pathlib import Path
import hashlib,json,shutil,sys,argparse,runpy,re
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
A=P/'archive-smt-witness-loopback';C=P/'tn10-current-pruning-predecessor-contract';L=P/'archive-live-smt-ibd-state-loopback'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def packages(root):
 out={}
 for p in root.rglob('package.blood'):
  m=re.search(r'name\s*:\s*"([^"]+)"',p.read_text());assert m and m[1] not in out;out[m[1]]=p.parent
 return out
def sources(write=False):
 for d in (A,C,L,P/'archive-trusted-witness-loopback',P/'archive-ibd-witness-loopback'):
  for l in (d/'PACKAGE-SHA256.txt').read_text().splitlines():
   h,n=l.split('  ');assert sha(d/n)==h,n
 assert sha(L/'ACTUAL-LIVE-SMT-STATE-IBD.json')=='55fd30c3c52613ab2cdca5b0e55dea471b7abcc4e22fb3d4bbcb3448a84ff580'
 runpy.run_path(str(A/'stage.py'),run_name='prior_archive_sources')['sources'](False)
 runpy.run_path(str(C/'stage.py'),run_name='prior_current_sources')['sources'](False)
 files=[A/'PACKAGE-SHA256.txt',A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'stage.py',A/'transport_anchor.blood',C/'PACKAGE-SHA256.txt',C/'SOURCE-SHA256.txt',C/'STAGED-SHA256.txt',C/'stage.py',L/'PACKAGE-SHA256.txt',L/'ACTUAL-LIVE-SMT-STATE-IBD.json',L/'VERIFICATION.json',
   P/'archive-complete-ibd-loopback/FIXTURES.json',P/'archive-pruning-bundle-loopback/FIXTURES.json',P/'archive-smt-witness-loopback/FIXTURES.json',
   P/'archive-pruning-finality-authority/authority.blood',P/'archive-pruning-finality-authority/source.blood',P/'archive-pruning-finality-authority/source-receipt.json',
   P/'archive-trusted-witness-loopback/PACKAGE-SHA256.txt',P/'archive-ibd-witness-loopback/PACKAGE-SHA256.txt',
   R/'protocol/flows/src/ibd/flow.rs',R/'protocol/flows/src/v10/request_antipast.rs',R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz']
 files += [x for x in H.rglob('*')if x.is_file() and x.suffix in ('.blood','.py')]+[H/'FIXTURES.json']
 s=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));q=H/'SOURCE-SHA256.txt'
 if write:q.write_text(s)
 else:assert q.read_text()==s,'source pin mismatch'
 print('exact source pins',len(s.splitlines()),flush=True)
def stage(root,cur,write=False):
 root.mkdir();cur.mkdir()
 runpy.run_path(str(A/'stage.py'),run_name='prior_archive_stage')['stage'](root,False)
 runpy.run_path(str(C/'stage.py'),run_name='prior_current_stage')['stage'](cur,False)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 for n in ('common','server','client'):members.remove(n);shutil.rmtree(root/n)
 # Exact common package files must agree. Archive stage's extra wire
 # routes remain unchanged. Current proof and import dependencies for
 # configured genesis only added from exact verified current stage.
 a=packages(root);b=packages(cur)
 for name in sorted(set(b)-set(a)):
  n='current-'+b[name].name;dest=root/n;shutil.copytree(b[name],dest)
  for p in dest.glob('*_tests.blood'):p.unlink()
  if (dest/"tests.blood").exists():(dest/"tests.blood").unlink()
  members.append(n)
 for name in set(a)&set(b):
  aa=a[name];bb=b[name]
  for x in aa.glob('*.blood'):
   y=bb/x.name
   if x.name!='package.blood' and y.exists():assert x.read_bytes()==y.read_bytes(),(name,x.name)
 # Keep earlier pure chunk-only codec; configured-genesis proof only needs this, never a writer.
 x=a['kaspa_scalable_pruning_proof_context'];y=b['kaspa_scalable_pruning_proof_context']
 for f in ('archive_projection.blood','archive_snapshot_link.blood'):(x/f).unlink()
 for f in ('mls_gate.blood','state_gate.blood','compact_mls.blood'):shutil.copyfile(y/f,x/f)
 q=x/'package.blood';s=q.read_text().strip();assert s.endswith(']}')
 s=s.replace('caps:[]','caps:[.Fs]',1).replace('Dep{name:"kaspa_peer_pruning_wire_sync"}','Dep{name:"kaspa_peer_pruning_wire_sync",caps:[.Fs]}',1)
 q.write_text(s[:-2]+',Dep{name:"kaspa_genesis_bootstrap"},Dep{name:"kaspa_genesis_wire_pruning_authority",caps:[.Fs]}]}\n')
 # Reuse exact original archive authority and exact header range plan.
 x=root/'archive-authority';x.mkdir();members.append('archive-authority')
 for f in ('authority.blood','source.blood'):shutil.copyfile(P/'archive-pruning-finality-authority'/f,x/f)
 (x/'package.blood').write_text('Package{name:"kaspa_archive_pruning_finality_authority",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_block_work"}]}\n')
 for n,p in [('trusted-common',P/'archive-trusted-witness-loopback/common'),('ordinary-common',P/'archive-ibd-witness-loopback/common')]:
  x=root/n;shutil.copytree(p,x);members.append(n)
  for p in x.glob('*_tests.blood'):p.unlink()
  if n=='trusted-common':
   q=x/'package.blood';s=q.read_text().replace('caps:[]','caps:[.Fs]',1).replace('Dep{name:"kaspa_scalable_pruning_proof_context"}','Dep{name:"kaspa_scalable_pruning_proof_context",caps:[.Fs]}',1);q.write_text(s)
 d=root/'official';d.mkdir();members.append('official')
 for f in ('package.blood','official.blood','pins.blood','tests.blood'):shutil.copyfile(H/f,d/f)
 # Exact prior actual genesis wire fixture used only by native tests.
 text=(P/'current-mls-state-gate/wire_fixture.blood').read_text()
 assert text.startswith('namespace kaspa.scalable_proof\n')
 (d/'genesis_fixture_tests.blood').write_text(text.replace('namespace kaspa.scalable_proof\n','namespace kaspa.archive_official_order\n',1))
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 s=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());q=H/'STAGED-SHA256.txt'
 if write:q.write_text(s)
 else:assert q.read_text()==s,'stage pin mismatch'
 print('exact staged source files',len(s.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--current-stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);stage(o.stage,o.current_stage,o.write_pins)
