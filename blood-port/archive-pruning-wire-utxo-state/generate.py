"""Independent original accepted-past UTXO source602 and exact protobuf wire.

Reconstructed from actual pinned original archive, not captured historical
peer or live snapshot; independently compare complete prior native digest.
"""
from pathlib import Path
import gzip,json,hashlib,runpy,sys,subprocess
H=Path(__file__).resolve().parent;P=H.parent;ROOT=P.parent
sha=lambda b:hashlib.sha256(b).digest();le=lambda n:n.to_bytes(8,'little');hx=bytes.fromhex
r=(P/'archive-continuous-pruning-replay/source-receipt.json').read_bytes()
assert sha(r).hex()=='67f47b89c36dc2dc701acb3eb89edb80a97e199adb90f4701b9c43523503dd13'
prior=json.loads(r)['states']['602']
path=ROOT/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert sha(path.read_bytes()).hex()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
with gzip.open(path,'rt')as f:next(f);B=[json.loads(next(f))for _ in range(603)]
q=runpy.run_path(str(P/'historical-transaction-replay-later/generate_vectors.py'),run_name='independent_original_snapshot')
_,states,_,stats=q['replay']('Custom450',B,602,0,{602},None)
state=states[602];canonical=sorted((q['rb'](x)for x in state),key=lambda b:b[:36])
state_digest=sha(le(len(canonical))+b''.join(le(len(x))+x for x in canonical))
root=hx(B[602]['header']['utxoCommitment']);point=hx(B[602]['header']['hash']);seq=hx(B[602]['header']['acceptedIdMerkleRoot'])
assert prior==dict(count=len(state),root=root.hex(),state_digest=state_digest.hex()) and len(state)==987
# Native variable-width database key order differs from fixed 36-byte digest
# order for general indices; apply exact key representation independently.
def key(r):
 i=r['index'];return r['id']+i.to_bytes(max(1,(i.bit_length()+7)//8),'little')
ordered=sorted(state,key=key);assert len({key(x)for x in state})==987
quote=lambda x:'"'+''.join(f'\\{v:03o}'for v in x)+'"'
def pair(r):
 return f'outpointAndUtxoEntryPairs {{ outpoint {{ transactionId {{ bytes: {quote(r["id"])} }} index: {r["index"]} }} utxoEntry {{ amount: {r["value"]} scriptPublicKey {{ script: {quote(r["script"])} version: {r["version"]} }} blockDaaScore: {r["daa"]} isCoinbase: {str(r["coinbase"]).lower()} }} }}'
proto='/usr/bin/vtkprotoc-pv5.13';schema=ROOT/'protocol/p2p/proto'
def pack(text):return subprocess.check_output([proto,f'-I{schema}','--encode=protowire.KaspadMessage','messages.proto'],input=text.encode('ascii'))
data=pack('pruningPointUtxoSetChunk {'+'\n'.join(pair(r)for r in ordered)+'}')
end=pack('donePruningPointUtxoSetChunks {}')
def var(b,p):
 v=0
 for i in range(10):
  x=b[p];p+=1;v|=(x&127)<<(7*i)
  if x<128:return v,p
 raise ValueError
def field(b,p):
 k,p=var(b,p);n,p=var(b,p);assert k&7==2 and p+n<=len(b);return k>>3,b[p:p+n],p+n
f,body,pos=field(data,0);assert f==25 and pos==len(data)
f,e,pos=field(end,0);assert f==34 and pos==len(end) and e==b''
n=0;pos=0
while pos<len(body):f,v,pos=field(body,pos);assert f==1;n+=1
assert n==987
frames=[data,end];pin=sha(b'KBAUTW01'+point+root+le(len(frames))+b''.join(le(len(x))+x for x in frames))
wire_prior=json.load(open(P/'archive-pruning-wire-history/source-receipt.json'))
assert wire_prior['point_id']==point.hex()
receipt=dict(scope='Exact original accepted-past point602 archival UTXO stream reconstructed from independent canonical original source; not captured peer or MLS/current admission',prior_native_receipt_sha256=sha(r).hex(),historical_candidate_pin=wire_prior['wire_pin'],point=point.hex(),root=root.hex(),sequence=seq.hex(),count=987,state_digest=state_digest.hex(),frames=2,chunks=1,acks=0,wire_pin=pin.hex(),wire_bytes=sum(map(len,frames)),payload_sha256=sha(body).hex(),independent_stats=stats,protoc=subprocess.check_output([proto,'--version'],text=True).strip())
arr=lambda b:'['+','.join(map(str,b))+']'
s='namespace kaspa.archive_pruning_wire_utxo\n'
for n,x in [('expected_point',point),('expected_root',root),('expected_sequence',seq),('expected_state',state_digest),('expected_wire',pin),('expected_history_wire',hx(wire_prior['wire_pin']))]:s+=f'priv fn {n}()->Vec<u8>{{{arr(x)}}}\n'
src='namespace kaspa.archive_pruning_wire_utxo\nfn data_frame()->Vec<u8>{unhex(b"'+data.hex()+'")}\nfn done_frame()->Vec<u8>{unhex(b"'+end.hex()+'")}\n'
for f,text in [('expected.blood',s),('utxo-fixture.blood.source',src),('source-receipt.json',json.dumps(receipt,indent=2)+'\n')]:
 p=H/f
 if '--check'in sys.argv:assert p.read_text()==text,f
 else:p.write_text(text)
print(receipt)
