"""Prior exact observed genesis bytes and compact physical manifest contract.
Read only prior fixture receipts; no network and no source file writes."""
from pathlib import Path
import hashlib,json,argparse,types,sys
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda x:hashlib.sha256(x).hexdigest()
def gen(out=None,write=False):
 q=P/'genesis-wire-pruning-authority/generate.py';src=q.read_text()
 # Exact prior independent validation/extraction prefix, not its fixture
 # file-writing tail. Executes only prior deterministic read-only logic.
 part=src[:src.index('def b(x):')]
 g={'__file__':str(q),'__name__':'prior_genesis_extraction'};exec(compile(part,str(q),'exec'),g)
 raw=b'KBGPW001'+g['le'](11)+g['le'](71)+b''.join(g['le'](len(x))+b''.join(map(g['blob'],x))for x in g['groups'])
 assert sha(raw)==g['pin'].hex()=='5d6cf5a03ffa4612bc9c9c833af2455495e5be8aed3bd47c0549b4b9d88fe39b'
 if out:(out/'genesis-capture.bin').write_bytes(raw)
 prior=json.load(open(P/'tn10-unified-compacted-evidence/VERIFICATION.json'));o=json.load(open(P/'tn10-compacted-evidence-store/oracle.json'));b=json.load(open(P/'tn10-public-capture32-adapter/fixture-manifest.json'));c=json.load(open(P/'tn10-current-pruning-predecessor-contract/FIXTURES.json'))
 f=prior['final'];x=o['generations'][-1];cur=c['cases'][0]
 assert all(f[k]==v for k,v in x.items() if k in f) and x['source']==cur['pin'] and x['target']==cur['relay_id']
 assert x['visible']==32 and x['evidence']==78 and x['isolated']==32
 r=dict(scope='Previous actual compact persisted candidate evidence only, separate original local native configured genesis state and genuine prior isolated wire proof. Both stores read-only.',roster_sha256=o['roster_sha256'],reference_pin=b['reference_pin'],compact_final=x,compact_files=prior['files'],native_state_readiness=prior['native_old_current_readiness'],exact_observed_contract=cur,genesis_capture_sha256=sha(raw),genesis_capture_bytes=len(raw))
 p=H/'FIXTURES.json';d=json.dumps(r,sort_keys=True,indent=2)+'\n'
 if write:p.write_text(d)
 else:assert p.read_text()==d
 print('Exact original compact final and prior actual genesis capture',x['compact_digest'],sha(raw),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--emit',type=Path);a.add_argument('--write',action='store_true');o=a.parse_args()
 if o.emit:o.emit.mkdir(parents=True,exist_ok=True)
 gen(o.emit,o.write)
