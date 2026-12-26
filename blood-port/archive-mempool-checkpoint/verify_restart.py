#!/usr/bin/env python3
"""Actual fresh native processes; only disposable archival fixture path."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
node=Path(sys.argv[1]).resolve();base=Path(sys.argv[2]).resolve();outer=sys.argv[3]
assert os.getpid()==1 and os.readlink("/proc/self/ns/net")!=outer
assert not any(base.iterdir())
d=json.loads((H/"checkpoint-oracle.json").read_text());states=d["states"]
prefix=base/"archive";active=Path(str(prefix)+"-active.manifest")
env={**os.environ,"BLOOD_OFFLINE":"1","BLOOD_TOOLCHAIN_AUTO":"0"};results=[];pids=set()
def tree():
 return {x.name:sha(x.read_bytes())for x in base.iterdir()if x.is_file() and not x.is_symlink()}
def call(mode,i=None,pin=None,rc=0,expect=None,readonly=False):
 a=[str(node),mode,str(prefix)];before=tree()
 if i is not None:a.extend([str(i),pin])
 proc=subprocess.Popen(a,cwd=base,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 stdout,stderr=proc.communicate(timeout=180);assert proc.pid not in pids;pids.add(proc.pid)
 assert proc.returncode==rc,(mode,i,proc.returncode,stdout,stderr)
 assert not stderr,stderr
 after=tree()
 if readonly or rc:assert before==after,(mode,i,"mutated")
 if rc:assert not stdout.strip();r=None
 else:
  r=json.loads(stdout);s=states[expect]
  assert r==dict(row=s["row"],revision=s["revision"],tracked=4,ready=s["ready"],orphan=1,accepted=s["accepted_tracked"],
      observedAccepted=6 if expect%2 else 4,checkpoint=s["checkpoint_sha256"],generation=s["durable_generation"],root=s["root"],archiveOnly=True,currentAdmission=False),(r,s)
  path=Path(str(prefix)+"-fixture-mempool-"+s["checkpoint_sha256"]);assert active.is_file()
  assert path.read_bytes()==bytes.fromhex(s["checkpoint_hex"]) and sha(active.read_bytes())==s["durable_generation"]
 results.append(dict(mode=mode,step=i,returncode=rc,readonly=readonly or rc!=0,result=r));return r
call("init",expect=0)
call("read",0,states[0]["checkpoint_sha256"],expect=0,readonly=True)
call("read",0,"ff"*32,rc=2)
for i in range(3):
 call("advance",i,states[i]["checkpoint_sha256"],expect=i+1)
 call("read",i+1,states[i]["checkpoint_sha256"],rc=2) # stale previous root/generation
 call("read",i+1,states[i+1]["checkpoint_sha256"],expect=i+1,readonly=True)
 if i==1:call("read",2,states[0]["checkpoint_sha256"],rc=2) # same root, wrong prior revision
# All four content-addressed checkpoints persisted unchanged through actual
# fresh process transitions; still root-pinned, cannot restore old generation.
for s in states:
 p=Path(str(prefix)+"-fixture-mempool-"+s["checkpoint_sha256"])
 assert p.read_bytes()==bytes.fromhex(s["checkpoint_hex"])
assert len(pids)==13
print(json.dumps(dict(actual_fresh_native_processes=len(pids),oracle_checkpoints=4,all_old_immutable_candidate_bytes_verified=True,
 serialized_historical_only=True,no_current_network=True,source_archive_only=True,results=results,binary_sha256=sha(node.read_bytes())),indent=2))
