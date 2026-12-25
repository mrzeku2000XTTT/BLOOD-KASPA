"""Repackage original independently pinned v11 genesis proof captures only."""
from pathlib import Path
import argparse,json,hashlib,struct
H=Path(__file__).resolve().parent
def gen(source):
 r=source/'blood-port/peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json'
 assert hashlib.sha256(r.read_bytes()).hexdigest()=='f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'
 j=json.loads(r.read_text())
 assert j['reference_commit']=='2607c4629fe3eddad4e957247c6955358fc96e04' and j['protocol']==11 and j['proof_route']==71
 f=[]
 for row in j['frames']:
  w=bytes.fromhex(row['wire_hex']);assert hashlib.sha256(w).hexdigest()==row['wire_sha256']
  if row['field'] in (64,65):f.append(w)
 assert len(f)==252 and [row['field']for row in j['frames'][:252]]==[64]*251+[65]
 raw=b'KBPTERM1'+struct.pack('<HI',11,71)+bytes.fromhex(j['configured_genesis'])+struct.pack('<H',len(f))+b''.join(struct.pack('<I',len(w))+w for w in f)
 return raw
def stage(source,ws,out):
 raw=gen(source);out.write_bytes(raw)
 # Generate test-only replay from exact public bytes. Fixture never linked
 # into the normal executable, whose data source is a pinned input file.
 text='namespace kaspa.tn10_native_acquisition\npriv fn exact_proof_bundle()->Vec<u8>{\n let b=b"'+raw.hex()+'"\n let v:Vec<u8>=[]\n for i in 0..b.len()/2{let a=b[i*2];let c=b[i*2+1];v.push((if a<58{a-48}else{a-87})*16+(if c<58{c-48}else{c-87}))};v\n}\n'
 text+='test "vm actual historical proof wire complete but not authority" {\n let a=exact_proof_bundle();\n let .Ok(r)=replay_terminal(a,sha(a)) else{assert false;return}\n assert kaspa.pruningwire.proof_chunks(r)==251&&kaspa.pruningwire.proof_refs(r)==251&&!kaspa.pruningwire.proof_import_allowed(r)\n let headers=kaspa.pruningwire.proof_headers(r);assert headers.len()==1&&headers[0].hash==kaspa.pruningwire.proof_point(r)\n assert select_blocker(headers[0].hash,headers[0].hash,Vec.filled(32,2u8)) is .LocalGenesisCannotAdvance\n let altered=a.clone();altered[14]^=1\n assert replay_terminal(altered,sha(altered)) is .Err(.IncompleteWire)\n}\n'
 (ws/'native-acquire/actual_terminal_fixture_tests.blood').write_text(text)
 print(len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('workspace',type=Path);p.add_argument('output',type=Path);a=p.parse_args();stage(a.source,a.workspace,a.output)
