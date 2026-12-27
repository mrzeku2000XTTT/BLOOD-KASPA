#!/usr/bin/env python3
"""Plan exact source-only owner overlay. No compiler or complete stage.
Optional output writes only added/changed source files to a new directory."""
from pathlib import Path
import argparse,hashlib,json,subprocess
H=Path(__file__).resolve().parent
p=argparse.ArgumentParser()
for n in ('repo','codec-package','codec-stage'):p.add_argument('--'+n,required=True,type=Path)
p.add_argument('--out-plan',required=True,type=Path);p.add_argument('--overlay-out',type=Path)
a=p.parse_args()
sha=lambda b:hashlib.sha256(b).hexdigest()
def ledger(p):return {n:h for h,n in (x.split('  ')for x in p.read_text().splitlines())}
base=a.repo.resolve()/'blood-port';owner=base/'archive-pruning-bundle-durable'
prior=owner/'STAGED-SHA256.txt';assert sha(prior.read_bytes())=='0d24a6643cf02f23aae9d2e899460ba4338ade6f68dab43d90257d64f1214825'
old=ledger(prior);assert len(old)==240
cp=a.codec_package;cs=a.codec_stage
assert sha((cp/'SOURCE-SHA256.txt').read_bytes())=='979a9d008f896372e7ac4e01d69f49d50ff0475f170c28cccf8da3a5d64a0303'
assert sha((cp/'STAGED-SHA256.txt').read_bytes())=='f93e40753be5c0a422e6778beaf825efb753b4865f42a44e03139d25cc610cd2'
for name,h in ledger(cp/'SOURCE-SHA256.txt').items():assert sha((cp/name).read_bytes())==h,name
stage=ledger(cp/'STAGED-SHA256.txt')
for name,h in stage.items():assert sha((cs/name).read_bytes())==h,name
# Bind actual reused owner source files to current pinned public main Git
# objects. No fetch/checkout. The current owner remains unchanged on disk.
commit='1b6aa52e955300c94b2d2a99b8c26d4a80eaa91b'
pin_sources=['archive-pruning-bundle-durable/'+r for r in ('STAGED-SHA256.txt','SOURCE-SHA256.txt','package.blood','authority.blood','codec.blood','disk.blood','app/cli.blood','app/package.blood','stage.py','verify_durable.py')]+['archive-pruning-bundle-loopback/'+r for r in ('ACTUAL-PRUNING-BUNDLE.json','common/bundle.blood','common/package.blood','client/client.blood','server/server.blood')]+['archive-complete-ibd-loopback/'+r for r in ('common/complete.blood','client/client.blood','server/server.blood')]+['pruning-trusted-data-transport/'+r for r in ('package.blood','wire.blood')]+['current-ibd-resume-order-differential/resume.blood']
src_pins={}
for name in pin_sources:
 b=(base/name).read_bytes();remote=subprocess.check_output(['git','-C',str(a.repo),'show',commit+':blood-port/'+name]);assert b==remote,name;src_pins[name]=sha(b)
exact=[];old_tests=[]
for name,h in stage.items():
 if name.startswith('catchup/')or name=='workspace.blood':continue
 n=('ibd/'if name.startswith('deps/block-transport')else'msg/')+name
 if name=='stream/stream_tests.blood':
  assert n not in old or old[n]!=h;old_tests.append(n);continue
 assert old[n]==h,name;exact.append(dict(codec=name,owner=n,sha256=h))
assert len(exact)==26
# Derive exact original member order from the pinned stage scripts. Hash
# validates this against the prior native owner ledger.
members=['pkg/grpc','pkg/http','pkg/proto','pkg/schedule','pkg/tls','pkg/tls/io','pkg/verify','msg/stream','msg/deps/grpc-record','msg/deps/peer-handshake','msg/deps/p2p-codec','ibd/session','ibd/deps/block-transport/body','ibd/deps/block-transport/deps/transaction-codec','ibd/deps/block-transport/deps/merkle','ibd/deps/block-transport/deps/peer-header/transport','ibd/deps/block-transport/deps/peer-header/deps/header-parser','pow','work','ghost','trust','adapter','trusted-common','utxo-state','utxo-commitment','utxo-key','utxo-chunk','current-observer','archive-observer','common','bundle-durable','bundle-durable-cli']
workspace=lambda m:('Workspace {members:'+json.dumps(m)+',toolchain:"0.0.22"}\n').encode()
assert sha(workspace(members))==old['workspace.blood']
new={'workspace.blood':workspace(members+['catchup'])}
# 26 exact reused dependency files. One separate prior test-only file is
# not added or overwritten; direct dependencies refer to preexisting paths.
pkg=(cs/'catchup/package.blood').read_text().replace('../stream','../msg/stream').replace('../deps/block-transport/','../ibd/deps/block-transport/')
assert pkg!=(cs/'catchup/package.blood').read_text()
new['catchup/package.blood']=pkg.encode()
for name in ('codec.blood','tests.blood','vectors.blood'):
 new['catchup/'+name]=(cs/'catchup'/name).read_bytes()
for name in ('ordered.blood','ordered_tests.blood'):
 new['catchup/'+name]=(H/name).read_bytes()
oldm=(owner/'package.blood').read_bytes();assert sha(oldm)==old['bundle-durable/package.blood']
x=oldm.decode().strip();assert x.endswith(']}')
new['bundle-durable/package.blood']=(x[:-2]+',Dep{name:"kaspa_stable_trusted_catchup_codec"},Dep{name:"kaspa_pruning_trusted_data_transport"},Dep{name:"kaspa_peer_block_body_transport"}]}\n').encode()
new['bundle-durable/restore_review.blood']=(H/'restore_review.blood').read_bytes()
oldcli=(owner/'app/cli.blood').read_bytes();assert sha(oldcli)==old['bundle-durable-cli/cli.blood']
needle=b' let r=match mode{\n'
assert oldcli.count(needle)==1
new['bundle-durable-cli/cli.blood']=oldcli.replace(needle,(H/'cli_review.blood.fragment').read_bytes()+needle,1)
# Actual existing owner/writer and ordinary protocol are untouched.
assert not any(n in new for n in ('bundle-durable/authority.blood','bundle-durable/codec.blood','bundle-durable/disk.blood','common/bundle.blood','msg/stream/stream.blood','ibd/session/session.blood','bundle-durable-cli/package.blood'))
changed=[n for n in new if n in old];added=[n for n in new if n not in old]
assert len(changed)==3 and len(added)==7
proposed={**old,**{n:sha(b) for n,b in new.items()}}
plan=dict(status='SOURCE_PLAN_FOR_VERIFIED_CORE',owner_commit=commit,prior_owner_file_count=len(old),proposed_file_count=len(proposed),prior_owner_ledger_sha256=sha(prior.read_bytes()),prior_source_pins=src_pins,exact_reused_runtime_dependency_files=exact,prior_stream_test_not_added=old_tests,changed=[dict(path=n,old_sha256=old[n],new_sha256=sha(new[n]))for n in sorted(changed)],added=[dict(path=n,sha256=sha(new[n]),bytes=len(new[n]),regenerated_local_only=n=='catchup/vectors.blood')for n in sorted(added)],new_staged_manifest_sha256=sha(''.join(f'{h}  {n}\n' for n,h in sorted(proposed.items())).encode()),no_new_authority=True,no_compilation=True,no_network=True,no_disk_mutation_of_owner=True)
assert not a.out_plan.exists();a.out_plan.write_text(json.dumps(plan,indent=2)+'\n')
if a.overlay_out:
 assert not a.overlay_out.exists();a.overlay_out.mkdir()
 for n,b in new.items():
  q=a.overlay_out/n;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
print('Source-only plan:',len(old),'→',len(proposed),'files;',len(exact),'exact reused runtime files;',len(changed),'overlays;',len(added),'additions. No combined stage or build.')
