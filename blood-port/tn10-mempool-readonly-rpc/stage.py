#!/usr/bin/env python3
"""Stage a read-only mempool overlay into exact prior wallet-index RPC node."""
from pathlib import Path
import argparse,hashlib,importlib.util,sys,shutil
H=Path(__file__).resolve().parent;P=H.parent;U=P/"tn10-wallet-index-rpc"
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def stage(root):
 pins={"stage.py":"f725894c2a9d918305f299fadd653a99166bccb271a1c3a44f0293b08f891337",
 "SOURCE-SHA256.txt":"ee72b25a488b5c520eeaa6ba4b84661a7a6f52be365d42a9cb7a69840e33714a",
 "STAGED-SHA256.txt":"34908c87b6400705c04f5dc510fa348050ef29abd80c54e38e67ac176d34e07d"}
 for n,h in pins.items():assert sha(U/n)==h,n
 for line in (U/"SOURCE-SHA256.txt").read_text().splitlines():
  h,n=line.split("  ");assert sha(U/n)==h,n
 load("prior_wallet_index_stage",U/"stage.py").stage(root)
 x=root/"wallet-index-rpc"
 for n in ("mempool_queries.blood","mempool_tests.blood"):shutil.copyfile(H/"app"/n,x/n)
 f=root/"dual/state.blood";s=f.read_text()
 a="    if kaspa.wallet_index_rpc.method(field).is_some(){"
 assert s.count(a)==1
 f.write_text(s.replace(a,"""    if kaspa.wallet_index_rpc.mempool_method(field).is_some(){
        let .Some(g)=a.template_gate else{return .Unsupported}
        return match kaspa.wallet_index_rpc.handle_mempool(g,id,field,wire[data_at..data_at+data_len]){.Message(w)=>.Message(move w),.Malformed=>.Malformed,.Unsupported=>.Unsupported}
    }
"""+a,1))
 files=sorted(x for x in root.rglob("*")if x.is_file()and ".blood" not in x.relative_to(root).parts and(x.suffix==".blood"or x.name=="LICENSE"))
 actual="".join(f"{sha(x)}  {x.relative_to(root)}\n"for x in files)
 if (H/"STAGED-SHA256.txt").exists():assert actual==(H/"STAGED-SHA256.txt").read_text()
 print("Exact prior unified wallet/index stage plus mempool query refusal; staged files",len(files),flush=True)
 return actual
def main():
 p=argparse.ArgumentParser();p.add_argument("--stage",type=Path,required=True);p.add_argument("--write-pins",action="store_true");o=p.parse_args();o.stage.mkdir(parents=True,exist_ok=True);s=stage(o.stage)
 if o.write_pins:(H/"STAGED-SHA256.txt").write_text(s)
if __name__=="__main__":main()
