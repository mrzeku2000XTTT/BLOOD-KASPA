#!/usr/bin/env python3
"""Reuse independently verified pinned public Go-reference chain fixtures.
Transform only namespace and direct type references, verify exact source first.
"""
from pathlib import Path
import argparse, subprocess, re, hashlib, struct, json, sys
HERE=Path(__file__).resolve().parent
UP=HERE.parent/'consensus-chain-replay'
subprocess.run([sys.executable,str(UP/'generate.py'),'--check'],check=True)
src=(UP/'fixture_tests.blood').read_text()
s=src.replace('namespace kaspa.chain_replay','namespace kaspa.replay_persistence').replace('Step {','kaspa.chain_replay.Step {')
manifest=json.loads((UP/'fixture-manifest.json').read_text())
out={}
for label,cp,ri in [('first',2,1),('second',3,2),('both',3,2)]:
    raw=bytes(int(x) for x in re.search(rf'fn {label}_bytes\(\)->Vec<u8>\{{\[(.*?)\]\}}',src).group(1).split(','))
    digest=hashlib.blake2b(raw,key=b'BloodChainReplayV1',digest_size=32).digest()
    assert digest.hex()==manifest['chain_receipts'][label]['digest']
    marker=b'BRCPERSIST01'+bytes([cp])*32+bytes.fromhex(manifest['roots'][ri])+struct.pack('<Q',len(raw))+digest+raw
    out[label]={'length':len(marker),'sha256':hashlib.sha256(marker).hexdigest(),'digest':digest.hex()}
    s+='\nfn '+label+'_marker_bytes()->Vec<u8>{['+','.join(map(str,marker))+']}\n'
js=json.dumps(dict(source_fixture_sha256=hashlib.sha256(src.encode()).hexdigest(),public_source_sha256=manifest['source_sha256'],markers=out),indent=2)+'\n'
ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args()
for filename,raw in [('fixture_tests.blood',s),('fixture-manifest.json',js)]:
    p=HERE/filename
    if args.check:
        if p.read_text()!=raw: raise SystemExit('fixture drift: '+filename)
    else:p.write_text(raw)
print('verified independent published-witness fixture, exact marker encodings')
