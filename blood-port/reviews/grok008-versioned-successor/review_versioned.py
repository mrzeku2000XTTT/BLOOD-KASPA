"""Independent source-only review of exact Grok versioned PR139 head.
No contributor scripts, compiler, node, database or network invoked.
"""
import argparse,ast,hashlib,json,re
from pathlib import Path as P
H=P(__file__).resolve().parent;Q=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
git=lambda b:hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()
def pin(p,h=None):
 assert p.is_file() and not p.is_symlink(),p
 b=p.read_bytes()
 if h:assert sha(b)==h,p
 return b
def verify_package(p,h):
 b=pin(p/'PACKAGE-SHA256.txt',h)
 for line in b.decode().splitlines():
  z,n=line.split('  ',1);pin(p/n,z)
def review(W):
 info=json.loads(pin(H/'GITHUB-FILES.json'))
 c=info['actual_compare'];assert c['status']=='ahead' and c['behind_by']==0 and c['ahead_by']==6
 assert c['base_commit']['sha']==c['merge_base_commit']['sha']==info['base']
 assert len(c['files'])==12 and all(f['status']=='added' and f['deletions']==0 for f in c['files'])
 files={r['path']:r for r in info['files']};assert len(files)==25
 added={p for p,x in files.items()if x['newly_added']}
 restored=set(files)-added
 assert len(added)==12 and len(restored)==13 and added=={f['filename']for f in c['files']}
 head={p:pin(Q/'head'/p,x['sha256'])for p,x in files.items()}
 assert all(git(b)==files[p]['git_sha'] for p,b in head.items())
 prior_review=W/'grok-pr139-622b6-configured-source-review35/package'
 prior_head=prior_review.parent/'head';prior_base=prior_review.parent/'base'
 verify_package(prior_review,'225dce8682fa56deb1c191a5e2364ac73857e3444cc353ec8a84dfd31e38ffed')
 earlier=json.loads(pin(prior_review/'GITHUB-FILES.json'))
 old={r['path']:r for r in earlier['base_files']};assert restored==set(old)
 assert all(files[p]['git_sha']==old[p]['git_sha'] and head[p]==pin(prior_base/p,old[p]['sha256']) for p in restored)
 new_to_tested={
 'app/entry.blood':'node-grpc-readonly-loopback/app/entry.blood',
 'app/package.blood':'node-grpc-readonly-loopback/app/package.blood',
 'app/protocol.blood':'node-grpc-readonly-loopback/app/protocol.blood',
 'app/protocol_tests.blood':'node-grpc-readonly-loopback/app/protocol_tests.blood',
 'parity/parity_tests.blood':'node-rpc-genesis-parity/app/parity_tests.blood'}
 S='blood-port/tn10-daa-rpc-successor/';C='blood-port/tn10-daa-configured-stage/'
 prior_verified=W/'grok-pr139-691bb-native-verified02/package'
 verify_package(prior_verified,'1a69e41af97f0078599bfa4444215f8abdee24b73873737b5fcd388d21610484')
 prev13={r['path']:r for r in json.loads(pin(prior_verified/'FILES-13.json'))}
 for p,n in new_to_tested.items():
  target='blood-port/'+n
  assert head[S+p]==pin(prior_head/target,prev13[target]['sha256']) and git(head[S+p])==prev13[target]['git_blob']
 assert 'a8660ef821ccf91625ca0bb6a0b60bd23fbc03848d86bc4708392ac8d490e93b'==sha(head[S+'app/protocol.blood'])
 actual=W/'grok-pr139-configured-native-verified37/package'
 verify_package(actual,'867bcfbb23f7294ffaa1a7c70ce40b8243e7cdb1caf3988118f6bb0abb63b023')
 v=json.loads(pin(actual/'VERIFICATION.json','950415aa0227b5098f09205fc0807c5788cba171c949cf21e73200f3b8d25907'))
 assert v['all_gates_passed'] and v['private_stage_unchanged'] and v['original_fixture_unchanged'] and v['binary_unchanged']
 assert not v['public_network'] and not v['current_adoption'] and not v['active_current_utxo']
 assert v['stage_files']==475 and v['unchanged_from_idle']==473 and v['stage_bytes']==9178497
 assert head[S+'app/protocol.blood']==pin(actual/'overlay/rpc-lab/protocol.blood')
 assert head[C+'rpc-lab-package.blood']==pin(actual/'overlay/rpc-lab/package.blood')
 assert head[C+'SUCCESSOR-STAGE-SHA256.txt']==pin(actual/'SUCCESSOR-STAGE-SHA256.txt',v['stage_manifest_sha256'])
 # Exact whole stage composition from retained PR140 frozen idle ledger.
 idle=W/'node-configured-idle-rpc-verified29/package'
 verify_package(idle,'88053e26e4f403ce1691a89c8e579fec9ca66a815108051af9219e8c78ff17c2')
 before=pin(idle/'FINAL-STAGE-SHA256.txt',v['prior_idle_manifest_sha256'])
 pairs=[x.split('  ',1)for x in before.decode().splitlines()]
 assert len(pairs)==len({n for z,n in pairs})==475
 new=[]
 for z,n in pairs:
  if n=='rpc-lab/package.blood':z=sha(head[C+'rpc-lab-package.blood'])
  if n=='rpc-lab/protocol.blood':z=sha(head[S+'app/protocol.blood'])
  new.append((z,n))
 assert sum(z!=a for (z,n),(a,m)in zip(new,pairs)if n==m)==2
 ledger=''.join(f'{z}  {n}\n'for z,n in new).encode()
 assert ledger==head[C+'SUCCESSOR-STAGE-SHA256.txt'] and sha(ledger)==v['stage_manifest_sha256']
 oldpkg=pin(W/'configured-rpc-check-dec27-0725/ws/rpc-lab/package.blood','ad4a6d9e60f0066bd0fae08523b12c2ed3e410757a65db32ba98c9d75c86cee7')
 assert oldpkg.count(b'Dep {name:"kaspa_txcodec"}]')==1
 assert oldpkg.replace(b'Dep {name:"kaspa_txcodec"}]',b'Dep {name:"kaspa_txcodec"},Dep {name:"kaspa_coinbase_reward"}]')==head[C+'rpc-lab-package.blood']
 # All 20 exact selector entries, including 13 old, five relocated, two consumer.
 entries=[x.split('  ',1)for x in head[S+'SOURCE-SELECTOR.txt'].decode().splitlines()if x and not x.startswith('#')]
 assert len(entries)==len({p for z,p in entries})==20
 want=restored|{S+p for p in new_to_tested}|{C+'rpc-lab-package.blood',C+'SUCCESSOR-STAGE-SHA256.txt'}
 assert {p for z,p in entries}==want and all(re.fullmatch('[0-9a-f]{64}',z)and not P(p).is_absolute()and '..' not in P(p).parts and p.startswith('blood-port/')and sha(head[p])==z for z,p in entries)
 # Verify prior six direct mismatches are now exact canonical dependencies.
 old_mismatches=json.loads(pin(prior_review/'SOURCE-REVIEW.json','cb2316febcd553fc37c753031045f8c643debc353b61055aabf3deda7ec20096'))['original_clean_reader_pin_mismatches']
 assert len(old_mismatches)==6
 corrected=[]
 for m in old_mismatches:
  assert sha(head[m['dependency']])==m['old_sha256']
  assert m['consumer'] not in added
  corrected.append(dict(consumer=m['consumer'],dependency=m['dependency'],restored_sha256=m['old_sha256']))
 # Replicate contributor selector read-only checks from exact base byte mirrors.
 actual_aux={r['path']:pin(prior_base/r['path'],r['sha256'])for r in earlier['auxiliary_base_files']}
 old_proto=head['blood-port/node-grpc-readonly-loopback/app/protocol.blood'];new_proto=head[S+'app/protocol.blood']
 for p in (old_proto,new_proto):
  assert b'pub const MAX_MESSAGE:u64=4096'in p and b'1025'in p
 assert b'if r.field==1096'in new_proto and b'priv fn estimate_tn10'in new_proto and b'priv fn estimate_tn10'not in old_proto and b'kaspa_coinbase_reward'not in old_proto
 assert b'kaspa_coinbase_reward'not in head['blood-port/node-grpc-readonly-loopback/app/package.blood']
 assert b'Dep {name:"kaspa_coinbase_reward"}' in head[S+'app/package.blood'] and b'Dep {name:"blood_kaspa_tx_hash_lab"}'in head['blood-port/node-grpc-readonly-loopback/app/package.blood']
 hist=actual_aux['blood-port/tn10-native-loopback-node/verify_integration.py']
 calls=[l for l in hist.splitlines() if b"write_package(rl/'package.blood'" in l]
 assert len(calls)==1 and b'kaspa_coinbase_reward'not in calls[0] and b'kaspa_txcodec'in calls[0]
 gate=actual_aux['blood-port/tn10-configured-native-idle-rpc/overlay/dual/state.blood']
 assert b'if field!=1016&&field!=1094{return .Unsupported}'in gate
 assert b'forwarded TN10 DAA timestamp stays the genesis sample not a live estimate'in head[S+'parity/parity_tests.blood']
 assert b'forwarded TN10 DAA timestamp'not in head['blood-port/node-rpc-genesis-parity/app/parity_tests.blood']
 # Exact submitted scripts reviewed statically, not run. No arbitrary input
 # paths in committed selector, no subprocess with shell invocation.
 select=head[S+'select_source.py'];derive=head[C+'derive_stage.py']
 sa=ast.parse(select);da=ast.parse(derive)
 def imports(t):return [a.name for x in ast.walk(t)if isinstance(x,(ast.Import,ast.ImportFrom))for a in x.names]
 assert imports(sa)==['hashlib','subprocess','sys','Path'] and imports(da)==['hashlib','sys','Path']
 cmds=[n for n in ast.walk(sa)if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and isinstance(n.func.value,ast.Name)and n.func.value.id=='subprocess']
 assert len(cmds)==1 and cmds[0].func.attr=='run'
 assert b'[sys.executable, "-B", str(PORT / "tn10-daa-configured-stage" / "derive_stage.py")]'in select
 assert b'.write_bytes('not in select and b'.write_text('not in select and b'shell=True'not in select
 assert derive.count(b'.write_bytes(')==2 and b'if "--write" in sys.argv:'in derive
 assert b'PROTOCOL = PORT / "tn10-daa-rpc-successor" / "app" / "protocol.blood"'in derive and b'if sha(CANONICAL.read_bytes()) != OLD_PROTOCOL:'in derive
 # Review exact differences vs previously reviewed source composer.
 older=pin(prior_head/(C+'derive_stage.py'))
 assert sha(older)=='fc216249172d3c13de3f1ee519af1390fca5f0850b7415c319426bdf690e3e5e'
 expected=older.replace(b'current loopback\nprotocol and one added coinbase dependency. Historical receipts are read only.',b'versioned successor\nprotocol and one added coinbase dependency. Canonical lab pins stay untouched.')
 expected=expected.replace(b'PROTOCOL = PORT / "node-grpc-readonly-loopback" / "app" / "protocol.blood"',b'PROTOCOL = PORT / "tn10-daa-rpc-successor" / "app" / "protocol.blood"\nCANONICAL = PORT / "node-grpc-readonly-loopback" / "app" / "protocol.blood"')
 expected=expected.replace(b'raise SystemExit("protocol bytes moved")',b'raise SystemExit("successor protocol bytes moved")\n    if sha(CANONICAL.read_bytes()) != OLD_PROTOCOL:\n        raise SystemExit("canonical protocol pin moved")')
 assert expected==derive
 return dict(status='MERGE_READY_ADDITIVE_SOURCE_REVIEW_PASSED',candidate=info['candidate'],actual_base=info['base'],
  git_diff_additive_files=12,git_diff_modified_files=0,exact_head_blob_checks=25,restored_canonical_files=13,
  prior_native_tested_relocated_blood_sources=5,selector_exact_entries=20,historical_direct_pin_mismatches_closed=6,
  historical_pin_details=corrected,selector_sha256=sha(select),derive_sha256=sha(derive),submitted_scripts_executed=False,
  latest_versioned_protocol_sha256=sha(new_proto),latest_configured_package_sha256=sha(head[C+'rpc-lab-package.blood']),
  actual_prior_configured_475_stage_sha256=v['stage_manifest_sha256'],actual_prior_configured_binary_sha256=v['native_binary_sha256'],
  actual_prior_configured_receipt_sha256=sha(pin(actual/'VERIFICATION.json')),actual_prior_configured_legacy_services=7,actual_prior_configured_daa_services=v['daa_sanitized_receipt']['service_runs'],
  actual_prior_configured_exact_daa_responses=v['daa_sanitized_receipt']['exact_active_daa_replies'],
  physical_475_source_ledger_same=True,no_runtime_code_delta_from_prior_exact_stage=True,
  actual_new_runtime_executed=False,current_adoption=False,public_network=False,canonical_historical_verifiers_unchanged=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('workspace',type=P);v=a.parse_args()
 print(json.dumps(review(v.workspace.resolve()),indent=2,sort_keys=True))
