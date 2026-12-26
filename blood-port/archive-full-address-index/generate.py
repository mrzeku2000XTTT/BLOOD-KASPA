#!/usr/bin/env python3
"""Independent public Go-reference replay and ordered address-index oracle.
Uses only original signed archival witnesses, never private keys or network.
Current virtual state is not part of this fixture."""
from pathlib import Path
import hashlib,json,inspect,runpy,struct,sys,argparse
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).digest()
def pinned(p,h):
 raw=p.read_bytes();assert sha(raw).hex()==h,p;return raw
def write(p,s,check):
 if check:assert p.read_text()==s,p
 else:p.write_text(s)
q=lambda x:struct.pack('<Q',x);d=lambda x:struct.pack('<I',x);w=lambda x:struct.pack('<H',x);be=lambda x:struct.pack('>Q',x)
def key(r):return w(r['version'])+q(len(r['script']))+r['script']+be(r['daa'])+r['id']+d(r['index'])
def item(r,watch):
 return dict(address=watch,txid=r['id'].hex(),index=r['index'],amountSompi=str(r['value']),blockDaaScore=r['daa'],isCoinbase=r['coinbase'],scriptVersion=r['version'],scriptPublicKey=r['script'].hex(),covenantId=None)
def query_hash(ads,fr,to):return sha(b'KBINDEXQUERY1'+q(fr)+q(to)+bytes([len(ads)])+b''.join(bytes([len(a)])+a.encode()for a in ads))
def cursor(row,root,ads,fr,to,slot,r):
 b=b'KBI1'+q(row)+bytes.fromhex(root)+query_hash(ads,fr,to)+bytes([slot])+q(r['daa'])+r['id']+d(r['index']);assert len(b)==121;return (b+sha(b)).hex()
def main():
 arg=argparse.ArgumentParser();arg.add_argument('--check',action='store_true');o=arg.parse_args()
 source=P/'historical-transaction-replay-later/generate_vectors.py';pinned(source,'c504951697eb8ed1006ab119c909a391aceb5bf336124c3cc812f27895d8c72b')
 full=json.loads(pinned(P/'archive-continuous-pruning-full/source-receipt.json','c35890da9251bfd124fb30cf6ed1ba7f9045db09db949ca6319aad2d4968050e'))
 watch=json.loads(pinned(P/'wallet-watch-unsigned/fixture-manifest.json','e4b6942636a1b97c7dd27a3ade8f81e7d386e49de6e961fc3887f07a098ab7bf'))
 prior=json.loads(pinned(P/'tn10-wallet-index-rpc/archive-fixture-manifest.json','1ce98a13602a4dfd996199e5f620cc4244e0c7e9b654f07f98f54d8d206d9d64'));script=bytes.fromhex(prior['states'][-1]['script'])
 addr,blank=watch['watch'],watch['absent'];assert addr==prior['watch'] and blank==prior['absent'];ads=[blank,addr];rows=(4456,4654,4853,5000);env=runpy.run_path(str(source),run_name='independent_full_address_oracle')
 cfg,original,origsha=env['load']('goref_custom_pruning_depth','b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 r=inspect.getsource(env['replay']);marker='rows=list(state.values()),coinbase_add=cb';assert r.count(marker)==1
 scope=env['replay'].__globals__.copy();exec(compile(r.replace(marker,'coinbase_add=cb'),'<independent retained root query oracle>','exec'),scope)
 steps,states,order,stats=scope['replay']('Custom450',original,5000,321,set(rows),None)
 assert set(steps)==set(range(321,5001)) and stats['declined_source_evaluations']==0
 result=[]
 for row in rows:
  h=original[row]['header'];s=full['states'][str(row)];v=states[row];raw=sorted((env['rb'](r)for r in v),key=lambda a:a[:36])
  assert s['count']==len(v) and s['root']==h['utxoCommitment'] and s['state_digest']==sha(q(len(raw))+b''.join(q(len(a))+a for a in raw)).hex()
  assert {r['script']for r in v}=={script}
  assert all(r['version']==0 for r in v)
  v=sorted(v,key=key);a=0;b=2**64-1;daa=h['daaScore'];lo=max(0,daa-7);subset=[r for r in v if lo<=r['daa']<=daa]
  assert len(subset)>8
  pages=[]
  for name,vs,fr,to,at,limit in [('first',v,a,b,0,3),('second',v,a,b,3,5),('near_first',subset,lo,daa,0,4),('near_second',subset,lo,daa,4,6)]:
   page=vs[at:at+limit];nxt=vs[at+limit]if at+limit<len(vs)else None
   inp=cursor(row,s['root'],ads,fr,to,1,vs[at])if at else None
   token=cursor(row,s['root'],ads,fr,to,1,nxt)if nxt else None
   pages.append(dict(name=name,from_daa=fr,to_daa=to,limit=limit,input_token=inp,next_token=token,entries=[item(r,addr)for r in page]))
  result.append(dict(row=row,root=s['root'],block=h['hash'],sequence=h['acceptedIdMerkleRoot'],count=len(v),daa=daa,raw_sompi=sum(r['value']for r in v),
   state_digest=s['state_digest'],ordered_digest=sha(b''.join(key(r)+q(r['value'])+bytes([r['coinbase']])for r in v)).hex(),pages=pages))
 assert result[-1]['root']==prior['states'][-1]['root'] and result[-1]['ordered_digest']==prior['states'][-1]['full_order_sha256'] and result[-1]['raw_sompi']==prior['states'][-1]['total']
 out=dict(scope='Original Custom450 skip-PoW archive only',source_pin=full['source_pin'],source_original_sha256=origsha,prior_full_receipt_sha256='c35890da9251bfd124fb30cf6ed1ba7f9045db09db949ca6319aad2d4968050e',
   watch=addr,absent=blank,states=result,route=[4456,4654,4853,5000,4853,4654,4456,5000],current_state=False)
 write(H/'fixture-manifest.json',json.dumps(out,indent=2)+'\n',o.check)
 # Generate check-only fixture vectors; opaque actual full-native authority
 # is not produced from this data. Each expected index value is independent.
 lines=['namespace kaspa.full_archive_joint',
 'priv struct ExpectedPage{from:u64,to:u64,limit:u64,input:Option<str>,next:Option<str>,entries:Vec<ExpectedEntry>}',
 'priv struct ExpectedEntry{id:Vec<u8>,index:u32,amount:u64,daa:u64,coinbase:bool,version:u16,script:Vec<u8>}',
 'priv struct ExpectedIndex{row:u64,root:Vec<u8>,id:Vec<u8>,sequence:Vec<u8>,count:u64,daa:u64,total:u64,state:Vec<u8>,digest:Vec<u8>,pages:Vec<ExpectedPage>}',
 f'priv fn watch_address()->str{{"{addr}"}}',f'priv fn absent_address()->str{{"{blank}"}}']
 fmt=lambda x:'unhex(b"'+x+'")';tok=lambda x:'.None'if x is None else '.Some("'+x+'")'
 for a in result:
  lines+= [f'priv fn expected_{a["row"]}()->ExpectedIndex{{', ' let pages:Vec<ExpectedPage>=[]']
  for p in a['pages']:
   # Loop structure avoids creating a huge AST and exact public values are
   # limited to page records, not the entire original source material.
   es=[]
   for e in p['entries']:
    es.append('ExpectedEntry{id:'+fmt(e['txid'])+',index:'+str(e['index'])+',amount:'+e['amountSompi']+',daa:'+str(e['blockDaaScore'])+',coinbase:'+str(e['isCoinbase']).lower()+',version:'+str(e['scriptVersion'])+',script:'+fmt(e['scriptPublicKey'])+'}')
   lines += [' pages.push(ExpectedPage{from:'+str(p['from_daa'])+',to:'+str(p['to_daa'])+',limit:'+str(p['limit'])+',input:'+tok(p['input_token'])+',next:'+tok(p['next_token'])+',entries:['+','.join(es)+']})']
  lines += [' ExpectedIndex{row:'+str(a['row'])+',root:'+fmt(a['root'])+',id:'+fmt(a['block'])+',sequence:'+fmt(a['sequence'])+',count:'+str(a['count'])+',daa:'+str(a['daa'])+',total:'+str(a['raw_sompi'])+',state:'+fmt(a['state_digest'])+',digest:'+fmt(a['ordered_digest'])+',pages:move pages}', '}']
 lines+=['priv fn expected_index(row:u64)->Option<ExpectedIndex>{match row{'+','.join(str(r)+'=>.Some(expected_'+str(r)+'())'for r in rows)+',_=>.None}}']
 write(H/'expected.blood','\n'.join(lines)+'\n',o.check)
 print('Exact independently rooted archive address indexes',[(x['row'],x['count'],x['raw_sompi'])for x in result],flush=True)
if __name__=='__main__':main()
