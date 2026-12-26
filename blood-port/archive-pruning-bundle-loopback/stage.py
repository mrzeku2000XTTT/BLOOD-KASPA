#!/usr/bin/env python3
"""Stage exact prior trusted, proof, and read-only UTXO modules; no prior source edits."""
from pathlib import Path
import hashlib,json,os,sys,shutil,runpy,argparse
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;sys.dont_write_bytecode=True
TRUST=P/'archive-trusted-witness-loopback';COMPACT=P/'archive-compact-pruning-proof-wire';MLS=P/'current-mls-state-gate';WIRE=P/'peer-pruning-wire-sync/core/wire.blood'
sha=lambda b:hashlib.sha256(b).hexdigest()
def sources(write=False):
 for line in (TRUST/'PACKAGE-SHA256.txt').read_text().splitlines():
  h,rel=line.split('  ');assert sha((TRUST/rel).read_bytes())==h,rel
 v=runpy.run_path(str(TRUST/'verify.py'),run_name='prior_trusted_verifier');v['sources'](False)
 files=[TRUST/'PACKAGE-SHA256.txt',TRUST/'SOURCE-SHA256.txt',TRUST/'STAGED-SHA256.txt',TRUST/'ACTUAL-TRUSTED.json',TRUST/'verify.py',COMPACT/'compact.blood',COMPACT/'generate.py',COMPACT/'source-receipt.json',COMPACT/'verification.log',MLS/'mls_gate.blood',WIRE,P/'archive-pruning-checkpoint-lifecycle/generate.py',P/'archive-pruning-checkpoint-lifecycle/source-receipt.json',P/'archive-pruning-startup-plan/generate.py',P/'archive-pruning-startup-plan/source-receipt.json',P/'archive-pruning-body-authority/generate.py',P/'archive-pruning-body-authority/source-receipt.json',P/'pruning-utxo-import/chunk.blood',P/'storage-codec/key.blood',P/'storage-codec/package.blood',P/'utxo-state/state.blood',P/'utxo-state/package.blood',P/'utxo-commitment/commitment.blood',P/'utxo-commitment/package.blood',U/'protocol/flows/src/v10/request_pp_proof.rs',U/'protocol/flows/src/v10/request_pruning_point_utxo_set.rs']
 assert sha((COMPACT/'compact.blood').read_bytes())=='af7842c9cb447130a39225341ed0cccabea2da441bdc53dd39ca2233f1827dfd'
 assert sha(WIRE.read_bytes())=='59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc'
 s=''.join(f'{sha(p.read_bytes())}  {p.relative_to(U)}\n' for p in sorted(set(files)));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(s)
 else:assert f.read_text()==s,'source pin mismatch'
 print(len(s.splitlines()),'exact new source pins plus verified prior trusted/official runtime manifests',flush=True)
def stage(root,write=False):
 v=runpy.run_path(str(TRUST/'verify.py'),run_name='frozen_trusted_stage');v['stage'](root,False)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 for n in ('server','client'):members.remove(n);shutil.rmtree(root/n)
 (root/'common').rename(root/'trusted-common');members[members.index('common')]='trusted-common'
 # Separate, read-only state/commitment + exact chunk/key (no importer/persistence).
 def pkg(name,files,manifest=None):
  dst=root/name;dst.mkdir();members.append(name)
  for p in files:shutil.copyfile(p,dst/p.name)
  if manifest is not None:(dst/'package.blood').write_text(manifest+'\n')
 pkg('utxo-state',[P/'utxo-state'/n for n in ('state.blood','package.blood')])
 pkg('utxo-commitment',[P/'utxo-commitment'/n for n in ('commitment.blood','package.blood')])
 pkg('utxo-key',[P/'storage-codec'/n for n in ('key.blood','package.blood')])
 pkg('utxo-chunk',[P/'pruning-utxo-import/chunk.blood'],'Package{name:"kaspa_pruning_utxo_import",src:".",caps:[],deps:[Dep{name:"kaspa_utxo_state"}]}')
 # Prior exact 251/current and previous tested 255-level archived observer
 # projection (only proof + UTXO suffix; no SMT or importer/persistence).
 wire=WIRE.read_text();start='// Snapshot stream of actual protobuf UTXO rows.';end='pub fn utxo_import_allowed(r:UtxoReview)->bool{false}'
 assert wire.count(start)==wire.count(end)==1
 prefix=wire[:wire.index(start)];suffix=wire[wire.index(start):wire.index(end)+len(end)]+'\n';current=prefix+suffix
 dep='deps:[Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_peer_message_stream"},Dep{name:"kaspa_pruning_utxo_import"},Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_utxo_commitment"}]'
 for n,ns,src in [('current-observer','kaspa_peer_pruning_wire_sync',current),('archive-observer','kaspa_archive_proof_wire_observers',current.replace('namespace kaspa.pruningwire','namespace kaspa.archive_pruningwire').replace('LEVELS:u64=251','LEVELS:u64=255'))]:
  pkg(n,[],f'Package{{name:"{ns}",src:".",caps:[],{dep}}}');(root/n/'wire.blood').write_text(src)
 # Exact archive-only projection function/enum from frozen MLS module,
 # exclude unrelated current/defender/snapshot gate dependencies.
 mls=(MLS/'mls_gate.blood').read_text();gate=next(x for x in mls.splitlines() if x.startswith('@derive(Copy,Eq) pub enum GateError'))
 projection=mls[mls.index('// Archive-only bridge for previously decoded genuine original canonical'):]
 row=mls[mls.index('priv fn row_by_id('):mls.index('priv fn basic_same(')]
 (root/'adapter/archive_projection.blood').write_text('namespace kaspa.scalable_proof\n'+gate+'\n'+row+projection)
 # Exact producer/strict receiver prefix; omit unrelated p602 snapshot bridge.
 cc=(COMPACT/'compact.blood').read_text();marker='// Existing actual point602 snapshot was verified';assert cc.count(marker)==1
 (root/'adapter/compact.blood').write_text(cc.split(marker,1)[0])
 m=root/'adapter/package.blood';old=m.read_text().strip();assert old.endswith(']}')
 m.write_text(old[:-2]+',Dep{name:"kaspa_peer_pruning_wire_sync"},Dep{name:"kaspa_archive_proof_wire_observers"},Dep{name:"kaspa_peer_message_stream"}]}\n')
 for n in ('common','server','client'):shutil.copytree(D/n,root/n);members.append(n)
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 text=''.join(f'{sha(p.read_bytes())}  {p.relative_to(root)}\n' for p in sorted(root.rglob('*')) if p.is_file());f=D/'STAGED-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text,'staged source mismatch'
 print(len(text.splitlines()),'exact staged file pins',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage-only',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);o.stage_only.mkdir();stage(o.stage_only,o.write_pins)
