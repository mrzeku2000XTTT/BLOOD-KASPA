#!/usr/bin/env python3
"""Independent source-only archived fixture query validation, no live node."""
from pathlib import Path
import argparse,hashlib,json,shutil
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def copy(dst,src,files):
 dst.mkdir()
 for name in files:shutil.copyfile(P/src/(name+".blood"),dst/(name+".blood"))
def stage(root):
 def c(dst,src,names):copy(root/dst,src,names)
 c("rpc","rpc-transaction-admission",["package","rpc","dependencies"])
 c("mempool","mempool-validation",["package","mempool","policy"])
 c("availability","utxo-availability-evidence",["package","availability"])
 c("indexed","historical-indexed-state-replay",["package","index","replay","archive_roster"])
 c("txevidence","tn10-transaction-evidence",["package","evidence"])
 for n in ("header","hash","parse"):assert (P/"tn10-header-bundle-context"/(n+".blood")).read_bytes()==(P/"core-workspace/header"/(n+".blood")).read_bytes()
 c("bundle","tn10-header-bundle-context",["bundle","candidate","check","daa","isolation","pow","target","tn10_isolation","work"])
 (root/"bundle/package.blood").write_text('Package {name:"kaspa_tn10_header_bundle_context",src:".",caps:[],deps:[Dep{name:"kaspa_header_parser"}]}\n')
 c("header","core-workspace/header",["package","header","hash","parse"])
 c("body","core-workspace/body",["package","parse"])
 c("txcodec","core-workspace/txcodec",["package","tx","blake2","blake3"])
 c("merkle","core-workspace/merkle",["package","branch","tree"])
 c("blockbody","block-body-validation",["package","body_isolation"])
 c("isolation","transaction-validation",["package","validation"])
 c("context","transaction-context-validation",["package","contextual"])
 c("mass","storage-mass",["package","mass"])
 c("digest","script-crypto",["package","hash_ops","sighash"])
 c("verification","signature-verification",["package","verify"])
 c("sigcontext","script-signature-context",["package","context"])
 c("script","script-validation",["package","script"])
 c("utxo","utxo-state",["package","state"])
 c("commitment","utxo-commitment",["package","commitment"])
 # Genuine public archive fixture helper functions only. Exact old source
 # pinned; no current TN10 capture fixture or previous tests staged here.
 prior=P/"mempool-validation/native-full-tests.blood.native";assert sha(prior)=="fb287a23c881ee032f3555dad0891ae82562e836c3d09e1f835a02177d38da68"
 prior_code=prior.read_text().split('test "native genuine archive mempool readiness policy duplicate and invalid conflict" {',1)[0]
 hexfn=(P/"mempool-validation/public_diagnostic_tests.blood").read_text().splitlines()[1]
 assert hexfn.startswith("fn hex_bytes(")
 (root/"mempool/archived_seed_tests.blood").write_text(prior_code+"\n"+hexfn+"\n")
 for n in ("fixture_pool_view","pool_test_factory"):shutil.copyfile(H/"archive-fixture"/(n+".blood"),root/"mempool"/(n+".blood"))
 for n in ("fixture_entry_wire","projection_tests"):shutil.copyfile(H/"archive-fixture"/(n+".blood"),root/"rpc"/(n+".blood"))
 (root/"workspace.blood").write_text('Workspace {members:'+json.dumps(sorted(x.name for x in root.iterdir() if x.is_dir()))+',toolchain:"0.0.22"}\n')
 files=sorted(x for x in root.rglob("*.blood")if ".blood"not in x.relative_to(root).parts)
 actual="".join(f"{sha(x)}  {x.relative_to(root)}\n"for x in files)
 if (H/"ARCHIVE-STAGED-SHA256.txt").exists():assert actual==(H/"ARCHIVE-STAGED-SHA256.txt").read_text()
 print("Exact archived fixture query workspace files",len(files),flush=True);return actual
def main():
 p=argparse.ArgumentParser();p.add_argument("--stage",type=Path,required=True);p.add_argument("--write-pins",action="store_true");a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);s=stage(a.stage)
 if a.write_pins:(H/"ARCHIVE-STAGED-SHA256.txt").write_text(s)
if __name__=="__main__":main()
