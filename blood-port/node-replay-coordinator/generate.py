#!/usr/bin/env python3
"""Independent public TN10 body/slot and historical signed replay evidence.
Never substitutes the synthetic historical context for actual source header."""
from pathlib import Path
import sys, subprocess, runpy, json, re, hashlib, struct, argparse
HERE=Path(__file__).resolve().parent
AD=HERE.parent/'block-admission-pipeline'
PL=HERE.parent/'node-state-plan-validation'
subprocess.run([sys.executable,str(AD/'generate.py'),'--check'],check=True)
subprocess.run([sys.executable,str(PL/'generate.py'),'--check'],check=True)
same=runpy.run_path(str(HERE.parent/'cli-replay'/'smoke_same_block.py'),run_name='same_ref')
rows=same['check']()
source=json.loads((HERE.parent/'cli-replay'/'public-tn10-same-block'/'source.json').read_text())['blocks']
body=runpy.run_path(str(HERE.parent/'block-body-validation'/'generate.py'),run_name='body_ref')
wire=runpy.run_path(str(HERE.parent/'consensus-replay-orchestrator'/'generate.py'),run_name='wire_ref')['wire']
def arr(v):return '['+','.join(map(str,v))+']'
txt='// Offline public same-block fixture and original linked historical replay reference.\nnamespace kaspa.node_coordinator\n\n'
for i in (0,1,2):
    v=rows[i];h=source[i]['header']
    txt+=f'''fn public_{i}()->Fixture {{
    Fixture {{pre:{arr(bytes.fromhex(v['header_hex']))},identity:{arr(bytes.fromhex(v['hash']))},body:[{','.join(arr(bytes.fromhex(t)) for t in v['tx_preimages'])}],
        root:{arr(bytes.fromhex(v['root']))},utxo:{arr(bytes.fromhex(h['utxoCommitment']))},now_ms:{v['now_ms']},daa:{h['daaScore']}}}
}}
'''
# Actual non-coinbase slot from the public committed body. Its standard
# multi-input signature context is NOT independently claimed available.
t=same['transaction'](source[0]['transactions'][1])
victim=body['full'](t);assert victim.hex()==rows[0]['tx_preimages'][1]
tid=body['txid'](t);full=body['blake'](victim,b'TransactionHash')
assert full.hex()==source[0]['transactions'][1]['verboseData']['hash']
for name,v in [('slot_wire',wire(t)),('slot_id',tid),('slot_full',full)]:
    txt+=f'fn {name}()->Vec<u8>{{{arr(v)}}}\n'
# History grouping is an independent alternative, not the TN10 source ID.
p=(PL/'fixture_tests.blood').read_text()
for n in ('rows_0','root_0','root_2','v_s0','v_rb','v_db','v_z0','v_zb','v_both_digest','v_r1','v_d1'):
    txt+=re.search(rf'^fn {n}\(\).*?$',p,re.M).group(0)+'\n'
def a(name):return bytes(map(int,re.search(rf'fn {name}\(\)->Vec<u8>\{{\[(.*?)\]\}}',p).group(1).split(',')))
digest=a('v_db');review=a('v_both_digest')
r=b'BRNODE01\x01\x01\x00'+digest+review+bytes(8)
rd=hashlib.blake2b(r,digest_size=32,key=b'BloodNodeCoordinatorV1').digest()
txt+=f'fn historical_review_bytes()->Vec<u8>{{{arr(r)}}}\nfn historical_digest()->[u8;32]{{{arr(rd)}}}\n'
manifest=json.dumps(dict(source_sha256=hashlib.sha256((HERE.parent/'cli-replay'/'public-tn10-same-block'/'source.json').read_bytes()).hexdigest(),
    public_blocks=[dict(hash=rows[i]['hash'],body_root=rows[i]['root'],utxo=source[i]['header']['utxoCommitment'],tx_count=rows[i]['transaction_count']) for i in (0,1,2)],
    actual_slot=dict(ordinal=1,id=tid.hex(),full_hash=full.hex(),wire_sha256=hashlib.sha256(wire(t)).hexdigest()),
    historical_mode=dict(review_length=len(r),review_digest=rd.hex(),source_fixture=json.loads((PL/'fixture-manifest.json').read_text())['source_sha256'])),indent=2)+'\n'
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
for name,data in [('fixture_tests.blood',txt),('fixture-manifest.json',manifest)]:
    file=HERE/name
    if args.check:
        if file.read_text()!=data:raise SystemExit('fixture drift '+name)
    else:file.write_text(data)
print('independent actual TN10 source slot + separately scoped historical coordinator review verified')
