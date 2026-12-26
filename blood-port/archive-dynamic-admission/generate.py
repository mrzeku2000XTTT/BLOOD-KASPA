#!/usr/bin/env python3
"""Independent original chronological authority and only local row319 complement.
No remotely requested header/body payload in this input. Read only after
actual dynamic acquisition succeeds. Local receiver request inputs unchanged."""
from pathlib import Path
import argparse,hashlib,gzip,json,runpy,sys,shutil,subprocess
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex;le=lambda n:int(n).to_bytes(8,'little')
def generate():
 d=runpy.run_path(str(P/'archive-live-dynamic-receiver/generate.py'),run_name='dynamic_source_helpers');ap=d['AP'];assert sha(ap.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970';smt=d['smt'];encode_tx=d['encode_tx'];pr=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert pr
 with gzip.open(ap,'rt')as f:cfg=json.loads(next(f));rows=[json.loads(next(f))for _ in range(321)]
 assert cfg['skip_proof_of_work'];hs=[r['header']for r in rows];ids=[hx(h['hash'])for h in hs];assert len(set(ids))==321;byid={ii:i for i,ii in enumerate(ids)};canon=[smt.canon(h)for h in hs];assert all(hashlib.blake2b(c,key=b'BlockHash',digest_size=32).digest()==i for c,i in zip(canon,ids))
 past=[]
 for i,h in enumerate(hs):
  parents=[byid[hx(x)]for x in h['parentsByLevel'][0]]if h['parentsByLevel']else [];assert all(x<i for x in parents);p={i}
  for j in parents:p|=past[j]
  past.append(p)
 expected=json.loads((P/'archive-live-dynamic-receiver/FIXTURES.json').read_text());r=expected['expected'];assert r['point']==ids[206].hex() and r['known']==ids[211].hex() and r['high']==ids[320].hex();assert set(expected['header_order'])==past[320]-past[211] and set(expected['body_order'])==set(range(212,321))-{319};assert 319 not in past[320] and expected['known_echo']==[207,208,210,209]
 # Only separate independent original nonancestor row319 body, supplied
 # after transport. 321-ID chronological roster is identity-only, not raw
 # canonical remote headers or response bodies.
 b=smt.pack('BlockBodyMessage',' '.join('transactions {'+encode_tx(t)+'}'for t in rows[319]['transactions']),pr);ch=canon[319];extra=b'KBDARC01'+le(len(ids))+b''.join(ids)+le(319)+le(len(ch))+ch+le(len(b))+b
 # Existing independent typed rows oracle, read-only prefix. No native
 # output or repeated full 5000-row replay.
 later=P/'historical-transaction-replay-later'
 if not (later/'source-receipt.json').exists():subprocess.run([sys.executable,str(later/'materialize.py')],check=True,timeout=600)
 prev=P/'archive-history-bridge/generate.py';g={'__file__':str(prev)};exec(compile(prev.read_text().split('rows=(0,211,')[0],str(prev),'exec'),g)
 checkpoints={str(i):dict(id=ids[i].hex(),root=hs[i]['utxoCommitment'],sequence=hs[i]['acceptedIdMerkleRoot'],count=len(g['states'][i]),pin=g['cp'](i).hex())for i in (211,319,320)}
 diff=g['diff'](211,320);assert (diff['remove'],diff['add'],diff['same_key_updates'])==(11,230,0)
 point=dict(id=ids[206].hex(),root=hs[206]['utxoCommitment'],sequence=hs[206]['acceptedIdMerkleRoot'],count=198)
 rec=dict(scope='Original independent archive-only dynamic receipt assembly, no current or trusted pruning adoption',local_prefix_pin=expected['source_sha'],supplement_sha256=sha(extra),supplement_bytes=len(extra),id_roster_count=321,local_extra_row=319,local_extra_header_sha256=sha(ch),local_extra_body_sha256=sha(b),actual_remote_rows_expected=108,actual_remote_header_rows_expected=112,local_echo_rows=expected['known_echo'],body_order=expected['body_order'],header_order=expected['header_order'],point=point,checkpoints=checkpoints,expected_diff=diff,selected_path=g['selected'](320)[g['selected'](320).index(211):],graph_pin=r['graph'],body_pin=r['body'],local_original_prefix_rows=211,local_extra_rows=1,original_body_rows=320,prior_full_checkpoint_receipt_sha256=sha((P/'archive-history-bridge/fixture-manifest.json').read_bytes()),dynamic_fixture_sha256=sha((P/'archive-live-dynamic-receiver/FIXTURES.json').read_bytes()))
 # Domain bind exact actual graph/body provenance to independent complete
 # original source and reversible typed checkpoint diff.
 rec['identity']=sha(b'KBDSTATE1'+b''.join(hx(x)for x in [rec['local_prefix_pin'],rec['supplement_sha256'],rec['graph_pin'],rec['body_pin'],point['root'],point['sequence'],checkpoints['211']['pin'],checkpoints['319']['pin'],checkpoints['320']['pin'],diff['digest']]))
 return rec,extra
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--emit',type=Path);p.add_argument('--write',action='store_true');o=p.parse_args();r,extra=generate();f=H/'FIXTURES.json';text=json.dumps(r,indent=2)+'\n'
 if o.write:f.write_text(text)
 else:assert f.read_text()==text
 if o.emit:o.emit.mkdir(exist_ok=True,parents=True);(o.emit/'local319-archive.bin').write_bytes(extra)
 print('Exact original row319 only + chronological identity roster, remote108 omitted; reversible 211→320 diff',r['expected_diff'],'receipt',r['identity'])
