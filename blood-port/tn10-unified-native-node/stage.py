#!/usr/bin/env python3
"""One reviewed native executable: exact prior loopback and acquire stages
plus narrow shared-runtime dispatch. No changes to prior source packages."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
N=P/'tn10-native-loopback-node';A=P/'tn10-native-acquisition-node';D=P/'tn10-dependency-context-driver';S=P/'tn10-native-catalog-extension';M=P/'tn10-multiroute-context-acquisition'
sys.dont_write_bytecode=True
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(d,filename):
 for line in (d/filename).read_text().splitlines():
  h,n=line.split('  ');assert sha(d/n)==h,(n,d)
def stage(root):
 loop=load('previous_loopback',N/'verify_integration.py');loop.provenance(False);loop.stage(root);loop.stage_manifest(root,False)
 ledger(A,'SOURCE-SHA256.txt')
 # Compose prior nonlinear driver staging, no rewriting original algorithms.
 old=(A/'test.sh').read_text();a=old.index('# Add unchanged source of the nonlinear authority');b=old.index('cp "$here/node.blood"',a)
 subprocess.run(['bash','-c','set -euo pipefail\nhere="$1"\nscratch="$2"\n'+old[a:b],'stage-driver',str(A),str(root)],check=True,timeout=180)
 ac=root/'native-acquire';ac.mkdir()
 for f in ('acquisition_node.blood','entry.blood','tests.blood','package.blood'):shutil.copyfile(A/f,ac/f)
 subprocess.run([sys.executable,str(A/'generate.py'),'--check','--source',str(ac)],check=True,timeout=90)
 # Exact previous entry provider removed only. Its run() remains private and
 # is invoked through same-package acquisition_command, not exported unchecked.
 entry=ac/'entry.blood';v=entry.read_text();m='pub fn main()->u8{provide {std.sys.Host}{run()}}'
 assert v.count(m)==1;entry.write_text(v.replace(m,''))
 f=ac/'package.blood';v=f.read_text();entry_decl='entry:"kaspa.tn10_native_acquisition.main",';assert v.count(entry_decl)==1;f.write_text(v.replace(entry_decl,''))
 shutil.copyfile(H/'app/acquisition_bridge.blood',ac/'bridge.blood')
 shutil.copyfile(H/'app/multiroute_bridge.blood',ac/'multiroute_bridge.blood')
 mr=root/'multiroute';mr.mkdir()
 for n in ('package.blood','multiroute.blood'):shutil.copyfile(M/n,mr/n)
 assert sha(mr/'multiroute.blood')=='82b1ebbe00e2a66eeb4f0b4a814167a07f40bc0160eb440a2bff2dfcc74597f2'
 f=ac/'package.blood';v=f.read_text();assert v.count('deps:[')==1
 f.write_text(v.replace('deps:[','deps:[Dep{name:"kaspa_tn10_multiroute_context_acquisition",caps:[.Fs]},',1))
 # Extract the prior already-reviewed commit tail verbatim into private
 # shared helper. Old strict apply and new multi-route apply call it.
 f=ac/'acquisition_node.blood';v=f.read_text()
 a=v.index(' let started=kaspa.tn10_node_startup.startup(p,c,r.sources)')
 b=v.index('\n}\n// Caller explicitly',a)
 tail=v[a:b];assert tail.endswith('.Ok(move next)')
 v=v[:a]+' persist_plan(p,c,r,s,plan)'+v[b:]
 v+='\npriv fn persist_plan(p:kaspa.tn10_node_startup.Paths,c:kaspa.tn10_node_startup.Config,r:Roster,s:kaspa.tn10_native_node.Summary,plan:kaspa.tn10_sync_progress.Plan)->Result<Receipt,Error> needs {std.sys.Fs}{\n'+tail+'\n}\n'
 f.write_text(v)

 # One actual main provider in the already integrated listener namespace.
 n=root/'native-node/network_entry.blood';v=n.read_text();token='pub fn main()->u8 {'
 assert v.count(token)==1;n.write_text(v.split(token)[0])
 shutil.copyfile(H/'app/unified_entry.blood',root/'native-node/unified_entry.blood')
 # Separate exact read-only core library from front command to avoid a
 # capability cycle (acquisition must never inherit network capability).
 core=root/'native-node-core';core.mkdir();shutil.move(root/'native-node/node.blood',core/'node.blood')
 core_manifest=(P/'tn10-native-node/package.blood').read_text().replace('entry:"kaspa.tn10_native_node.main",','').replace('caps:[.Fs,.Env,.Stdio]','caps:[.Fs]')
 (core/'package.blood').write_text(core_manifest)
 f=root/'native-node/package.blood';v=f.read_text();assert v.count('deps:[')==1
 v=v.replace('name:"kaspa_tn10_native_node"','name:"kaspa_tn10_unified_native_front"',1).replace('deps:[','deps:[Dep{name:"kaspa_tn10_native_node",caps:[.Fs]},Dep{name:"kaspa_tn10_native_acquisition_node",caps:[.Fs,.Env,.Stdio]},',1)
 f.write_text(v)
 path=root/'workspace.blood';v=path.read_text();members=json.loads(v.split('members: ',1)[1].split(', toolchain:',1)[0])
 members+=['ghost-bounded','coinbase-context','archive-context','archive-header','profile','full-window','nonlinear','driver','multiroute','native-node-core','native-acquire']
 path.write_text('Workspace { members: '+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
 # Immutable final staged source-only ledger; all prior package fingerprints
 # and this new deterministic provider overlay must match a fresh checkout.
 if (H/'STAGED-SHA256.txt').exists():
  files=sorted(x for x in root.rglob('*')if x.is_file() and '.blood' not in x.relative_to(root).parts and (x.suffix=='.blood' or x.name=='LICENSE'))
  actual=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in files)
  assert actual==(H/'STAGED-SHA256.txt').read_text()

def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);o=p.parse_args();o.stage.mkdir(parents=True,exist_ok=True);stage(o.stage)
 print('Unified node exact prior source staged; only main-provider overlay and dynamic source bridge.',flush=True)
if __name__=='__main__':main()
