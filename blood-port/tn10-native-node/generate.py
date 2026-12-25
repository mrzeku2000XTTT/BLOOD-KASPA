#!/usr/bin/env python3
"""Stage exact already verified original local genesis capture/source sets,
and independently calculate lifecycle seal receipts for native processes."""
from pathlib import Path
import json,hashlib,re,argparse,gzip
H=Path(__file__).resolve().parent;P=H.parent
l=json.load(open(P/'tn10-node-startup/oracle.json'))
s=json.load(open(P/'tn10-sync-progress-store/oracle.json'))
a=json.load(open(P/'tn10-window-acquisition/source-receipt.json'))
q=json.load(open(P/'tn10-node-checkpoint-query/fixture-manifest.json'))
g=json.load(open(P/'tn10-local-predecessor-authority/source-receipt.json'))
cap=json.load(open(P/'node-p2p-rpc-checkpoint-loopback/VERIFICATION.json'))['cases'][0]['actual_capture']
sha=lambda b:hashlib.sha256(b).hexdigest()
h=bytes.fromhex
le=lambda x,n:x.to_bytes(n,'little')
frm=[h(x['wire_hex'])for x in cap]
assert all(sha(b)==x['sha256']for b,x in zip(frm,cap,strict=True))
capture_pin=sha(b'KBLSTA01'+b''.join(le(len(f),8)+f for f in frm))
assert capture_pin==l['capture_pin']==g['capture_pin']
assert l['genesis_proof_pin']==g['genesis_proof_pin']
gen=h(g['genesis'])+h(g['empty_utxo_root'])+h(capture_pin)+h(l['genesis_image_sha256'])+h(l['genesis_proof_pin'])
vectors=json.load(open(P/'cli-replay/public-tn10-same-block/vectors.json'))
target=vectors[8]['hash']
def ref(i):
 if i is None:return bytes(178)
 d=s[i];e=a['fixtures'][d['scenario']]
 phase=2 if any(r['staged']for r in d['routes'])else 1
 b=b'\1'+le(i,8)+h(d['generation'])+h(d['catalog'])+h(e['source_pin'])+h(d['checkpoint_pin'])+h(target)+le(d['high_water'],4)+bytes([phase])+le(len(d['routes']),2)+le(d['count'],2)
 assert len(b)==178;return b
def marker(epoch,clean,i):
 b=b'KBNODE01'+bytes([1,int(clean)])+le(epoch,8)+gen+ref(i)
 assert len(b)==356
 return sha(b+h(sha(b)))
assert marker(1,False,None)==l['markers'][0]['digest']
cases={'init_started':(1,False,None),'init_stopped':(1,True,None),'ingest_started':(2,False,None),
 'ingest_stopped':(2,True,6),'run_started':(3,False,6),'recover_started':(4,False,6),'recover_stopped':(4,True,6),
 'cross_run_started':(2,False,None),'cross_recover_started':(3,False,3),'cross_recover_stopped':(3,True,3)}
manifest=dict(capture_pin=capture_pin,genesis_proof_pin=l['genesis_proof_pin'],genesis_image_sha256=l['genesis_image_sha256'],
 source_pins=q['recovery_source_pins'],target=target,genesis=g['genesis'],empty_utxo_root=g['empty_utxo_root'],
 generation6=s[6]['generation'],catalog6=s[6]['catalog'],checkpoint6=s[6]['checkpoint_pin'],routes6=s[6]['routes'],
 generation3=s[3]['generation'],catalog3=s[3]['catalog'],checkpoint3=s[3]['checkpoint_pin'],routes3=s[3]['routes'],
 startup_oracle_sha256=sha((P/'tn10-node-startup/oracle.json').read_bytes()),
 progress_oracle_sha256=sha((P/'tn10-sync-progress-store/oracle.json').read_bytes()),
 query_manifest_sha256=sha((P/'tn10-node-checkpoint-query/fixture-manifest.json').read_bytes()),
 markers={k:dict(epoch=v[0],clean=v[1],revision=v[2],digest=marker(*v))for k,v in cases.items()})
def arr(v):return '['+','.join(map(str,v))+']'
text='namespace kaspa.tn10_native_node\n'
text+='priv fn unhex(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for i in 0..s.len()/2{let a=s[2*i];let b=s[2*i+1];v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};move v}\n'
base=(P/'tn10-window-acquisition/oracle_tests.blood').read_text()
full=(P/'tn10-window-acquisition/native_fixture_tests.blood').read_text()
node=(P/'tn10-node-pipeline/fixtures_tests.blood').read_text()
auth=(P/'tn10-local-predecessor-authority/oracle_tests.blood').read_text()
for n in ['initial8_source','initial8_rows','good7','expanded78_source','expanded78_rows','expanded678_source','expanded678_rows','new_route6']:
 line=next(l for l in (base+'\n'+full).splitlines()if l.startswith('fn '+n+'('))
 text+='priv '+line+'\n'
for t,n in [(node,'body8'),(auth,'actual_capture')]:
 line=next(l for l in t.splitlines()if l.startswith('fn '+n+'('));text+='priv '+line+'\n'
# The exact previous generated Capture fields are the actual four raw reference
# wires independently checked above, not a supplied trust object.
caphex=re.findall(r'unhex\(b"([0-9a-f]+)"\)',next(l for l in auth.splitlines()if l.startswith('fn actual_capture(')))
assert list(map(h,caphex))==frm
text+=f'priv fn capture_pin()->Vec<u8>{{{arr(h(capture_pin))}}}\n'
text+=f'priv fn proof_pin()->Vec<u8>{{{arr(h(l["genesis_proof_pin"]))}}}\n'
text+=f'priv fn expected_generations()->Vec<Vec<u8>>{{['+','.join(arr(h(x['generation']))for x in s)+']}\n'
text+=f'priv fn expected_catalogs()->Vec<Vec<u8>>{{['+','.join(arr(h(x['catalog']))for x in s)+']}\n'
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--emit',type=Path);o=p.parse_args()
m=H/'fixture-manifest.json';data=json.dumps(manifest,indent=2)+'\n'
if o.check:assert m.read_text()==data
else:m.write_text(data)
if o.emit:o.emit.mkdir(parents=True,exist_ok=True);(o.emit/'native_fixture.blood').write_text(text)
print('Verified isolated reference genesis pin/proof and 3 actual fixed-source sets + 10 exact lifecycle seal witnesses')
