"""Exact prior independently staged native compact readiness plus pure planner."""
from pathlib import Path
import hashlib,json,importlib.util,shutil,sys,argparse
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
A=P/'tn10-unified-compact-pruning-readiness';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def sources(write=False):
 for l in (A/'PACKAGE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(A/n)==h,n
 assert sha(A/'VERIFICATION.json')=='42f0173ca15d5f074db94166a936ff0cde32387185c93d1e0cb8d773b0e1193c'
 old=load('prev_ready',A/'stage.py');old.sources(False)
 files=[A/f for f in ('stage.py','PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','VERIFICATION.json','FIXTURES.json','readiness_bridge.blood','generate.py')]
 files += [R/'protocol/p2p/proto/messages.proto',R/'protocol/p2p/proto/p2p.proto',R/'protocol/flows/src/ibd/flow.rs',R/'protocol/flows/src/ibd/streams.rs',R/'protocol/flows/src/ibd/proof.rs',R/'protocol/flows/src/ibd/trusted_data.rs',
 P/'peer-pruning-wire-sync/core/wire.blood',P/'tn10-current-pruning-predecessor-contract/VERIFICATION.json',P/'archive-trusted-witness-loopback/ACTUAL-TRUSTED.json',P/'archive-live-smt-ibd-state-loopback/ACTUAL-LIVE-SMT-STATE-IBD.json']
 files += [f for f in H.rglob('*')if f.is_file() and f.suffix in ('.blood','.py')]+[H/'FIXTURES.json']
 s=''.join(f'{sha(z)}  {z.relative_to(R)}\n'for z in sorted(set(files)));p=H/'SOURCE-SHA256.txt'
 if write:p.write_text(s)
 else:assert p.read_text()==s,'source pin mismatch'
 print('exact source pins',len(s.splitlines()),flush=True)
def stage(root,write=False):
 old=load('previous_readiness',A/'stage.py');old.stage(root,False)
 q=root/'pruning-prepare';shutil.copytree(H/'core',q)
 a=root/'native-acquire';shutil.copyfile(H/'plan_bridge.blood',a/'challenger_plan.blood')
 f=a/'package.blood';s=f.read_text();f.write_text(s.replace('deps:[','deps:[Dep{name:"kaspa_current_pruning_challenger_preparation",caps:[.Fs]},',1))
 f=a/'bridge.blood';s=f.read_text();needle='let cmd=std.sys.Env.arg(4)';assert s.count(needle)==1;f.write_text(s.replace(needle,needle+'\n if cmd==.Some("compact-challenger-plan"){return compact_challenger_plan_command()}',1))
 f=root/'native-node/unified_entry.blood';s=f.read_text();needle='(read-only, no current adoption)';assert s.count(needle)==1;f.write_text(s.replace(needle,needle+'\\n--offline-acquire <compact-prefix> <roster-file> <roster-sha256> compact-challenger-plan <reference-pin> <expected-active-compact-digest> <distinct-native-prefix> <genesis-capture-file> <genesis-capture-pin> <proposed-offline-route> (preparation only; no network)',1))
 w=root/'workspace.blood';s=w.read_text();ms=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0])+['pruning-prepare'];w.write_text('Workspace { members: '+json.dumps(sorted(set(ms)))+', toolchain: "0.0.22" }\n')
 actual={str(x.relative_to(root)):sha(x)for x in root.rglob('*')if x.is_file()and '.blood'not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE')}
 text=''.join(f'{actual[k]}  {k}\n' for k in sorted(actual));q=H/'STAGED-SHA256.txt'
 if write:q.write_text(text)
 else:assert q.read_text()==text,'stage pin mismatch'
 print('exact staged files',len(actual),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);stage(o.stage,o.write_pins)
