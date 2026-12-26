#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,argparse
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def compare(o):
 f=json.loads((o/'fixture.json').read_bytes());b=(o/'output.bin').read_bytes();assert b[:8]==b'KBSMTP01';p=8
 def take(n):
  nonlocal p;assert p+n<=len(b);z=b[p:p+n];p+=n;return z
 def u():return int.from_bytes(take(8),'little')
 def h():return take(32).hex()
 def blob():return take(u())
 def plan():
  start=p;lanes=[]
  for _ in range(u()):lanes.append(dict(key=h(),score=u(),tip=h()))
  branches=[]
  for _ in range(u()):
   d=take(1)[0];k=h();s=u();t=take(1)[0];assert t in(0,1);v=take(32 if t==0 else 64).hex();branches.append(dict(depth=d,key=k,score=s,tag=t,value=v))
  index=[]
  for _ in range(u()):index.append(dict(score=u(),batch=u(),depth=take(1)[0],keys=[h()for _ in range(u())]))
  md=[dict(point=h(),payload=h(),shortcut=h(),count=u())for _ in range(u())];assert len(md)==1
  return dict(lanes=lanes,branches=branches,index=index,metadata=md,digest=sha(b[start:p]))
 assert u()==2;cases=[]
 for x in f['cases']:
  assert u()==x['point'];start=p
  assert (h(),h(),h(),h())==(x['utxo_root'],x['root'],x['sequence'],x['shortcut_id']);ser=blob();assert len(ser)==384;typed_start=p;pre=[blob()for _ in range(u())];assert len(pre)==x['rows'] and sha(b[typed_start:p])==x['typed_digest']
  assert hashlib.blake2b(ser,key=b'MuHashFinalize',digest_size=32).hexdigest()==x['utxo_root']
  l=plan();exact=sha(b[start:p]);assert l['metadata']==[dict(point=x['point_id'],payload=x['payload_digest'],shortcut=x['shortcut_id'],count=len(x['lanes']))]
  assert l['lanes']==[{k:z[k]for k in ('key','score','tip')}for z in x['lanes']]
  ctrl=take(17);assert ctrl==(b'\x01'*17 if x['point']==602 else b'\x01'*12+b'\0\x01'+b'\0'*3)
  # Original expected same root versions and sparse SLO branches.
  assert l['branches'][0]['depth']==0 and l['branches'][0]['key']=='00'*32
  if x['point']==206:assert len(l['branches'])==1 and l['branches'][0]['tag']==1 and l['index'][0]['depth']==1
  else:assert len(l['branches'])==6 and l['branches'][0]['value']==x['root'] and l['index'][0]['depth']==4
  cases.append(dict(**x,muhash_serialized=ser.hex(),layout=l,exact_digest=exact,controls=list(ctrl)))
 assert take(8)==b'KBSMTSYN';r=h();synthetic=plan();assert p==len(b)
 assert len(synthetic['lanes'])==6 and len(synthetic['branches'])==513 and len(synthetic['index'])==6 and max(z['depth']for z in synthetic['branches'])==255 and synthetic['branches'][0]['value']==r and synthetic['branches'][0]['score']==19
 synthetic['root']=r;synthetic['scope']='explicit synthetic six distinct keys, varied scores, 3 chunks; no canonical header or admission'
 return dict(scope='Original compiled metadata, proof, streaming import and DbSink, consensus SMT import, UTXO preflight prefix, original MuHash snapshot multiplication; in-memory semantic recorder only, original Custom450 archive and separately synthetic',source=f['source'],input=f['input'],cases=cases,synthetic=synthetic,output_sha256=sha(b),current_import_allowed=False)
def blood(r):
 l=['namespace kaspa.snapshot_math','test "actual original snapshot commitment and versioned import layout" {',' provide {std.sys.Host}{']
 for x in r['cases']:
  q=x['point'];z='q'+str(q)
  l+= [f'  let .Ok(p{q})=try std.sys.Fs.read_regular_bounded_nofollow("point{q}-point.bin",262144) else{{assert false;return}}',f'  let .Ok(a{q})=try std.sys.Fs.read_regular_bounded_nofollow("point{q}-parent.bin",262144) else{{assert false;return}}',f'  let .Ok(s{q})=try std.sys.Fs.read_regular_bounded_nofollow("point{q}-shortcut.bin",262144) else{{assert false;return}}']
  for f in (25,60,61):
   l += [f'  let .Ok(w{q}_{f})=try std.sys.Fs.read_regular_bounded_nofollow("point{q}-wire{f}.bin",2097152) else{{assert false;return}}',f'  assert sha(w{q}_{f}.view_of())==unhex(b"{x["wire"][str(f)]}")',f'  let .Some(e{q}_{f})=kaspa.peerstream.decode_envelope(w{q}_{f}.view_of(),2097152) else{{assert false;return}}',f'  assert e{q}_{f}.payload_field=={f}']
  l += [f'  let .Some(rows{q})=kaspa.pruningimport.decode_chunk(e{q}_25.payload) else{{assert false;return}}',f'  let pins{q}=HeaderPins{{point:unhex(b"{x["point_id"]}"),parent:unhex(b"{x["parent_id"]}"),shortcut:unhex(b"{x["shortcut_id"]}"),finality:200}}',
   f'  let .Ok(start{q})=kaspa.pruningwire.start_smt(pins{q}.point,0) else{{assert false;return}}',f'  let st{q}=start{q}.state',f'  let .Ok(_)=kaspa.pruningwire.receive_smt(mut st{q},e{q}_60,1) else{{assert false;return}}',f'  let .Ok(ch{q})=kaspa.pruningwire.receive_smt(mut st{q},e{q}_61,2) else{{assert false;return}}',f'  let .Some(md{q})=kaspa.pruningwire.smt_metadata(st{q}) else{{assert false;return}}',f'  let lanes{q}=ch{q}.lanes.clone()',
   f'  let .Ok({z})=review_snapshot(pins{q},p{q}.view_of(),a{q}.view_of(),s{q}.view_of(),md{q},lanes{q},[{len(x["lanes"])}],rows{q}) else{{assert false;return}}',f'  let r{q}=report({z})',f'  assert r{q}.exact_digest==unhex(b"{x["exact_digest"]}")',f'  assert r{q}.layout_digest==unhex(b"{x["layout"]["digest"]}")',f'  assert r{q}.typed_utxo_digest==unhex(b"{x["typed_digest"]}")',f'  assert r{q}.muhash_serialized==unhex(b"{x["muhash_serialized"]}")',
   f'  assert r{q}.lanes=={len(x["lanes"])}&&r{q}.rows=={x["rows"]}&&r{q}.branches=={len(x["layout"]["branches"])}&&r{q}.score_indices=={len(x["layout"]["index"])}',f'  assert !r{q}.historical_shortcut_authority&&!r{q}.current_import_allowed',f'  assert current_import({z}) is .Err(.Authority)']
  # All failures are actual fixture mutations, no current adoption.
  l += [f'  let badmd{q}=md{q}.clone();badmd{q}.parent_seq=Vec.filled(32,171u8)',f'  assert review_snapshot(pins{q},p{q}.view_of(),a{q}.view_of(),s{q}.view_of(),badmd{q},lanes{q},[{len(x["lanes"])}],rows{q}) is .Err(.Metadata)',
   f'  let badproof{q}=lanes{q}.clone();let pf{q}=cp(badproof{q}[0].proof[0..34]);pf{q}[32]=2;pf{q}.push_bytes(Vec.filled(64,171u8));pf{q}.push_bytes(badproof{q}[0].proof[34..badproof{q}[0].proof.len()]);badproof{q}[0].proof=pf{q}',f'  assert review_snapshot(pins{q},p{q}.view_of(),a{q}.view_of(),s{q}.view_of(),md{q},badproof{q},[{len(x["lanes"])}],rows{q}) is .Err(.Proof)']
  if q==206:l += [f'  let badrows{q}=rows{q}.clone();badrows{q}[0].amount+=1',f'  assert review_snapshot(pins{q},p{q}.view_of(),a{q}.view_of(),s{q}.view_of(),md{q},lanes{q},[1],badrows{q}) is .Err(.MuHash)']
  if q==602:l += [f'  let badlane{q}=lanes{q}.clone();badlane{q}[1].tip=Vec.filled(32,171u8)',f'  assert review_snapshot(pins{q},p{q}.view_of(),a{q}.view_of(),s{q}.view_of(),md{q},badlane{q},[2],rows{q}) is .Err(.Root)',
  f'  let extra{q}=lanes{q}.clone();extra{q}[1].proof=[1u8]',f'  assert review_snapshot(pins{q},p{q}.view_of(),a{q}.view_of(),s{q}.view_of(),md{q},extra{q},[2],rows{q}) is .Err(.Proof)']
 l+=[' }','}', 'test "synthetic exact original versioned node and grouped score plan" {','  let lanes:Vec<kaspa.pruningwire.SmtLane>=[]']
 for x in r['synthetic']['lanes']:l.append(f'  lanes.push(kaspa.pruningwire.SmtLane{{key:unhex(b"{x["key"]}"),tip:unhex(b"{x["tip"]}"),score:{x["score"]},proof:[]}})')
 l += ['  let .Ok(t)=layout(lanes,[2,1,3]) else{assert false;return}',f'  assert t.root==unhex(b"{r["synthetic"]["root"]}")',f'  assert sha(layout_bytes(t,Vec.filled(32,4u8),Vec.filled(32,6u8),Vec.filled(32,5u8)))==unhex(b"{r["synthetic"]["digest"]}")','  assert t.branches.len()==513&&t.index.len()==6','}']
 return '\n'.join(l)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--check',action='store_true');x=a.parse_args();r=compare(x.stage);text=blood(r);raw=(json.dumps(r,indent=2,sort_keys=True)+'\n').encode()
 import gzip,base64
 if x.check:assert (H/'native_tests.blood').read_text()==text and gzip.decompress(base64.b64decode((H/'COMPARISON.json.gz.b64').read_bytes()))==raw
 else:(H/'native_tests.blood').write_text(text);(H/'COMPARISON.json.gz.b64').write_bytes(base64.encodebytes(gzip.compress(raw,mtime=0)))
 (x.stage/'comparison.json').write_bytes(raw)
 for q in r['cases']:print('point',q['point'],'layout',q['layout']['digest'],'exact',q['exact_digest'],'branches',len(q['layout']['branches']))
 print('synthetic',r['synthetic']['root'],r['synthetic']['digest'])
