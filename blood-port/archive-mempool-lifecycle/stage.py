#!/usr/bin/env python3
"""Source-only composition of prior archive durable UTXO and mempool tests."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,re,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;PRIOR=P/"tn10-mempool-readonly-rpc"
sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
def stage(root):
 assert not any(root.iterdir()),"fresh isolated staging required"
 pins={"stage_archive.py":"464ad7ef0af8fafd14fa6ec9331c19291bbc9a67f3a591261c5cabe7ebeed1cf",
 "ARCHIVE-STAGED-SHA256.txt":"b8c5e503ecad1eb205679ff43493dfd718e9736a41f034ae9b7c7b9474ef8fe1",
 "SOURCE-SHA256.txt":"32e55edf68b3186ef6d80ef9a0d0b7288a6068942b93282c5cd5734ae5768286"}
 for n,h in pins.items():assert sha(PRIOR/n)==h,n
 for line in (PRIOR/"SOURCE-SHA256.txt").read_text().splitlines():
  h,n=line.split("  ");assert sha(PRIOR/n)==h,n
 load("prior_archive_mempool_stage",PRIOR/"stage_archive.py").stage(root)
 # Overlay only; source verified but the prior RPC projection and test-only
 # earlier state are unnecessary. Remove these scratch copies, never repo.
 shutil.rmtree(root/"rpc")
 for n in ("archived_seed_tests.blood","fixture_pool_view.blood","pool_test_factory.blood"):(root/"mempool"/n).unlink()
 def copy(dst,src,files):
  (root/dst).mkdir()
  for n in files:shutil.copyfile(P/src/(n+".blood"),root/dst/(n+".blood"))
 copy("disk","archive-indexed-persistent-state",["package","index","disk"])
 copy("key","storage-codec",["package","key"])
 copy("value","storage-value",["package","value"])
 copy("persist","utxo-persistence",["package","codec","fs"])
 copy("journal","storage-journal",["package","journal","disk"])
 fixture=P/"historical-indexed-state-replay"
 for n,h in {"basic_tests.blood":"281d97a8edf69e73983067ab40ad1b9e0f0418d507f26eb27929360a484774e1","public_diagnostic_tests.blood":"79953272ee71b19568baaae3138dc79d37cd3ac87e68a73953a97f6c820c8fba","native-full-tests.blood.native":"483d1da6f584ed846c54fce5e752ded879065b8c1136c743ae707e57349428c5"}.items():assert sha(fixture/n)==h
 basic=(fixture/"basic_tests.blood").read_text()
 helpers=basic[basic.index("fn hex_bytes"):basic.index('test "packed')]
 diag=(fixture/"public_diagnostic_tests.blood").read_text()
 full=(fixture/"native-full-tests.blood.native").read_text()
 wanted=[l for l in (diag+"\n"+full).splitlines() if re.match(r'^fn archived_(499[1-6]|5000)\(',l)]
 assert len(wanted)==7
 seed=full[full.index("fn seed_4994("):full.index("fn verify_child_691(")]
 text="namespace kaspa.archive_indexed_disk\n"+helpers+"\n"+"\n".join(wanted)+"\n"+seed
 (root/"disk/actual_fixture.blood").write_text(text.replace("ArchiveBlock","kaspa.historical_indexed.ArchiveBlock"))
 shutil.copyfile(H/"disk_fixture.blood",root/"disk/disk_fixture.blood")
 for n in ("lifecycle.blood","lifecycle_tests.blood"):shutil.copyfile(H/n,root/"mempool"/n)
 pkg=root/"mempool/package.blood";s=pkg.read_text()
 assert s.count("caps:[]")==1 and s.count("deps:[")==1
 pkg.write_text(s.replace("caps:[]","caps:[.Fs],test_caps:[.Fs,.Env]",1).replace('deps:[','deps:[Dep{name:"kaspa_archive_indexed_persistent_state",caps:[.Fs]},',1))
 (root/"workspace.blood").write_text("Workspace {members:"+json.dumps(sorted(x.name for x in root.iterdir() if x.is_dir()))+',toolchain:"0.0.22"}\n')
 files=sorted(x for x in root.rglob("*.blood")if ".blood"not in x.relative_to(root).parts)
 actual="".join(f"{sha(x)}  {x.relative_to(root)}\n"for x in files)
 if (H/"STAGED-SHA256.txt").exists():assert actual==(H/"STAGED-SHA256.txt").read_text()
 print("Exact sealed archive pool plus prior durable state staged files",len(files),flush=True)
 return actual
def main():
 p=argparse.ArgumentParser();p.add_argument("--stage",type=Path,required=True);p.add_argument("--write-pins",action="store_true");a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);s=stage(a.stage)
 if a.write_pins:(H/"STAGED-SHA256.txt").write_text(s)
if __name__=="__main__":main()
