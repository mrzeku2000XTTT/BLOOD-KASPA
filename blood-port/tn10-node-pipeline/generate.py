#!/usr/bin/env python3
"""Independent original current TN10 capture identities/body requirements.
No live requests or invented previous outputs."""
from pathlib import Path
import argparse,json,gzip,hashlib,re,ast,runpy
H=Path(__file__).resolve().parent
B=H.parent/'tn10-header-bundle-context/public-header-bundle.json.gz'
C=H.parent/'cli-replay/public-tn10-same-block'
capture=json.loads(gzip.decompress(B.read_bytes()))
source=json.loads((C/'source.json').read_text())
assert capture['original_batch_sha256']==source['full_public_response_sha256']
reference=runpy.run_path(str(H.parent/'cli-replay/smoke_same_block.py'),run_name='same_block_oracle')
vectors=reference['check']()
rows=capture['rows']
def h(s):return bytes.fromhex(s)
def le(n):return int(n).to_bytes(8,'little')
def makepin(items):
 data=b'KBTN1001'+le(len(items))
 for r in items:
  p=reference['header'](r['header'])
  assert hashlib.blake2b(p,key=b'BlockHash',digest_size=32).hexdigest()==r['id']
  data+=h(r['id'])+le(len(p))+p
 return hashlib.sha256(data).hexdigest()
fullpin=makepin(rows)
assert fullpin==json.loads((H.parent/'tn10-frontier-scheduler/source-receipt.json').read_text())['full_pin']
txref=runpy.run_path(str(H.parent/'block-body-validation/generate.py'),run_name='body_reference')
out=[]
for i,(v,b) in enumerate(zip(vectors,source['blocks'],strict=True)):
 assert rows[i]['id']==v['hash'] and reference['header'](rows[i]['header']).hex()==v['header_hex']
 txids=[];fulls=[];refs=[]
 for j,t in enumerate(b['transactions']):
  id=txref['txid'](reference['transaction'](t)).hex()
  assert id==t['verboseData']['transactionId']
  full=t['verboseData']['hash']
  assert hashlib.blake2b(h(v['tx_preimages'][j]),key=b'TransactionHash',digest_size=32).hexdigest()==full
  txids.append(id);fulls.append(full)
  for k,r in enumerate(t['inputs']):
   o=r['previousOutpoint']
   refs.append(dict(ordinal=j,input_index=k,spending=id,previous=o['transactionId'],index=o.get('index') or 0))
 pre=b'BTN10BODY1'+h(v['hash'])+le(len(v['tx_preimages']))+b''.join(le(len(h(t)))+h(t) for t in v['tx_preimages'])
 out.append(dict(row=i,id=v['hash'],body_root=v['root'],count=v['transaction_count'],digest=hashlib.sha256(pre).hexdigest(),
    transaction_ids=txids,full_hashes=fulls,references=refs))
# Actual independently protobuf-encoded body in prior delivery test, not
# a claimed network frame. Extract only nested field57 blockBody payload.
prior=(H.parent/'peer-block-delivery-driver/driver/vectors.blood').read_text()
wire=bytes(ast.literal_eval(re.search(r'^priv fn response_0\(\)->Vec<u8> \{ (\[.*?\]) \}',prior,re.M)[1]))
def var(b,p):
 n=s=0
 while True:
  v=b[p];p+=1;n|=(v&127)<<s
  if v<128:return n,p
  s+=7
k,p=var(wire,0);assert k==57*8+2
n,p=var(wire,p);bodywire=wire[p:p+n]
def a(b):return '['+','.join(map(str,b))+']'
def hx(x):return a(h(x))
def L(xs):return '['+','.join(hx(k) for k in xs)+']'
txt='// Actual independently verified public capture header and body fixtures.\nnamespace kaspa.tn10_node_pipeline\n'
txt+='fn unhex(s:[u8])->Vec<u8>{let b:Vec<u8>=[];for i in 0..s.len()/2{let a=s[i*2];let c=s[i*2+1];b.push((if a>=97{a-87}else{a-48})*16+(if c>=97{c-87}else{c-48}))};move b}\n'
txt+='fn input(id:[u8],pre:[u8])->kaspa.tn10_bundle.Input{kaspa.tn10_bundle.Input{id:unhex(id),preimage:unhex(pre)}}\n'
txt+='fn one()->Vec<kaspa.tn10_bundle.Input>{[input(b"'+rows[2]['id']+'",b"'+reference['header'](rows[2]['header']).hex()+'")]}\n'
txt+='fn one_pin()->Vec<u8>{'+hx(makepin([rows[2]]))+'}\n'
txt+='fn full_pin()->Vec<u8>{'+hx(fullpin)+'}\n'
txt+='fn full_inputs()->Vec<kaspa.tn10_bundle.Input>{let v:Vec<kaspa.tn10_bundle.Input>=[]\n'
for r in rows:txt+='v.push(input(b"'+r['id']+'",b"'+reference['header'](r['header']).hex()+'"))\n'
txt+='move v}\n'
for i,v in enumerate(vectors):
 txt+=f'fn body{i}()->Vec<Vec<u8>>{{['+','.join('unhex(b"'+p+'")' for p in v['tx_preimages'])+']}\n'
txt+='fn body_wire0()->Vec<u8>{unhex(b"'+bodywire.hex()+'")}\n'
for w in out:
 i=w['row']
 conditions=[f'e.block_id=={hx(w["id"])}',f'e.root=={hx(w["body_root"])}',f'e.transaction_count=={w["count"]}',
 f'e.body_digest=={hx(w["digest"])}',f'e.tx_ids=={L(w["transaction_ids"])}',f'e.full_hashes=={L(w["full_hashes"])}',
 f'e.references.len()=={len(w["references"])}','e.outcome is .Accepted(_)','e.queue_phase==.WaitingHeaders']
 txt+=f'fn check{i}(e:BodyEvidence)->bool{{'+'&&'.join(conditions)+'}\n'
 if w['references']:
  txt+=f'fn refs{i}(e:BodyEvidence)->bool{{if e.references.len()!={len(w["references"])}{{return false}}\n'
  for idx,r in enumerate(w['references']):
   txt+=f' let a=e.references[{idx}];if a.ordinal!={r["ordinal"]}||a.input_index!={r["input_index"]}||a.spending_tx_id!={hx(r["spending"])}||a.previous_id!={hx(r["previous"])}||a.previous_index!={r["index"]}{{return false}}\n'
  txt+='true}\n'
txt+='fn actual_bodies()->Vec<Vec<Vec<u8>>>{['+','.join('body'+str(i)+'()' for i in range(10))+']}\n'
txt+='fn check_body(row:u64,e:BodyEvidence)->bool{\n'
for i,w in enumerate(out):txt+=f' if row=={i}{{return check{i}(e)'+(f'&&refs{i}(e)' if w['references'] else '')+'}\n'
txt+='false}\n'
m=dict(original_batch_sha256=capture['original_batch_sha256'],bundle_pin=fullpin,body_rows=out,
 total_refs=sum(len(w['references']) for w in out),unique_outpoints=len({(r['previous'],r['index'])for w in out for r in w['references']}),
 total_tx=sum(w['count'] for w in out),scope='current TN10 captured evidence only; zero admission/write authority')
args=argparse.ArgumentParser();args.add_argument('--check',action='store_true');o=args.parse_args()
for name,data in [('fixtures_tests.blood',txt),('fixture-manifest.json',json.dumps(m,indent=2)+'\n')]:
 p=H/name
 if o.check:assert p.read_text()==data,name
 else:p.write_text(data)
print('251 real pinned headers; 10 exact same-block bodies:',m['total_tx'],'tx,',m['total_refs'],'input refs,',m['unique_outpoints'],'unique outpoints')
