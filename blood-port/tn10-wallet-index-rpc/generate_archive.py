#!/usr/bin/env python3
"""Independent pinned Rust ordered UTXO index byte-order oracle against
actual sealed original archive root rows. No keys, signatures or current
wallet balance. Stages only exact previous public fixture helpers."""
from pathlib import Path
import argparse,json,hashlib,struct,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(p,want=None):
 b=p.read_bytes()
 if want:assert sha(b)==want,p
 return b
def write(p,s,c):
 if c:assert p.read_text()==s,p
 else:p.write_text(s)
q=lambda n:struct.pack('<Q',n); d=lambda n:struct.pack('<I',n);w=lambda n:struct.pack('<H',n);be=lambda n:struct.pack('>Q',n)
def key(r):
 spk=bytes.fromhex(r['script']);return w(r['version'])+q(len(spk))+spk+be(r['daa'])+bytes.fromhex(r['id'])+d(r['index'])
def query_hash(addrs,fr,to):return bytes.fromhex(sha(b'KBINDEXQUERY1'+q(fr)+q(to)+bytes([len(addrs)])+b''.join(bytes([len(a)])+a.encode()for a in addrs)))
def cursor(row,root,addrs,fr,to,slot,r):
 b=b'KBI1'+q(row)+bytes.fromhex(root)+query_hash(addrs,fr,to)+bytes([slot])+q(r['daa'])+bytes.fromhex(r['id'])+d(r['index'])
 assert len(b)==121
 return (b+bytes.fromhex(sha(b))).hex()
def hx(a):return 'hex_value("'+a.hex()+'")'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--stage',type=Path);p.add_argument('--source-stage',type=Path);o=p.parse_args()
 hist=json.loads(read(P/'historical-indexed-state-replay/source-receipt.json','67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'))
 watch=json.loads(read(P/'wallet-watch-unsigned/fixture-manifest.json','e4b6942636a1b97c7dd27a3ade8f81e7d386e49de6e961fc3887f07a098ab7bf'))
 refs={x:sha(read(R/x))for x in ['indexes/utxoindex/src/stores/script_public_keys.rs','indexes/core/src/indexed_utxos.rs','indexes/utxoindex/src/index.rs',
   'indexes/utxoindex/src/stores/supply.rs','rpc/service/src/service.rs','rpc/core/src/model/address.rs','rpc/grpc/core/proto/rpc.proto','rpc/grpc/core/src/convert/utxo_cursor.rs']}
 addr,blank=watch['watch'],watch['absent'];sn=[];pages=[];orders={}
 def rowobj(r,a=addr):return dict(address=a,txid=r['id'],index=r['index'],amountSompi=str(r['value']),blockDaaScore=r['daa'],isCoinbase=r['coinbase'],scriptVersion=r['version'],scriptPublicKey=r['script'],covenantId=None)
 for row in (4996,5000):
  a=hist['actual_children'][str(row)];rows=sorted(a['rows'],key=key);orders[row]=rows;assert len({r['script']for r in rows})==1
  digest=sha(b''.join(key(r)+q(r['value'])+bytes([r['coinbase']])for r in rows))
  sn.append(dict(row=row,root=a['root'],block=a['header'],daa=a['pov'],count=len(rows),total=sum(r['value']for r in rows),full_order_sha256=digest,script=a['rows'][0]['script']))
 def make(name,row,addresses,fr,to,limit,offset):
  a=hist['actual_children'][str(row)];rs=[(slot,r)for slot,address in enumerate(addresses)if address==addr for r in orders[row]if fr<=r['daa']<=to]
  selected=rs[offset:offset+limit];n=offset+limit
  next_token=cursor(row,a['root'],addresses,fr,to,rs[n][0],rs[n][1])if n<len(rs)else None
  next_entry=dict(address=addr,startDaaScore=rs[n][1]['daa'],startOutpoint=dict(transactionId=rs[n][1]['id'],index=rs[n][1]['index']))if n<len(rs)else None
  prev=cursor(row,a['root'],addresses,fr,to,rs[offset][0],rs[offset][1])if offset and offset<len(rs)else None
  return dict(name=name,row=row,addresses=addresses,from_daa=fr,to_daa=to,limit=limit,input_token=prev,entries=[rowobj(r)for _,r in selected],next_token=next_token,next_cursor=next_entry)
 M=2**64-1
 pages=[make('old_cursor',4996,[blank,addr],0,M,3,0),make('first',5000,[blank,addr],0,M,3,0),make('next_changed_limit',5000,[blank,addr],0,M,5,3),
   make('range_first',5000,[addr,blank],4988,4996,4,0),make('range_next',5000,[addr,blank],4988,4996,6,4),
   make('range_last',5000,[addr,blank],4996,4996,8,0),make('absent',5000,[blank],0,M,5,0)]
 assert pages[1]['next_token']==pages[2]['input_token'] and pages[3]['next_token']==pages[4]['input_token'] and pages[-2]['next_token'] is None
 result=dict(source_sha256=sha(read(P/'historical-indexed-state-replay/source-receipt.json')),reference_sha256=refs,watch=addr,absent=blank,states=sn,pages=pages,cursor_scope='root+row+ordered-query+first-unreturned-key',historical_only=True)
 write(H/'archive-fixture-manifest.json',json.dumps(result,indent=2)+'\n',o.check)
 lines=['namespace kaspa.archive_address_index','priv fn hex_value(s:str)->Vec<u8>{let .Some(b)=unhex(s,s.len()/2) else{return []};move b}',
 'test "vm pinned key ordering, endian suffix and portable cursor integrity" {',
 '    let b=bucket_key(7,[32u8,1,2]);assert b==hex_value("07000300000000000000200102")',
 '    let a=full_key(b,1,[0u8;32],1);let t=full_key(b,1,[0u8;32],256);assert cmp(t,a)==.Less',
 '    assert cmp(full_key(b,2,[0u8;32],0),a)==.Greater',
 f'    let .Ok(c)=decode_cursor("{pages[1]["next_token"]}") else{{assert false;return}}',
 f'    assert encode_cursor(c)=="{pages[1]["next_token"]}" && c.row==5000',
 f'    assert decode_cursor("{pages[1]["next_token"][:-1]}'+('0'if pages[1]['next_token'][-1]!='0'else '1')+'") is .Err(.Cursor)',
 '}']
 # Native real actual indexes; compare every ordered source row digest in
 # full bounded pages, plus exact authentic result controls.
 for a in sn:
  row=a['row'];lines += [f'test "native exact rooted original archive address index {row}" {{',f'    let .Ok(f)=archive_fixture({row}) else{{assert false;return}}',
   '    let .Ok(s)=kaspa.utxo_availability.from_archive(f.bound) else{assert false;return}',
   '    let .Ok(i)=bind(f.bound,s) else{assert false;return}',
   f'    let t=summary(i);assert t.row=={row} && t.count=={a["count"]} && t.daa=={a["daa"]} && t.root=={hx(bytes.fromhex(a["root"]))} && t.address_buckets==1 && t.total_utxo_sompi=={a["total"]} && t.historical_only && !t.live_state',
   f'    let .Ok(b)=balances(i,["{blank}","{addr}","{addr}"]) else{{assert false;return}}',
   f'    assert b.len()==3 && b[0].balance==0 && b[0].utxo_count==0 && b[1].balance=={a["total"]} && b[1].utxo_count=={a["count"]} && b[2].balance==b[1].balance',
   '    let all:Vec<u8>=[];let cursor:Option<str>=.None;let count:u64=0;let loops:u64=0',
   f'    while true{{let .Ok(p)=page(i,["{blank}","{addr}"],0,std.u64.MAX,128,cursor) else{{assert false;return}}',
   '        loops+=1;assert loops<=65;count+=p.entries.len()',
   '        for e in p.entries{let r=e.record;all.push_bytes(full_key(bucket_key(r.script_version,r.script),r.daa_score,r.tx_id,r.index));all.push_u64_le(r.amount);all.push(if r.coinbase{1u8}else{0u8})}',
   '        if p.next_token is .Some(x){cursor=.Some(x.clone())}else{break}',
   '    }',f'    assert count=={a["count"]} && std.crypto.sha256(all)=={hx(bytes.fromhex(a["full_order_sha256"]))}']
  for p in [x for x in pages if x['row']==row]:
   addrs='['+','.join(json.dumps(x)for x in p['addresses'])+']';cur='.None'if p['input_token'] is None else '.Some("'+p['input_token']+'")'
   nxt='.None'if p['next_token'] is None else '.Some("'+p['next_token']+'")'
   lines += [f'    let .Ok(pg)=page(i,{addrs},{p["from_daa"]},{p["to_daa"]},{p["limit"]},{cur}) else{{assert false;return}}',
       f'    assert pg.entries.len()=={len(p["entries"])} && pg.next_token=={nxt}']
   for j,r in enumerate(p['entries']):lines += [f'    assert pg.entries[{j}].record.tx_id=={hx(bytes.fromhex(r["txid"]))} && pg.entries[{j}].record.index=={r["index"]} && pg.entries[{j}].record.daa_score=={r["blockDaaScore"]} && pg.entries[{j}].record.amount=={r["amountSompi"]}']
  if row==5000:
   lines += [f'    assert page(i,["{blank}","{addr}"],0,std.u64.MAX,3,.Some("{pages[0]["next_token"]}")) is .Err(.Cursor)',
       f'    assert page(i,["{addr}","{blank}"],0,std.u64.MAX,3,.Some("{pages[1]["next_token"]}")) is .Err(.Cursor)',
       f'    assert page(i,["{addr}","{addr}"],0,std.u64.MAX,3,.None) is .Err(.DuplicateAddress)',
       f'    assert page(i,["{addr}"],4,3,3,.None) is .Err(.Bounds) && page(i,["{addr}"],0,3,0,.None) is .Err(.Bounds)',
       f'    assert balances(i,["invalid"]) is .Err(.InvalidAddress)']
  lines+=['}']
 write(H/'archive-index/tests.blood','\n'.join(lines)+'\n',o.check)
 if o.stage:
  assert o.source_stage
  # Identical previously generated actual fixture and root-binding helper;
  # only test staging namespace changes. No new production issuer disclosed.
  for name in ('archive_fixture.blood','archive_helpers.blood'):
   s=(o.source_stage/name).read_text().replace('namespace kaspa.wallet_file','namespace kaspa.archive_address_index',1)
   (o.stage/name).write_text(s)
 print('Original archive exact ordered index, roots, raw sums and 7 cursor pages:',[(v['row'],v['count'],v['total'])for v in sn],flush=True)
if __name__=='__main__':main()
