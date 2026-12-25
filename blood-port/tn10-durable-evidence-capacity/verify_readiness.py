#!/usr/bin/env python3
"""Same final migrated78 durable state, latest combined running-node+
authenticated-readiness stack compiled with exact capacity overlay.
Read-only actual state report; independent scope/hash expectation.
"""
import argparse,hashlib,json,subprocess,shutil,stat
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).digest();hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little')
a=argparse.ArgumentParser();a.add_argument('binary',type=Path);a.add_argument('base_runtime',type=Path);a.add_argument('workspace',type=Path);z=a.parse_args();out=z.workspace.resolve();out.mkdir(parents=True,exist_ok=False)
base=json.loads((z.base_runtime/'verification.json').read_text());oracle=json.loads((H/'oracle.json').read_text());final=oracle['generations'][-1]
assert base['final']['generation']==final['generation']and base['final']['catalog']==final['catalog']and base['original_unchanged']
# SIGKILL may have landed on any of the bounded fresh copies. Select only
# the actual exact final generation/checksum file set.
for q in z.base_runtime.iterdir():
    if not q.is_dir()or not (q/'node-sync-active').is_file():continue
    if (q/'node-sync-active').read_bytes()[8:40].hex()==final['generation']:src=q;break
else:raise AssertionError('native final78 store absent')
original={f.name:sha(f.read_bytes()).hex()for f in src.glob('node-*')if stat.S_ISREG(f.lstat().st_mode)};assert original==base['files']
for n in original:shutil.copyfile(src/n,out/n)
roster=out/'roster';shutil.copyfile(z.base_runtime/'expanded32.roster',roster);assert sha(roster.read_bytes()).hex()==oracle['source_roster']['sha256']
# Recompute the latest review pin from independent preceding local proof
# and original target fields, plus expanded *independent* event oracle.
prior=json.loads((P/'tn10-current-checkpoint-import-gate/oracle.json').read_text());l=prior['local'];c=prior['current'][1].copy()
c.update(generation=final['generation'],catalogue=final['catalog'],evidence_count=final['candidate_count'],input_refs=final['input_refs'],body_isolated=True)
new=sha(b'KBCIP001'+hx(l['review_pin'])+b''.join(hx(c[k])for k in ['source_pin','generation','catalogue','checkpoint_pin','target','declared_pruning','declared_accepted_past_root','declared_sequence'])+
    b''.join(le(c[k])for k in ['row','visible_count','evidence_count','staged','high_water','input_refs'])+bytes([1])+le(len(c['missing_authenticated_direct']))+
    b''.join(hx(x)for x in c['missing_authenticated_direct'])+bytes([1,1,0,0,0,0,0,0,0,0,0])).hex()
args=[str(z.binary.resolve()),'--offline-acquire',str(out/'node'),str(roster),oracle['source_roster']['sha256'],'state-readiness',c['source_pin']]
def tree():return {f.name:sha(f.read_bytes()).hex()for f in out.glob('node-*')if f.is_file()}
r=subprocess.run(args,capture_output=True,text=True,timeout=420);assert r.returncode==0,(r.returncode,r.stdout,r.stderr);v=json.loads(r.stdout);assert tree()==original
assert v['event']=='state-readiness' and not v['currentImportAllowed']and not v['activeStateWriteAllowed']
assert v['native']['cleanShutdown']and v['native']['progress']['generationDigest']==final['generation']and v['native']['progress']['isolatedBodies']==32
assert v['localGenesis']['localGenesisReviewPin']==l['review_pin']and v['localGenesis']['rowCount']==0 and not v['localGenesis']['writeAllowed']
x=v['current'];assert x['reviewPin']==new and x['generation']==c['generation']and x['catalogue']==c['catalogue']and x['sourcePin']==c['source_pin']and x['checkpointPin']==c['checkpoint_pin']
assert x['target']==c['target']and x['declaredPruningPoint']==c['declared_pruning']and x['declaredAcceptedPastRoot']==c['declared_accepted_past_root']and x['declaredSequence']==c['declared_sequence']
assert x['visibleCount']==32 and x['evidenceCount']==78 and x['inputReferences']==321 and x['bodyIsolated'] and x['missingAuthenticatedDirect']==c['missing_authenticated_direct']
assert x['fullWindowRefusal']=='MissingCurrentPredecessorAuthority'and x['pruningHistoryRefusal']=='MissingPoint'and x['persistenceRefusal']=='UnadoptedPruning'and x['emptyAcceptedPastRejected']
assert not any(x[k]for k in ['processingPruningAuthenticated','predecessorAuthenticated','activationAuthenticated','daaAuthenticated','medianAuthenticated','acceptedPastAuthenticated','pruningStateAuthenticated','currentImportAllowed','activeStateWriteAllowed'])
assert not 'BoundBody'in x['writeBarriers'] and 'RootAuthenticatedAcceptedPastUtxos'in x['writeBarriers'] and 'DurableCurrentTn10Authority'in x['writeBarriers']
assert {f.name:sha(f.read_bytes()).hex()for f in src.glob('node-*')if f.is_file()}==original
receipt=dict(scope='Latest unified native state-readiness plus tested seven-file capacity overlay. Actual final78 durable evidence, read-only, original/current copies byte-identical.',binary_sha256=sha(z.binary.read_bytes()).hex(),base_runtime_sha256=sha((z.base_runtime/'verification.json').read_bytes()).hex(),oracle_sha256=sha((H/'oracle.json').read_bytes()).hex(),expected_current_review_pin=new,unchanged_file_count=len(original),full_report=v)
(out/'verification.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print('Actual latest integrated native final78 state-readiness: review',new, len(original),'files unchanged; no current import, missing predecessor/pruning proof/state.',flush=True)
