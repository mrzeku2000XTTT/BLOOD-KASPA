#!/usr/bin/env python3
"""Exact independent p206 compact proof / trusted metadata / imported-state wire witnesses."""
from pathlib import Path
import argparse,sys,runpy,subprocess,hashlib,json,shutil
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent
sys.dont_write_bytecode=True
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path,required=True);o=a.parse_args();o.emit.mkdir(parents=True,exist_ok=True)
sha=lambda b:hashlib.sha256(b).digest();le=lambda n:int(n).to_bytes(8,'little')
# Independent prior compact descriptor/protoc definitions; return the exact
# generated frames in addition to the existing original receipt, no prior edits.
p=P/'archive-compact-pruning-proof-wire/generate.py';txt=p.read_text().split('a,pa=one(206,657,None,91)')[0]
assert txt.count('return r,result')==1
g={'__file__':str(p)}
orig=sys.argv;sys.argv=[str(p),'--protoc',shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13')];exec(compile(txt.replace('return r,result','return r,result,frames'),str(p),'exec'),g);sys.argv=orig
_,proof,proofs=g['one'](206,657,None,91)
assert proof==json.loads((p.parent/'source-receipt.json').read_text())['actual'][0]
# Frozen trusted replay source independent original oracle, no prior writes.
t=P/'archive-trusted-witness-loopback';subprocess.run([sys.executable,str(t/'generate.py'),'--emit',str(o.emit/'trusted')],check=True,timeout=300)
trusted=json.loads((t/'FIXTURES.json').read_text());actual=json.loads((t/'ACTUAL-TRUSTED.json').read_text())
assert sha((t/'ACTUAL-TRUSTED.json').read_bytes()).hex()=='fe4ac4bf13830d9a96e83c1158060e356246fa39f302d529fcd7097eb0a252bf'
source=(o.emit/'trusted/archive.bin').read_bytes();plan=(o.emit/'trusted/plan.bin').read_bytes();trustwire=(o.emit/'trusted/producer11.bin').read_bytes()
assert sha(source).hex()==g['actual_pin'].hex()==trusted['pins']['archive_sha'] and sha(plan).hex()==trusted['pins']['plan_sha']
assert trustwire[:8]==b'KBTRWP01';pos=16;trust=[]
for _ in range(int.from_bytes(trustwire[8:16],'little')):
 n=int.from_bytes(trustwire[pos:pos+8],'little');pos+=8;trust.append(trustwire[pos:pos+n]);pos+=n
assert pos==len(trustwire) and trust==[bytes.fromhex(x['wire_hex']) for x in actual['events'] if x['direction']=='recv']
# Exact p206 reconstructed original accepted-past UTXO row wire. This invokes
# earlier independent historical authority/checkpoint generator --check only.
u=P/'archive-pruning-checkpoint-lifecycle/generate.py';sys.argv=[str(u),'--check'];f=runpy.run_path(str(u));sys.argv=orig
chunk=f['chunk'];r=f['receipt'];assert len(chunk)==18361 and sha(chunk).hex()==r['canonical_chunk_sha256']=='fe1544d21548bba2cff15a756b71de5cc2ee255d00603c3be1be476144cc1d8c' and r['row_count']==198 and r['root']==proof['point_root']
# Native typed digest uses sorted raw fixed-width keys and exact UTXO
# canonical MuHash preimages, distinct from actual variable DB key order.
rawrows=sorted([x[2] for x in f['phy']],key=lambda x:x[:36]);assert len(rawrows)==198 and len(set(x[:36]for x in rawrows))==198
state_digest=sha(le(198)+b''.join(le(len(x))+x for x in rawrows)).hex()
helper=runpy.run_path(str(P/'archive-ibd-witness-loopback/generate.py'),run_name='pruning_bundle_oracle')
env=helper['env'];fld=helper['fld'];q=helper['q'];point=bytes.fromhex(proof['point_id'])
utxo=[env(25,chunk),env(34)]
req48=g['pack']('request_id: 91 requestPruningPointProof {}');req40=g['pack']('requestPruningPointAndItsAnticone {}');req44=g['pack']('requestPruningPointUTXOSet { pruningPointHash {bytes:'+q(point)+'} }')
assert req48==env(48,req=91) and req40==env(40) and req44==env(44,fld(1,fld(1,point)))
raw=[('send',req48)]+[('recv',b)for b in proofs]+[('send',req40)]+[('recv',b)for b in trust]+[('send',req44)]+[('recv',b)for b in utxo]
v=runpy.run_path(str(P/'archive-ibd-witness-loopback/verify_live.py'),run_name='pruning_bundle_envelope')
events=[]
for direct,b in raw:
 field,ri,rs,_=v['envelope'](b);events.append(dict(direction=direct,field=field,request_id=ri,response_id=rs,wire_sha256=sha(b).hex(),wire_bytes=len(b)))
assert len(events)==317 and [x['field']for x in events if x['direction']=='send']==[48,40,44]
pin=sha(b'KBPBUN01'+sha(source)+sha(plan)+point+le(len(raw))+b''.join(bytes([0 if direction=='send'else 1])+le(len(b))+sha(b) for direction,b in raw)).hex()
pins={'source_pin':sha(source).hex(),'trust_plan_pin':sha(plan).hex(),'proof_pin':proof['wire_pin'],'descriptor_pin':proof['descriptor'],'geometry_pin':proof['geometry'],'cover_pin':trusted['pins']['cover_sha'],'point_pin':proof['point_id'],'root_pin':proof['point_root'],'sequence_pin':proof['point_sequence'],'utxo_chunk_pin':sha(chunk).hex(),'state_pin':state_digest,'bundle_pin':pin}
doc=dict(scope='Original archive Custom450 complete-known skip-PoW p206, actual reference wire source plan not recorded historical traffic or current authority',pins=pins,point=206,relay=657,route=91,proof_frames=256,proof_refs=471,proof_unique=175,trusted_frames=56,metadata=77,full_blocks=7,tail=43,utxo_rows=198,utxo_chunks=1,utxo_wire_chunk_bytes=len(chunk),app_events=events,source_prior_trusted_actual=sha((t/'ACTUAL-TRUSTED.json').read_bytes()).hex())
pintext='namespace kaspa.archive_pruning_bundle\n'+''.join(f'priv fn {k}()->Vec<u8>{{{list(bytes.fromhex(x))}}}\n' for k,x in pins.items())
for p,val in [(D/'common/pins.blood',pintext),(D/'FIXTURES.json',json.dumps(doc,indent=2)+'\n')]:
 if o.write:p.write_text(val)
 else:assert p.read_text()==val,p
for n,b in [('archive.bin',source),('plan.bin',plan),('producer-trusted.bin',trustwire),('producer-utxo.bin',chunk)]: (o.emit/n).write_bytes(b)
# Producer proof is generated by native codec over source instead of given
# reconstructed response file. Independent oracle proof bytes excluded inputs.
shutil.rmtree(o.emit/'trusted')
print('independent 317 exact wire events, p206 compact proof/trusted/198 UTXO, one linked archive-only source',flush=True)
