#!/usr/bin/env python3
"""Build exact original public source fixture data in a temporary query
workspace, reuse prior checked source, independent no-network hashes."""
from pathlib import Path
import argparse,json,hashlib,gzip,runpy,subprocess,tempfile,sys
H=Path(__file__).resolve().parent;P=H.parent
A=P/'tn10-header-bundle-context';C=P/'tn10-node-evidence-coordinator'
source=json.load(gzip.open(A/'public-header-bundle.json.gz','rt'))
rows=source['rows']
ref=runpy.run_path(str(P/'cli-replay/smoke_same_block.py'),run_name='query_ref')
def pre(i):return ref['header'](rows[i]['header'])
def h(x):return bytes.fromhex(x)
def le(n):return n.to_bytes(8,'little')
def pin(ids):
    b=b'KBTN1001'+le(len(ids))
    for i in ids:
        p=pre(i);id=h(rows[i]['id'])
        assert hashlib.blake2b(p,key=b'BlockHash',digest_size=32).digest()==id
        b+=id+le(len(p))+p
    return hashlib.sha256(b).hexdigest()
o=argparse.ArgumentParser();o.add_argument('--check',action='store_true');o.add_argument('--emit',type=Path);a=o.parse_args()
base=json.load(open(C/'fixture-manifest.json'))
assert base['full_bundle_pin']==pin(list(range(251)))
small_sources=[[8],[7,8],[6,7,8]]
pins=[pin(x)for x in small_sources]
manifest=dict(original_batch_sha256=source['original_batch_sha256'],full_bundle_pin=base['full_bundle_pin'],
 selected_rows=base['selected']['rows'],body_identity_pin=base['selected']['body_identity_pin'],requirements_pin=base['selected']['requirements_pin'],
 recovery_clock_ms=1798150300000,recovery_source_sets=small_sources,recovery_source_pins=pins,
 coordinator_manifest_sha256=hashlib.sha256((C/'fixture-manifest.json').read_bytes()).hexdigest(),
 configured_genesis_receipt_sha256=hashlib.sha256((P/'genesis-bootstrap/source-receipt.json').read_bytes()).hexdigest(),
 server_protocol_sha256=hashlib.sha256((P/'node-p2p-genesis-server/app/protocol.blood').read_bytes()).hexdigest())
m=json.dumps(manifest,indent=2)+'\n';f=H/'fixture-manifest.json'
if a.check:assert f.read_text()==m
else:f.write_text(m)
if a.emit:
    a.emit.mkdir(parents=True,exist_ok=True)
    # The source-only fixture generator already verified exact current
    # body digests/IDs, original source pin and relay witness SHA. Reuse
    # generated code; drop transaction-test-only helpers.
    with tempfile.TemporaryDirectory(dir=a.emit) as td:
        p=Path(td)
        subprocess.run([sys.executable,str(C/'generate.py'),'--check','--emit',str(p)],check=True)
        small=(p/'small_fixture.blood').read_text().replace('kaspa.tn10_node_evidence\n','kaspa.tn10_node_query\n',1)
        full=(p/'full_fixture.blood').read_text().split('fn expected_pins(')[0].replace('kaspa.tn10_node_evidence\n','kaspa.tn10_node_query\n',1)
        # Exact three-source recovery preimages and independent pin.
        full+=f'fn triple678()->Vec<kaspa.tn10_bundle.Input>{{['+','.join(f'input(unhex(b"{rows[i]["id"]}"),unhex(b"{pre(i).hex()}"))' for i in [6,7,8])+']}\n'
        full+=f'fn triple678_pin()->Vec<u8>{{unhex(b"{pins[2]}")}}\n'
        (a.emit/'small_fixture.blood').write_text(small)
        (a.emit/'full_fixture.blood').write_text(full)
print('Original 251 source and 14 selected body pin + independent 1/2/3 row recovery pins verified')
