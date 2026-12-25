#!/usr/bin/env python3
"""Reproduce input files from immutable original archive capture. Native CLI
does not embed any of these input files; only configured genesis capture."""
from pathlib import Path
import argparse,hashlib,json,re
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
h=bytes.fromhex; le=lambda n,w:n.to_bytes(w,'little')
a=json.load(open(P/'tn10-window-acquisition/source-receipt.json'))
v=json.load(open(P/'cli-replay/public-tn10-same-block/vectors.json'))
s=json.load(open(P/'tn10-sync-progress-store/oracle.json'))
n=json.load(open(P/'tn10-native-node/fixture-manifest.json'))
d=json.load(open(P/'tn10-dependency-context-driver/source-receipt.json'))
def part(name):
 f=a['fixtures'][name]; rows=[(h(v[i]['hash']),h(v[i]['header_hex']))for i in f['rows']]
 pin=h(sha(b'KBTN1001'+le(len(rows),8)+b''.join(i+le(len(r),8)+r for i,r in rows)))
 assert pin.hex()==f['source_pin']
 return pin+le(1798150300000,8)+le(len(rows),2)+b''.join(i+le(len(r),4)+r for i,r in rows)
names=['initial8','expanded78','expanded678','initial2','expanded012']
# Alternate valid roster order and subsets prove no compiled fixed order.
files={
 'initial.roster':b'KBNACQ01'+le(1,2)+part(names[0]),
 'pair.roster':b'KBNACQ01'+le(2,2)+part(names[1])+part(names[0]),
 'all.roster':b'KBNACQ01'+le(3,2)+b''.join(part(x)for x in reversed(names[:3])),
 'fork.roster':b'KBNACQ01'+le(2,2)+part('expanded012')+part('initial2'),
}
def fn(path,name):
 return next(x for x in (P/path).read_text().splitlines()if x.startswith('fn '+name+'('))
def hexes(path,name):
 return [h(x)for x in re.findall(r'unhex\(b"([0-9a-f]+)"\)',fn(path,name))]
files['reply7.wire']=hexes('tn10-window-acquisition/oracle_tests.blood','good7')[0]
files['reply0.wire']=hexes('tn10-window-acquisition/native_fixture_tests.blood','multi0')[0]
files['reply1.wire']=hexes('tn10-window-acquisition/native_fixture_tests.blood','multi1')[0]
files['reply6.wire']=hexes('tn10-window-acquisition/native_fixture_tests.blood','new_route6')[0]
bb=hexes('tn10-node-pipeline/fixtures_tests.blood','body8')
assert bb
files['body8.bin']=b'KBNBODY1'+le(len(bb),2)+b''.join(le(len(x),4)+x for x in bb)
assert sha(files['reply6.wire'])==a['rerouted6']['wire_sha256']
g=fn('tn10-local-predecessor-authority/oracle_tests.blood','actual_capture')
cap=json.load(open(P/'node-p2p-rpc-checkpoint-loopback/VERIFICATION.json'))['cases'][0]['actual_capture']
capraw=hexes('tn10-local-predecessor-authority/oracle_tests.blood','actual_capture')
assert [h(x['wire_hex'])for x in cap]==capraw
assert sha(b'KBLSTA01'+b''.join(le(len(x),8)+x for x in capraw))==n['capture_pin']
manifest={'scope':'Actual immutable original observed TN10 current partial evidence, no admitted history.',
 'files':{k:{'sha256':sha(x),'bytes':len(x)}for k,x in files.items()},
 'source_pins':{x:a['fixtures'][x]['source_pin'] for x in names},'target':n['target'],'fork_target':v[2]['hash'],'fork_checkpoint':a['fixtures']['expanded012']['checkpoint_pin'],
 'configured_genesis':n['genesis'],'full_window_genesis_pin':'296c8de068f95c44c816db490ef0cccd3341aea6dee73a4c8a8c5c35f6163a71','genesis_capture_pin':n['capture_pin'],'genesis_proof_pin':n['genesis_proof_pin'],
 'generations':s,'context_reports':{k:d['reports'][k]for k in names},'full_window_root_context_pin':d['root_context_pin'],'dependency_context_receipt_sha256':sha((P/'tn10-dependency-context-driver/source-receipt.json').read_bytes()),'source_acquisition_sha256':sha((P/'tn10-window-acquisition/source-receipt.json').read_bytes()),
 'source_progress_oracle_sha256':sha((P/'tn10-sync-progress-store/oracle.json').read_bytes()),
 'vector_projection_sha256':sha((P/'cli-replay/public-tn10-same-block/vectors.json').read_bytes())}
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--emit',type=Path);p.add_argument('--source',type=Path);o=p.parse_args()
data=json.dumps(manifest,indent=2)+'\n'
if o.check:assert data==(H/'fixture-manifest.json').read_text()
else:(H/'fixture-manifest.json').write_text(data)
if o.emit:
 for k,x in files.items():(o.emit/k).write_bytes(x)
 (o.emit/'manifest.json').write_text(data)
if o.source:
 text='namespace kaspa.tn10_native_acquisition\npriv fn unhex(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for i in 0..s.len()/2{let a=s[2*i];let b=s[2*i+1];v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move v}\n'
 text+='priv '+g+'\n'
 for name,x in [('capture_pin',h(n['capture_pin'])),('proof_pin',h(n['genesis_proof_pin'])),('full_window_pin',h(manifest['full_window_genesis_pin'])),('fixture_roster',files['initial.roster']),('fixture_pin',h(sha(files['initial.roster']))),('fixture_body',files['body8.bin'])]:
  text+=f'priv fn {name}()->Vec<u8>{{unhex(b"{x.hex()}")}}\n'
 text+=f'priv fn fixture_source()->Vec<u8>{{unhex(b"{manifest["source_pins"]["initial8"]}")}}\npriv fn fixture_target()->Vec<u8>{{unhex(b"{manifest["target"]}")}}\n'
 (o.source/'native_fixture.blood').write_text(text)
print('Verified actual canonical source input rosters, routed responses and body; outer pins and original source pins match.')
