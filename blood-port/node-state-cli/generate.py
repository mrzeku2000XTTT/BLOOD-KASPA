#!/usr/bin/env python3
"""Extract fixed public offline fixture from independently generated service
vectors, retaining only required runtime fixture constants."""
from pathlib import Path
import sys, subprocess, argparse, re, json, hashlib
HERE=Path(__file__).resolve().parent
UP=HERE.parent/'node-state-replay-service'
subprocess.run([sys.executable,str(UP/'generate.py'),'--check'],check=True)
src=(UP/'fixture_tests.blood').read_text()
manifest=json.loads((UP/'fixture-manifest.json').read_text())
def line(name):
    return re.search(rf'^fn {name}\(\).*?$' ,src,re.M).group(0)
def raw(name):
    return bytes(map(int,re.search(r'\{\[(.*?)\]\}',line(name)).group(1).split(',')))
runtime=['root_0','root_2','rows_0','both_digest','expected_request','expected_request_digest']
tests=['expected_initial_snapshot','expected_final_snapshot','expected_inverse_snapshot',
    'expected_initial_status','expected_final_status','expected_inverse_status']
runtime_text='// Fixed public fixture; generated from independent historical witness model.\nnamespace kaspa.node_state_cli\n\n'+'\n\n'.join(line(n) for n in runtime)+'\n'
test_text='// Independent expected physical/status vectors; no actual output generated here.\nnamespace kaspa.node_state_cli\n\n'+'\n\n'.join(line(n) for n in tests)+'\n'
vectors={'intent_digest':manifest['intent_digest'],'source_sha256':manifest['public_fixture_sha256']}
for n in tests+['expected_request']:
    v=raw(n)
    assert hashlib.sha256(v).hexdigest()==manifest['vectors'][n.removeprefix('expected_')]['sha256']
    vectors[n.removeprefix('expected_')]=v.hex()
assert raw('expected_request_digest').hex()==manifest['intent_digest']
files={'fixture.blood':runtime_text,'vector_tests.blood':test_text,'smoke-vectors.json':json.dumps(vectors,indent=2)+'\n'}
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args()
for name,data in files.items():
    path=HERE/name
    if args.check:
        if path.read_text()!=data:raise SystemExit('fixture drift '+name)
    else:path.write_text(data)
print('fixed public fixture and independent exact state/status vectors verified')
