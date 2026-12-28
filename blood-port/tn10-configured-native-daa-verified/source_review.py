"""Pure source review and stage composition. No compiler/network/test/runtime."""
from pathlib import Path as P
import argparse,ast,hashlib,json,re
H=P(__file__).resolve().parent;Q=H.parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
GIT=lambda b:hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
OLD='2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab'
IDLE='c4be53773542eef90f8d24625d653e8768dacf98f1d6a614ecac32f5928a1f46'
NEW='38fa77375ddd04838fba647f9938d986eb2f6f848df16ecf5eeef8480fa597ee'
OLD_PROTOCOL='e992ae76cf8fd6f19310bc3605b2f1d8bc9046176659d2f7c06a287a0c1165ee'
NEW_PROTOCOL='a8660ef821ccf91625ca0bb6a0b60bd23fbc03848d86bc4708392ac8d490e93b'
OLD_PACKAGE='ad4a6d9e60f0066bd0fae08523b12c2ed3e410757a65db32ba98c9d75c86cee7'
NEW_PACKAGE='f3b990145795ab391b256da8651e5c20399405d95aabcead2917552917463665'
IDLE_CHANGED={'dual/entry.blood','dual/state.blood','dual/configured_binding.blood','dual/state_tests.blood'}
DAA_CHANGED={'rpc-lab/package.blood','rpc-lab/protocol.blood'}
def pin(p,h=None):
 assert p.is_file() and not p.is_symlink(),p
 b=p.read_bytes()
 if h:assert SHA(b)==h,p
 return b
def ledger(b):
 rows=[l.split('  ',1) for l in b.decode('ascii').splitlines()]
 assert all(re.fullmatch('[0-9a-f]{64}',z)and P(n).as_posix()==n and not P(n).is_absolute() and '..' not in P(n).parts for z,n in rows)
 assert len(rows)==len({n for _,n in rows})
 return {n:h for h,n in rows}
def ledger_bytes(d):return ''.join(f'{z}  {n}\n'for n,z in d.items()).encode()
def static_review(W):
 github=json.loads(pin(H/'GITHUB-FILES.json'))
 head={e['path']:e for e in github['head']};base={e['path']:e for e in github['base_files']}
 aux={e['path']:e for e in github['auxiliary_base_files']}
 assert len(head)==17 and len(base)==13 and set(base)<set(head)
 assert github['compare']['status']=='ahead' and github['compare']['behind_by']==0 and len(github['compare']['files'])==17
 assert set(head)=={e['filename']for e in github['compare']['files']}
 head_bytes={};base_bytes={}
 for root,items,values in [(Q/'head',head,head_bytes),(Q/'base',{**base,**aux},base_bytes)]:
  for n,e in items.items():
   b=pin(root/n,e['sha256']);assert GIT(b)==e['git_sha'];values[n]=b
 assert all(head_bytes[n]!=base_bytes[n] for n in base)
 prior13=json.loads(pin(W/'grok-pr139-691bb-pinfix-independent-review/FILES-13.json'))
 assert {r['path']:(r['git_blob'],r['sha256']) for r in prior13}=={n:(head[n]['git_sha'],head[n]['sha256'])for n in base}
 verified=W/'node-configured-idle-rpc-verified29/package'
 for n,z in ledger(pin(verified/'PACKAGE-SHA256.txt','88053e26e4f403ce1691a89c8e579fec9ca66a815108051af9219e8c78ff17c2')).items():pin(verified/n,z)
 prior=ledger(pin(verified/'BASE-STAGE-SHA256.txt',OLD));idle=ledger(pin(verified/'FINAL-STAGE-SHA256.txt',IDLE))
 assert list(prior)==list(idle) and len(prior)==475 and {n for n in prior if prior[n]!=idle[n]}==IDLE_CHANGED
 assert base_bytes['blood-port/tn10-configured-native-idle-rpc/FINAL-STAGE-SHA256.txt']==ledger_bytes(idle)
 assert base_bytes['blood-port/tn10-configured-native-idle-rpc/overlay/dual/state.blood']==pin(verified/'overlay/dual/state.blood',idle['dual/state.blood'])
 assert b'if field!=1016&&field!=1094{return .Unsupported}' in base_bytes['blood-port/tn10-configured-native-idle-rpc/overlay/dual/state.blood']
 assert idle['rpc-lab/protocol.blood']==OLD_PROTOCOL and idle['rpc-lab/package.blood']==OLD_PACKAGE
 src=W/'configured-rpc-check-dec27-0725/ws';assert {str(p.relative_to(src))for p in src.rglob('*')if p.is_file()}==set(prior)
 old_data={n:pin(src/n,z)for n,z in prior.items()}
 data={n:pin(verified/'overlay'/n,idle[n]) if n in IDLE_CHANGED else b for n,b in old_data.items()}
 assert {n:SHA(b)for n,b in data.items()}==idle
 assert sum(map(len,data.values()))==9175165
 # Derive independently, never execute the submitted script. Exact single added package dependency.
 old_pkg=data['rpc-lab/package.blood']
 assert old_pkg.count(b'Dep {name:"kaspa_txcodec"}]')==1 and b'kaspa_coinbase_reward' not in old_pkg
 new_pkg=old_pkg.replace(b'Dep {name:"kaspa_txcodec"}]',b'Dep {name:"kaspa_txcodec"},Dep {name:"kaspa_coinbase_reward"}]')
 assert SHA(new_pkg)==NEW_PACKAGE and new_pkg==pin(H/'overlay/rpc-lab/package.blood',NEW_PACKAGE)==head_bytes['blood-port/tn10-daa-configured-stage/rpc-lab-package.blood']
 new_proto=pin(H/'overlay/rpc-lab/protocol.blood',NEW_PROTOCOL)
 assert new_proto==head_bytes['blood-port/node-grpc-readonly-loopback/app/protocol.blood']
 data['rpc-lab/package.blood']=new_pkg;data['rpc-lab/protocol.blood']=new_proto
 new={n:SHA(b)for n,b in data.items()}
 assert {n for n in idle if idle[n]!=new[n]}==DAA_CHANGED
 assert ledger_bytes(new)==pin(H/'SUCCESSOR-STAGE-SHA256.txt',NEW)==head_bytes['blood-port/tn10-daa-configured-stage/SUCCESSOR-STAGE-SHA256.txt']
 assert b'name: "kaspa_coinbase_reward"' in data['coinbase/package.blood']
 # Existing clean checkout provenance remains pinned to OLD canonical files.
 hist=base_bytes['blood-port/tn10-native-loopback-node/verify_integration.py'].decode()
 call=[l for l in hist.splitlines() if "write_package(rl/'package.blood'" in l]
 assert len(call)==1 and 'kaspa_txcodec' in call[0] and 'kaspa_coinbase_reward' not in call[0]
 assert f'{OLD_PROTOCOL}  rpc-lab/protocol.blood' in base_bytes['blood-port/tn10-native-loopback-node/STAGED-SHA256.txt'].decode()
 assert f'{OLD_PACKAGE}  rpc-lab/package.blood' in base_bytes['blood-port/tn10-native-loopback-node/STAGED-SHA256.txt'].decode()
 consumers=[]
 for rel in ['tn10-native-loopback-node/SOURCE-SHA256.txt','node-genesis-dual-service/SOURCE-SHA256.txt',
             'node-p2p-rpc-checkpoint-loopback/SOURCE-SHA256.txt','receipt-qualified-index-rpc/RPC-SOURCE-SHA256.txt']:
  full='blood-port/'+rel; p=P(full)
  for line in base_bytes[full].decode().splitlines():
   digest,target=line.split('  ',1)
   # Receipt-qualified manifest is explicitly Blood-port relative; others
   # ordinary package-relative.
   anchor=(Q/'base'/'blood-port') if p.name=='RPC-SOURCE-SHA256.txt' else (Q/'base'/p.parent)
   normalized=(anchor/target).resolve().relative_to((Q/'base').resolve()).as_posix()
   if normalized in head and head[normalized]['sha256']!=digest:
    assert base[normalized]['sha256']==digest
    consumers.append(dict(consumer=full,dependency=normalized,old_sha256=digest,new_sha256=head[normalized]['sha256']))
 assert len(consumers)==6
 # Grok's composition script read-only by default; optional --write edits
 # only its own returned files and is NOT invoked. Not a source materializer.
 script=head_bytes['blood-port/tn10-daa-configured-stage/derive_stage.py'];tree=ast.parse(script)
 imports=[a.name for x in ast.walk(tree) if isinstance(x,(ast.Import,ast.ImportFrom)) for a in x.names]
 assert imports==['hashlib','sys','Path']
 assert script.count(b'.write_bytes(')==2 and b'if "--write" in sys.argv:' in script
 assert b'BASE = PORT / "tn10-configured-native-idle-rpc" / "FINAL-STAGE-SHA256.txt"' in script
 assert b'if same != 473 or changed != ["rpc-lab/package.blood", "rpc-lab/protocol.blood"]:' in script
 # Existing literal extraction is unchanged, but the whole-file pin breaks.
 stage=pin(W/'node-wave8-6a08c87/blood-port/receipt-qualified-index-rpc/stage.py')
 assert b"pinned(root,'RPC-SOURCE-SHA256.txt')" in stage
 for lit in ('Block is unadmitted archive evidence; authenticated context missing','No authenticated local block'):
  pat=f'make_error("{lit}")'.encode();assert data['rpc-lab/protocol.blood'].count(pat)==old_data['rpc-lab/protocol.blood'].count(pat)==1
 receipt=json.loads(pin(verified/'VERIFICATION.json','3b3c4066ff472fe23cdd21fa885c57fafb04119147b9bff37e22e0f3fd2388e5'))
 assert receipt['stage_manifest_sha256']==IDLE and receipt['stage_files']==475 and receipt['configured_full_regression_passed']
 assert receipt['configured_listener_sanitized_receipt']['exact_total_rpc_replies']==65
 assert receipt['configured_listener_sanitized_receipt']['prepeer_groups']['subsequent_active_runs']==2
 assert not receipt['current_admission'] and not receipt['active_current_utxo']
 return dict(status='STATIC_SOURCE_REVIEW_PASSED_RUNTIME_UNRUN',candidate=github['candidate'],base=github['base'],
  git_head_exact_blobs=17,prior_verified_edits_unchanged=13,new_files=4,source_files=475,idle_unchanged_source_files=473,
  original_stage_ledger_sha256=OLD,idle_stage_ledger_sha256=IDLE,successor_ledger_sha256=NEW,
  expected_source_bytes=sum(map(len,data.values())),idle_overlay_changes=sorted(IDLE_CHANGED),daa_overlay_changes=sorted(DAA_CHANGED),
  old_package_sha256=OLD_PACKAGE,new_package_sha256=NEW_PACKAGE,old_protocol_sha256=OLD_PROTOCOL,new_protocol_sha256=NEW_PROTOCOL,
  existing_coinbase_package_sha256=SHA(data['coinbase/package.blood']),derive_script_sha256=SHA(script),
  derive_not_executed=True,whole_old_configured_generator_unchanged=True,old_generator_missing_coinbase_dependency=True,
  original_clean_reader_pin_mismatches=consumers,receipt_qualified_refusal_literals_unchanged=True,merge_as_is_safe=False,
  prior_idle_native_receipt_sha256=SHA(pin(verified/'VERIFICATION.json')),prior_idle_baseline_runs=5,prior_idle_added_runs=2,
  actual_compiler_or_runtime=False,current_adoption=False,public_network=False),data
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('workspace',type=P);args=a.parse_args()
 first,_=static_review(args.workspace.resolve());print(json.dumps(first,sort_keys=True,indent=2))
