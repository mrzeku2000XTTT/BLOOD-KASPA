#!/usr/bin/env python3
"""Independent source-only provenance and regression boundary check for BK003.
Never writes to source directories, starts a node, or opens a network socket.
Input: root of the inspected reconstruction, pinned main public stage receipt.
"""
import argparse, hashlib, json, re, zipfile
from pathlib import Path

MAIN="bda343b8aff0240ca8945ed540eaceb6bd1d2868"
ARCH="b3d1ae4e2db0e6d61024f19521356046ccfa23e5"
BASE={
 "on-demand-wire/wire.blood":"c411d7ec5e4d4980b11c2000de3e82d2cb1f39f74ef1d0bda19b97889784f492",
 "smt-live-client/peer_service.blood":"ff654c4cf22e525fce2a9aeb82e2fa884d7328895e119af6abdac5bf38a5e7a4",
 "dynamic-receiver/entry.blood":"43a93dcdd22fbfdbbdb1a649c09d958cc72f3cd3a3144ead6c895f255d2ee7cd",
 "dynamic-receiver/graph.blood":"f262c4330dc33db22105b4fcd13c73d649b8ec009e57c8cb947284a52bd34099",
 "dynamic-receiver/pins.blood":"b6040b31aaface88044f3542831572df5ff086c47d1ad2e1f431817c7de9dbcb"
}
COMPONENT={
 "on-demand-wire/wire.blood":"27c4639215ae6f5f7b0abe9daf5ad260333ed5eeae3b1b6c870a6632a34df336",
 "smt-live-client/peer_service.blood":"ffde832402f60e10be1e1996e283bf93e0768ddac858df0b5e5086efe1053ab3",
 "received_tests.blood":"c2f27cbdde1d25eb6cb19edd1144828cdb0490b719e663c2812a8f392186bfca",
 "received-negotiation.patch":"a1b0cda02d08f133a60cc2bab10693596a2db748d88e98f4a05ed646a4120db2"
}
def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,msg):
 if not ok:raise ValueError(msg)
def cut(s,a,b):
 x=s.index(a);return s[x:s.index(b,x)]
def patch_exact(root, candidate, patch_path):
 # Read-only unified diff verification: exact offsets and per-line match.
 # Reject anything but the expected simple textual diff, no path traversal.
 p=patch_path.read_text().splitlines(keepends=True)
 i=0; observed=set()
 while i<len(p):
  check(p[i].startswith("--- a/"),"expected original file")
  name=p[i][6:].strip();i+=1
  check(name in BASE and name not in observed,"unexpected changed path")
  observed.add(name)
  check(p[i]=="+++ b/"+name+"\n","mismatched destination");i+=1
  old=(root/name).read_text().splitlines(keepends=True)
  out=[];pos=0
  while i<len(p) and p[i].startswith("@@"):
   m=re.fullmatch(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?:.*)\n",p[i])
   check(m,"invalid hunk")
   n=int(m[1])-1;target=int(m[3])-1
   oldn=int(m[2] or 1);newn=int(m[4] or 1)
   check(n>=pos,"hunk overlap")
   out.extend(old[pos:n]);pos=n
   check(len(out)==target,"target offset")
   i+=1;begin=pos;newbegin=len(out)
   while i<len(p) and not p[i].startswith("@@") and not p[i].startswith("--- a/"):
    tag=p[i][0];body=p[i][1:]
    check(tag in ' +-',"unexpected hunk record")
    if tag in ' -':
     check(pos<len(old) and old[pos]==body,"original hunk mismatch")
     pos+=1
    if tag in ' +':out.append(body)
    i+=1
   check(pos-begin==oldn and len(out)-newbegin==newn,"hunk sizes differ")
  out.extend(old[pos:])
  check(''.join(out).encode()==(candidate/name).read_bytes(),"candidate not exact patch output")
 return sorted(observed)

def inspect(root):
 base=root/'base-exact';candidate=root/'candidate-source'
 for name,h in BASE.items():check(sha((base/name).read_bytes())==h,"base differs "+name)
 for name,h in COMPONENT.items():check(sha((candidate/name).read_bytes())==h,"frozen component differs "+name)
 receipt=(root/'COMPONENT-RECEIPT.json').read_bytes()
 check(sha(receipt)=="9ede975aca1e8696616d7f9b104b18956e26c5e7e9e0892385049491dbe6f49d","unexpected receipt")
 r=json.loads(receipt)
 for kind in ["component-vm","component-native"]:
  check(r[kind]["exit_code"]==0 and r[kind]["stdout"]==
   "ok listed=0 picked=8 executed=8 passed=8 failed=0 skipped=0 refused=0\n","unmatched test receipt")
 # Different test counts must not be mistaken for additional provider checks.
 newcases=re.findall(r'^test "(.*?)"',(candidate/'received_tests.blood').read_text(),re.M)
 oldcases=re.findall(r'^test "(.*?)"',(base/'on-demand-wire/tests.blood').read_text(),re.M)
 check(len(newcases)==7 and len(oldcases)==1,"unexpected test inventory")
 changed=patch_exact(base,candidate,candidate/'received-negotiation.patch')
 check(changed==sorted([x for x in COMPONENT if x.endswith('/wire.blood') or x.endswith('/peer_service.blood')]),"wrong change roster")
 b=(base/'smt-live-client/peer_service.blood').read_text()
 c=(candidate/'smt-live-client/peer_service.blood').read_text()
 w=(candidate/'on-demand-wire/wire.blood').read_text()
 # Request-serving block exact. The first candidate still has the old corruption fixture.
 check(cut(b,' if !h.ready{','priv fn wait_peer')==
       cut(c,' if !h.ready{','priv fn wait_peer'),"archive serving gate or request path changed")
 check('received_reader_protocol(h.protocol,v)' in c and 'h.protocol=.Some(p)' in c and
       'protocol:if k==' not in c,"protocol selection still indexed")
 for literal in ['ONDEMAND_CONNECTIONS:u64=6','backlog:1','while !conn.is_closed()','mode:if k<2']:
  check(literal in c,"historical blocker changed; different candidate")
 wirechecks=['p!=10&&p!=11','v.protocol_version!=p','v.services!=0','v.address.is_some()',
             'v.subnetwork_id.is_some()','!v.disable_relay_tx','v.user_agent!=agent(server)',
             'v.network!=network()','Vec.filled(16,17u8)||x==Vec.filled(16,18u8)',
             'if server{v.peer_id==id(true)}','if prior.is_some(){return .None}']
 check(all(x in w for x in wirechecks),"finite profile changed")
 z=root/'BK003-source-only-checkpoint.zip'
 with zipfile.ZipFile(z) as f:
  members=f.namelist()
  check(len(members)==len(set(members))==10,"unexpected zip member roster")
  records={name:h for h,name in (line.split('  ') for line in f.read('SHA256SUMS.txt').decode().splitlines())}
  check(set(records)==set(members)-{'SHA256SUMS.txt'},"manifest roster diff")
  for name,h in records.items():check(sha(f.read(name))==h,"zip manifest diff")
  for name in ['received-negotiation.patch','received_tests.blood']:
   check(f.read(name)==(candidate/name).read_bytes(),"zip candidate mismatch")
 return {"main":MAIN,"architect_blob":ARCH,"result":"PASS",
  "exact_base_public_sha256":BASE,"component_candidate_sha256":COMPONENT,
  "patch_exact_paths":changed,"manifest_zip_members":10,"manifest_checked_bytes":9,
  "frozen_zip_sha256":sha(z.read_bytes()),
  "test_inventory":{"new_pure_groups":newcases,"existing_pure_groups":oldcases,
    "existing_recorded_vm":"8/8","existing_recorded_native":"8/8","independent_protocol_rerun":False},
  "source_findings":["Reader-supported 10/11 chosen from actual first received decoded Version; repeated Version refused",
    "Dedicated synthetic reader 17 and 18 only; server fixed 232; network/address/subnetwork/service/relay/role gates retained",
    "Complete original archive request, Pong, readiness, response and bounds path byte-identical",
    "Prior configured requester sends Version before attempting to read; actual provider native gRPC response behavior not yet verified",
    "Serial accept loop, 1 backlog, 6 total and arrival-index scheduled fixture corruption still present in this snapshot; no actual overlap proven"],
  "server_dependency_verified":"05f4b552dc4fd82f5e324ed226d650641211487379d4ca625081b37c76c6ade4",
  "scope":"Independent exact-byte source, patch, archive and receipt audit; no provider compilation, protocol run, public peer, current admission or score credit."}

if __name__=='__main__':
 arg=argparse.ArgumentParser(description=__doc__)
 arg.add_argument('reconstruction',type=Path)
 print(json.dumps(inspect(arg.parse_args().reconstruction),indent=2))
