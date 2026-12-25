#!/usr/bin/env python3
"""Source-only mining RPC refusal overlay on exact latest unified node.
No new network server, consensus writer or miner. Prior sources immutable."""
import argparse,hashlib,importlib.util,sys,shutil,json,subprocess,os
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-state-readiness'
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def once(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
def stage(root):
 assert sha(U/'stage.py')=='1159ce8f74c1b1b53f0a3b0954de5db2cc1cb790ccf95fbd14a2d0aa10646fa9'
 assert sha(U/'STAGED-SHA256.txt')=='f7b0ebb8b8c752d7eb2c5f67d3a1e1d8e10fb893863e30fb412f6e536aae340b'
 for l in (U/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(U/n)==d,n
 load('prior_state_ready',U/'stage.py').stage(root)
 # New pure policy package (no sockets, filesystem or consensus mutation).
 x=root/'mining-rpc';x.mkdir()
 for name in ('package.blood','rpc.blood','tests.blood'):shutil.copyfile(H/'app'/name,x/name)
 a=root/'mining-address';a.mkdir()
 for name in ('package.blood','address.blood'):shutil.copyfile(P/'core-workspace/address'/name,a/name)
 f=root/'dual/state.blood';assert sha(f)=='06b1034b37f6590e307c326333f5cf7903ac50d961fb452a29d61cdb5de52265'
 s=f.read_text();s=once(s,'priv wire:kaspa.checkpoint.Capture\n','priv wire:kaspa.checkpoint.Capture,\n    priv template_gate:Option<kaspa.mining_rpc.Gate>\n')
 s=once(s,'checkpoint:move s,wire:move c}','checkpoint:move s,wire:move c,template_gate:.None}')
 s=once(s,'let field:u64=0;let data_len:u64=0','let field:u64=0;let data_len:u64=0;let data_at:u64=0')
 s=once(s,'data_len=n.value;p=n.next+n.value','data_len=n.value;data_at=n.next;p=n.next+n.value')
 s=once(s,'    if field==1016 {if data_len!=0{return .Malformed};return peer_list(r,id)}','''    if field==kaspa.mining_rpc.REQUEST_FIELD.to_u64(){
        let .Some(g)=a.template_gate else{return .Unsupported}
        return match kaspa.mining_rpc.handle(g,id,wire[data_at..data_at+data_len]){.Message(w)=>.Message(move w),.Malformed=>.Malformed,.Unsupported=>.Unsupported}
    }
    if field==1016 {if data_len!=0{return .Malformed};return peer_list(r,id)}''')
 f.write_text(s)
 f=root/'dual/lifecycle_bind.blood';assert sha(f)=='95e5594e7cee08d6ff08ed7dddd9811fd3fabce425ff3b27201503565f7085db'
 s=f.read_text();s=once(s,'    a.checkpoint=move actual\n','''    let .Ok(g)=kaspa.mining_rpc.bind(disk) else{return .None}
    let refusal=kaspa.mining_rpc.status(g)
    if refusal.epoch!=d.epoch||refusal.marker!=kaspa.tn10_node_startup.startup_digest(disk)||refusal.generation!=d.progress_generation||
        refusal.synced||refusal.current_virtual_state||refusal.template_available{return .None}
    a.template_gate=.Some(move g)
    a.checkpoint=move actual
''');f.write_text(s)
 f=root/'dual/package.blood';s=f.read_text();f.write_text(once(s,'deps:[','deps:[Dep{name:"kaspa_mining_rpc_refusal",caps:[.Fs]},'))
 f=root/'workspace.blood';s=f.read_text();members=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0]);members+=['mining-rpc','mining-address'];f.write_text('Workspace { members: '+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
 # Exact final staged source-only manifest, excluding runtime caches and
 # test probe files created after this step. No previous source edits.
 files=sorted(x for x in root.rglob('*')if x.is_file()and '.blood' not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE'))
 actual=''.join(f'{sha(x)}  {x.relative_to(root)}\n' for x in files)
 if (H/'STAGED-SHA256.txt').exists():assert actual==(H/'STAGED-SHA256.txt').read_text()
 else:print('New staged files:',len(files),flush=True)
 print('Mining GetBlockTemplate refusal installed only behind actual sealed running-node readiness; original RPC methods retained.',flush=True)
 return actual
def main():
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--write-pins',action='store_true');o=p.parse_args();o.stage.mkdir(parents=True,exist_ok=True)
 t=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(t)
if __name__=='__main__':main()
