#!/usr/bin/env python3
"""Reuse exact previous unified mining-RPC stage and actual same sealed
running-node readiness gate; add only read-only wallet/index dispatch."""
from pathlib import Path
import argparse,hashlib,importlib.util,sys,json,shutil
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-mining-rpc-refusal'
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
def stage(root):
 assert sha(U/'stage.py')=='3648614893c298efcf024188bf93947d360ca52ec590a7feab5815ad7f1143e1'
 assert sha(U/'STAGED-SHA256.txt')=='bbd2144d8dcfa57587fc1b824f3080e711d1ed63a95af54c2730078cb6036098'
 assert sha(U/'SOURCE-SHA256.txt')=='93219a782d9aa489ff25573f16abc94a1505433f9d65f5c35e0a86a8c1f30c24'
 for l in (U/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(U/n)==d,n
 load('prior_mining_refusal',U/'stage.py').stage(root)
 # Previous source-only stage manifest is fully verified by prior stage.
 # Reuse actual prior Gate from the same Anchor (not a parallel issuer).
 x=root/'wallet-index-rpc';x.mkdir()
 for n in ('package.blood','index_rpc.blood','tests.blood'):shutil.copyfile(H/'app'/n,x/n)
 f=root/'dual/state.blood';s=f.read_text();needle='    if field==kaspa.mining_rpc.REQUEST_FIELD.to_u64(){'
 s=once(s,needle,'''    if kaspa.wallet_index_rpc.method(field).is_some(){
        let .Some(g)=a.template_gate else{return .Unsupported}
        return match kaspa.wallet_index_rpc.handle(g,id,field,wire[data_at..data_at+data_len]){.Message(w)=>.Message(move w),.Malformed=>.Malformed,.Unsupported=>.Unsupported}
    }
'''+needle);f.write_text(s)
 f=root/'dual/package.blood';s=f.read_text();f.write_text(once(s,'deps:[','deps:[Dep{name:"kaspa_wallet_index_rpc",caps:[.Fs]},'))
 f=root/'workspace.blood';s=f.read_text();members=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0]);members+=['wallet-index-rpc'];f.write_text('Workspace { members: '+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
 files=sorted(x for x in root.rglob('*')if x.is_file()and '.blood' not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE'))
 actual=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in files)
 if (H/'STAGED-SHA256.txt').exists():assert actual==(H/'STAGED-SHA256.txt').read_text()
 print('Exact prior unified source plus address/index RPC refusal, staged files',len(files),flush=True)
 return actual
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--write-pins',action='store_true');o=p.parse_args();o.stage.mkdir(parents=True,exist_ok=True);s=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(s)
if __name__=='__main__':main()
