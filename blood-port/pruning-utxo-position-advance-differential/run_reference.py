#!/usr/bin/env python3
from pathlib import Path
import argparse,json,hashlib,subprocess,os,struct
from stage_reference import stage
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def compare(out):
 f=json.loads((H/'FIXTURES.json').read_text());raw=(out/'result.bin').read_bytes();assert raw[:8]==b'KBPPRO01';p=8
 def u():
  nonlocal p
  assert p+8<=len(raw);q=struct.unpack_from('<Q',raw,p)[0];p+=8;return q
 def h():
  nonlocal p
  assert p+32<=len(raw);q=raw[p:p+32].hex();p+=32;return q
 assert u()==len(f['edges']);trace=[]
 for e in f['edges']:
  row,st,ph,rt,ops=u(),h(),h(),h(),u();assert (row,st,ph,rt,ops)==(e['child'],e['state'],e['physical'],e['after'],e['operations']);trace.append(dict(row=row,state=st,physical=ph,root=rt,ops=ops))
 prefix=sha(raw[:p]);fails=[];route=f['route'];mid=f['cuts'][0];n=f['cuts'][1]
 for at in [0,2,mid,mid+3,n-1]:
  a,b,c,d=u(),u(),u(),u();assert (a,b,c,d)==(at,route[at],route[at+1],n-at);fails.append(dict(before_write=at,persisted_row=b,attempted_cache_row=c,resumed_steps=d))
 stop,ibd=u(),u();assert stop==ibd==route[mid+1];assert raw[p:]==b'\x01\x01\x01'
 return dict(scope='Actual independent original selected past roots and exact original Rust pruning processor/store in-memory batch/position differential; no actual RocksDB/current or runtime status authority',result_sha256=sha(raw),trace_sha256=prefix,selected_steps=n,first_leg=mid,second_leg=n-mid,added=f['added'],removed=f['removed'],operations=f['operations'],failpoints=fails,interrupted_row=stop,depth_refusal=True,missing_diff_before_write=True,corrupt_trusted_diff_writes_before_terminal_root_panic=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--fixture',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();o=x.stage.resolve();assert sha((x.fixture/'reference.txt').read_bytes())==json.loads((H/'FIXTURES.json').read_text())['reference_input_sha256']
 stage(o,False)
 subprocess.run([str(x.rustc.resolve()),'--edition=2024','-A','private_interfaces','-C','opt-level=1','-C','debuginfo=0',str(o/'reference.rs'),'-o',str(o/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 subprocess.run([str(o/'reference'),str(x.fixture/'reference.txt'),str(o/'result.bin')],check=True)
 r=compare(o);d=json.dumps(r,sort_keys=True,indent=2)+'\n';p=H/'RUST-REFERENCE.json'
 if x.write:p.write_text(d)
 else:assert d==p.read_text()
 print('PASS original 135 exact per-step root/physical traces',r['trace_sha256'],'output',r['result_sha256'])
