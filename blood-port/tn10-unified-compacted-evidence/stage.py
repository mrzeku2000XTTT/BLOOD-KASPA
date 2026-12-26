#!/usr/bin/env python3
"""One latest verified unified native front + exact capacity changes plus
actual production compact evidence frontend. No prior source mutation.
"""
import argparse,hashlib,importlib.util,json,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-genesis-ibd-completion';C=P/'tn10-durable-evidence-capacity';S=P/'tn10-compacted-evidence-store'
sha=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
PINS={'package.blood':'01bf032df3d54647c55c20c38ff23b4f47bcc0679576d2050edc5ad79e61d12a','codec.blood':'7e1d1cd44e07c3976f7f356498259fec42f66a9da1ced51583546c8ca8fe63eb','checkpoint.blood':'cbd87f630d08eb96346e2751c5ee93e00c36feeede26f18bffd9307940ac5cdd','disk.blood':'01b8d8359ecaf460b15176e3fbc9519fc3defb7345ff2447339ad6afdad04f59','context.blood':'0d919f9021073e85d0d6378ae0527575b4c57e59342a7806347ab9af4deb385d','progress-freeze.blood':'17e921b647a9575d3428368aba15c7a2d7631f0c89a53b86cb0933d06f69b17f','VERIFICATION.json':'3891ef1ffa80fbb598c6fd6d8220d79dc17b3854451de303652ee83073651ddc','oracle.json':'08e8b762acf12b237539b68fd7f39e80bb8a81824db8d69e209e997f7176a8af'}
BASE_STAGE='5d538869dc003054f9732e679efa6c875731776ee4bf58674be30745a3c60d38';BASE_LEDGER='f8f81110cd38b27be8625601d4412d9f452184a296e3631461f393de3aca38b8'
def load(n,p):
 q=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(q);sys.modules[n]=m;q.loader.exec_module(m);return m
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b,1)
def stage(root):
 assert sha((U/'stage.py').read_bytes())==BASE_STAGE;assert sha((U/'STAGED-SHA256.txt').read_bytes())==BASE_LEDGER
 assert sha((C/'stage.py').read_bytes())=='f2af6b01dbd61922968e208c86fa4723a42471fa10dfc6346fa72f8c566f72f4';assert sha((C/'PATCH-RECEIPT.json').read_bytes())=='3e479768218e7cbc483ce33fc1186ddb6df0072845d57f4b53223a5edb71e73e'
 for n,h in PINS.items():assert sha((S/n).read_bytes())==h,n
 assert not root.exists();root.mkdir(parents=True);m=load('prior_latest_genesis_ibd',U/'stage.py');m.stage(root);cap=load('verified_capacity_delta',C/'stage.py');expected={r['path']:r['after']for r in json.loads((C/'PATCH-RECEIPT.json').read_text())['changes']}
 for f,changes in cap.PATCH.items():
  p=root/f;assert sha(p.read_bytes())==cap.BASE[f];s=p.read_text()
  for a,b in changes:s=rep(s,a,b)
  if f=='progress/progress.blood':s+=cap.ADD
  p.write_text(s);assert sha(p.read_bytes())==expected[f]
 shutil.copyfile(S/'progress-freeze.blood',root/'progress/compaction_accessors.blood')
 d=root/'compact';d.mkdir()
 for n in ('package.blood','codec.blood','checkpoint.blood','disk.blood','context.blood'):shutil.copyfile(S/n,d/n)
 a=root/'native-acquire';shutil.copyfile(H/'compact_bridge.blood',a/'compact_bridge.blood')
 f=a/'package.blood';s=f.read_text();f.write_text(rep(s,'deps:[','deps:[Dep{name:"kaspa_tn10_compacted_evidence_store",caps:[.Fs]},'))
 f=a/'bridge.blood';s=f.read_text();needle='let cmd=std.sys.Env.arg(4)';f.write_text(rep(s,needle,needle+'\n if cmd==.Some("compact-seed")||cmd==.Some("compact-status")||cmd==.Some("compact-history")||cmd==.Some("compact-receive")||cmd==.Some("compact-expand")||cmd==.Some("compact-body")||cmd==.Some("compact-retire"){return compact_command()}'))
 # Actual existing top-level --offline-acquire dispatch already invokes
 # acquisition_command for these non-network commands. Only add help text.
 f=root/'native-node/unified_entry.blood';s=f.read_text();needle='--offline-acquire <prefix> <roster-file> <roster-sha256> batch-status|batch-seed|batch-receive|batch-expand|batch-retire|batch-body <lookahead-pin> [action args]'
 f.write_text(rep(s,needle,needle+'\\n--offline-acquire <compact-prefix> <roster-file> <roster-sha256> compact-seed|compact-status|compact-history|compact-receive|compact-expand|compact-body|compact-retire <lookahead-pin> [action args] (candidate evidence only; separate from native lifecycle)'))
 w=root/'workspace.blood';s=w.read_text();members=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0]);members.append('compact');w.write_text('Workspace { members: '+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
 base={n:h for h,n in (x.split('  ')for x in (U/'STAGED-SHA256.txt').read_text().splitlines())}
 actual={str(x.relative_to(root)):sha(x.read_bytes())for x in root.rglob('*')if x.is_file()and '.blood'not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE')}
 changes=set(cap.PATCH)|{'native-acquire/package.blood','native-acquire/bridge.blood','native-node/unified_entry.blood','workspace.blood'}
 additions={'progress/compaction_accessors.blood','native-acquire/compact_bridge.blood'}|{'compact/'+n for n in ('package.blood','codec.blood','checkpoint.blood','disk.blood','context.blood')}
 assert set(actual)==set(base)|additions
 assert {n for n in base if actual[n]!=base[n]}==changes,({n for n in base if actual[n]!=base[n]},changes)
 return {'base_stage_sha256':BASE_STAGE,'base_ledger_sha256':BASE_LEDGER,'changes':[dict(path=n,before=base[n],after=actual[n])for n in sorted(changes)],'additions':[dict(path=n,sha256=actual[n])for n in sorted(additions)],'compact_source_receipt_sha256':PINS['VERIFICATION.json'],'compact_oracle_sha256':PINS['oracle.json']}
if __name__=='__main__':
 z=argparse.ArgumentParser();z.add_argument('--stage',required=True,type=Path);z.add_argument('--record',action='store_true');a=z.parse_args();q=stage(a.stage);s=json.dumps(q,indent=2,sort_keys=True)+'\n';f=H/'PATCH-RECEIPT.json'
 if a.record:f.write_text(s)
 else:assert f.read_text()==s
 print('Latest exact live-genesis completion required source + capacity + compact evidence-only CLI, only pinned source changes/additions.',flush=True)
