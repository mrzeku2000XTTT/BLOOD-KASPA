#!/usr/bin/env python3
"""Independent local checkpoint/diff receipts from original archive and
independent exact typed-row reference receipts, not Blood output."""
from pathlib import Path
import argparse,json,re,gzip,hashlib
H=Path(__file__).resolve().parent
P=H.parent/'genesis-coinbase-archive-extended'
C=H.parent/'archive-context-windows'
T=H.parent/'historical-transaction-replay-extended'
L=H.parent/'historical-transaction-replay-later'
I=H.parent/'archive-ordinary-replay-later'
e={'__file__':str(P/'generate.py')}
exec(compile((P/'generate.py').read_text().split('source=[fixture')[0],e['__file__'],'exec'),e)
b3,le,he=e['b3'],e['le'],e['he']
c=json.loads((C/'source-receipt.json').read_text())
t=json.loads((T/'source-receipt.json').read_text())['Custom450']
l=json.loads((L/'source-receipt.json').read_text())['Custom450']
sha=hashlib.sha256(e['P'].read_bytes()).hexdigest()
assert sha==c['source_sha256']==t['archive_sha256']==l['archive_sha256']
with gzip.open(e['P'],'rt') as f:
 conf=json.loads(next(f));blocks=[json.loads(next(f)) for _ in range(321)]
assert conf==t['config']==l['config'] and conf['skip_proof_of_work']
ctx={i['row']:i for i in c['frames']}
states={0:[]}
states.update({int(k):v['rows'] for k,v in t['seeds'].items()})
states.update({int(k):v['rows'] for k,v in t['steps'].items()})
states.update({int(k):v['rows'] for k,v in l['steps'].items()})
assert sorted(states)==[0,*range(211,321)]
def key(r):return (r['id'],r['index'])
def raw(r):
 script=he(r['script'])
 return he(r['id'])+le(r['index'],4)+le(r['daa'])+le(r['value'])+bytes([r['coinbase']])+le(r['version'],2)+le(len(script))+script
def emit(rows):
 rr=sorted(rows,key=key)
 assert len({key(r) for r in rr})==len(rr)
 return le(len(rr))+b''.join(le(len(raw(r)))+raw(r) for r in rr)
def cp(row):
 h=blocks[row]['header'];sp=ctx[row]['window']['selected'] if row else 2**64-1
 par=he(blocks[sp]['header']['hash']) if row else bytes(32)
 pre=b'BHARCHCP1'+le(row)+he(h['hash'])+le(sp)+par+le(h['daaScore'])+le(h['blueScore'])+le(h['timestamp'])
 pre+=he(h['utxoCommitment'])+he(h['acceptedIdMerkleRoot'])+he(h['hashMerkleRoot'])+emit(states[row])
 return hashlib.sha256(b'BloodArchiveCheckpointV1\0'+pre).digest()
def diff(a,b):
 p={key(r):r for r in states[a]};q={key(r):r for r in states[b]}
 rem=[r for k,r in p.items() if k not in q or raw(r)!=raw(q[k])]
 add=[r for k,r in q.items() if k not in p or raw(r)!=raw(p[k])]
 pre=b'BHARCHDIFF1'+cp(a)+cp(b)+emit(rem)+emit(add)
 return dict(before=a,after=b,remove=len(rem),add=len(add),same_key_updates=len({key(i) for i in rem}&{key(i) for i in add}),
    digest=hashlib.sha256(b'BloodArchiveDiffV1\0'+pre).digest().hex())
def selected(row):
 r=[row]
 while row:row=ctx[row]['window']['selected'];r.append(row)
 return r[::-1]
rows=(0,211,212,213,214,216,217,219,220,221,222,316,318,320)
m=dict(archive_sha256=sha,checkpoints={str(i):dict(id=blocks[i]['header']['hash'],count=len(states[i]),
 root=blocks[i]['header']['utxoCommitment'],seq=blocks[i]['header']['acceptedIdMerkleRoot'],digest=cp(i).hex()) for i in rows},
 diffs=[diff(a,b) for a,b in [(211,212),(212,211),(216,217),(316,320),(318,320)]],
 selected320=selected(320))
prev=(I/'fixtures_tests.blood').read_text()
source=re.findall(r'^fn source\d+\(\)->kaspa.archive_context.SourceBlock.*?$',prev,re.M)
assert len(source)==320
fixture=re.search(r'^fn fixture\(\)->Vec<kaspa.archive_context.SourceBlock>.*?$',prev,re.M).group(0)
txt='// Exact original public source bytes and independent checkpoint vectors.\nnamespace kaspa.archive_history\n'+'\n'.join(source)+'\n'+fixture+'\n'
def a(v):return '['+','.join(map(str,v))+']'
def hx(v):return a(he(v))
for row,w in m['checkpoints'].items():
 txt+=f'fn cp{row}()->Vec<u8>{{{hx(w["digest"])}}}\n'
for w in m['diffs']:
 tag=f'{w["before"]}_{w["after"]}'
 txt+=f'fn diff{tag}()->Vec<u8>{{{hx(w["digest"])}}}\n'
txt+=f'fn chain320()->Vec<u64>{{{a(m["selected320"])}}}\n'
for row in (211,212,320):
 h=blocks[row]['header']
 txt+=f'fn blockid{row}()->Vec<u8>{{{hx(h["hash"])}}}\n'
 txt+=f'fn root{row}()->Vec<u8>{{{hx(h["utxoCommitment"])}}}\n'
 txt+=f'fn seq{row}()->Vec<u8>{{{hx(h["acceptedIdMerkleRoot"])}}}\n'
r=states[320][0]
txt+=f'fn query_id()->Vec<u8>{{{hx(r["id"])}}}\nfn query_index()->u32{{{r["index"]}}}\nfn query_value()->u64{{{r["value"]}}}\nfn query_daa()->u64{{{r["daa"]}}}\n'
p0=argparse.ArgumentParser();p0.add_argument('--check',action='store_true');args=p0.parse_args()
for n,data in [('fixtures_tests.blood',txt),('fixture-manifest.json',json.dumps(m,indent=2)+'\n')]:
 path=H/n
 if args.check:assert path.read_text()==data,n
 else:path.write_text(data)
print('independent exact checkpoint identities, 5 fork/reversible diff digests and selected ancestry verified')
