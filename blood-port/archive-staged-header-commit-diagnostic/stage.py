"""Stage frozen exact original-order module plus independent ledger package."""
from pathlib import Path
import hashlib,json,runpy,shutil,sys,re,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
A=P/'archive-official-order-ibd-preparation';D=P/'post-pruning-header-rust-differential';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def sources(write=False):
 for l in (A/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=l.split('  ');assert sha(A/n)==h,n
 assert sha(D/'VERIFICATION.json')=='d29236b80ab9774b4177b1fdbb36ea4576b7098176684abea6ebacad0c303678'
 runpy.run_path(str(A/'stage.py'),run_name='previous_sources')['sources'](False)
 files=[A/'PACKAGE-SHA256.txt',A/'SOURCE-SHA256.txt',A/'STAGED-SHA256.txt',A/'FIXTURES.json',A/'VERIFICATION.json',A/'official.blood',A/'tests.blood',A/'generate.py',A/'stage.py',D/'VERIFICATION.json',P/'archive-trusted-witness-loopback/FIXTURES.json',P/'archive-pruning-finality-authority/authority.blood',P/'archive-context-windows/windows.blood',P/'current-mls-state-gate/wire_fixture.blood',R/'consensus/src/pipeline/header_processor/processor.rs',R/'consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs',R/'consensus/src/pipeline/header_processor/pre_pow_validation.rs',R/'consensus/src/pipeline/header_processor/post_pow_validation.rs',R/'consensus/src/processes/ghostdag/ordering.rs',R/'consensus/src/processes/pruning_proof/apply.rs',R/'consensus/src/consensus/mod.rs',R/'consensus/src/processes/pruning.rs',R/'protocol/flows/src/ibd/flow.rs',R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz']
 files += [x for x in H.glob('*')if x.is_file() and x.suffix in ('.blood','.py')]+[H/'FIXTURES.json']
 text=''.join(f'{sha(x)}  {x.relative_to(R)}\n'for x in sorted(set(files)));q=H/'SOURCE-SHA256.txt'
 if write:q.write_text(text)
 else:assert q.read_text()==text
 print('source pins',len(text.splitlines()))
def stage(root,cur,write=False):
 runpy.run_path(str(A/'stage.py'),run_name='previous_stage')['stage'](root,cur,False)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);x=root/'staged';x.mkdir();members.append('staged')
 for f in ('package.blood','ledger.blood','pins.blood','tests.blood'):shutil.copyfile(H/f,x/f)
 # Previously actual local configured TN10 genesis fixture used solely
 # for constructing the prior phase machine, not archival comparison.
 t=(P/'current-mls-state-gate/wire_fixture.blood').read_text();assert t.startswith('namespace kaspa.scalable_proof\n');(x/'genesis_fixture_tests.blood').write_text(t.replace('namespace kaspa.scalable_proof\n','namespace kaspa.archive_staged_headers\n',1))
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 q=H/'STAGED-SHA256.txt';lines=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file())
 if write:q.write_text(lines)
 else:assert q.read_text()==lines
 print('staged exact files',len(lines.splitlines()))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--current-stage',type=Path,required=True);p.add_argument('--write-pins',action='store_true');a=p.parse_args();sources(a.write_pins);stage(a.stage,a.current_stage,a.write_pins)
