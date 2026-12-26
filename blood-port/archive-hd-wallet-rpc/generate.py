#!/usr/bin/env python3
"""Independent protoc extension fixtures from prior genuine complete archival
root and public-only affine HD oracle. No fabricated matching xpub, no
private data, no signing or network."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,subprocess,sys
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent
def pinned(p,h):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==h,p;return b
def bs(x):return '"'+''.join('\\%03o'%v for v in bytes.fromhex(x))+'"'
def s(x):return json.dumps(x)
def lit(b):return 'hex_hd_rpc("'+b.hex()+'")'
def write(p,t,c):
 if c:assert p.read_text()==t,p
 else:p.write_text(t)
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--protoc',default=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'));o=a.parse_args()
 hp=P/'wallet-hd-public/generate.py';pinned(hp,'07446b7f0f7ab44436315a9e90e4d43fd6242bd98016d9d2c0bf04cbc9624e59')
 hd=json.loads(pinned(P/'wallet-hd-public/fixture-manifest.json','d2710194e4d5d3ffaf863946896816d7dead3670a73b71af9a3a7f614e8e4a1e'))
 prev=json.loads(pinned(P/'archive-wallet-rpc/fixture-manifest.json','5d32ee20b2078c1573ac9f8a0c4bf553756836a0bb31780a7fb2268284349236'))
 archive=json.loads(pinned(P/'tn10-wallet-index-rpc/archive-fixture-manifest.json','1ce98a13602a4dfd996199e5f620cc4244e0c7e9b654f07f98f54d8d206d9d64'))
 pub=runpy.run_path(str(hp),run_name='archival_hd_public_oracle')
 def enc(n,t):return subprocess.check_output([o.protoc,'--experimental_allow_proto3_optional',f'-I{H}',f'--encode=blood.archive.v1.{n}','archive_wallet.proto'],input=t.encode())
 def dec(n,b):return subprocess.check_output([o.protoc,'--experimental_allow_proto3_optional',f'-I{H}',f'--decode=blood.archive.v1.{n}','archive_wallet.proto'],input=b).decode()
 go=hd['roots'][2]['public_extended_key'];ktub=hd['roots'][1]['public_extended_key'];root=hd['roots'][3]['public_extended_key']
 results=[]
 for orig in archive['states']:
  row=orig['row'];old=next(x for x in prev['rows']if x['row']==row)
  known=next(x for x in old['cases']if x['name']=='balances')
  # Exact old positive direct archived balance remains a control. All HD
  # roots are official test xpubs that are genuinely absent in the actual
  # complete single-script original archival UTXO set, never invented
  # nonempty HD balances.
  assert orig['total']>0 and orig['count']>0 and old['root']==orig['root']
  def reqhead(id,root_=orig['root'],row_=row):return f'id:{id} archive_row:{row_} utxo_root:{bs(root_)}'
  def head(id):return reqhead(id)+f' block_id:{bs(orig["block"])} header_daa:{orig["daa"]} raw_utxo_count:{orig["count"]} raw_utxo_total:{orig["total"]} historical_only:true'
  def qtext(key,branch,start,count,e):return f'hd_range {{extended_public_key:{s(key)} branch:{branch} start:{start} count:{count} ecdsa:{str(e).lower()}}}'
  specs=[('go_receive3',go,0,0,3,False),('testnet_public_reencoded_devnet',ktub,0,1,2,False)]if row==4996 else [
      ('go_change3',go,1,0,3,False),('ecdsa_devnet_change',ktub,1,2,3,True),('public_root_max_index',root,0,2**31-1,1,False),('bounded_public_range64',go,0,5,64,False)]
  pairs=[]
  for j,(name,key,branch,start,count,e)in enumerate(specs):
   ident=2**64-1 if j==1 else 300+j
   base=pub['path'](pub['base_decode'](key),[branch]);entries=[]
   for x in range(start,start+count):
    derived=pub['view'](pub['path'](base,[x]),'Devnet',e)
    compressed=derived['compressedPublicKey'];script=('21'+compressed+'ab')if e else('20'+compressed[2:]+'ac')
    assert script!=orig['script'] # authenticated complete source has exactly this one script bucket
    assert derived['addressPrefix']=='kaspadev'
    entries.append(dict(index=x,address=derived['address'],compressed_public_key=compressed,raw_sompi=0,outputs=0))
   text=f'hd_range {{branch:{branch} start:{start} count:{count} ecdsa:{str(e).lower()} '+''.join(f' entries {{index:{z["index"]} address:{s(z["address"])} raw_sompi:0 outputs:0 compressed_public_key:{bs(z["compressed_public_key"])}}}'for z in entries)+' watch_only:true address_prefix:"kaspadev"}'
   rq=enc('ArchiveRequest',reqhead(ident)+' '+qtext(key,branch,start,count,e));rp=enc('ArchiveReply',head(ident)+' '+text)
   d=dec('ArchiveReply',rp);assert 'historical_only: true'in d and 'watch_only: true'in d and 'current_balance_available:'not in d and 'ownership_verified:'not in d and d.count('entries {')==count
   pairs.append(dict(name=name,id=ident,root_public_key_name=next(r['name']for r in hd['roots']if r['public_extended_key']==key),branch=branch,start=start,count=count,ecdsa=e,request=rq.hex(),response=rp.hex(),entries=entries))
  bad=[]
  def fail(name,q,status,kind):bad.append(dict(name=name,request=q.hex(),status=status,kind=kind))
  valid=qtext(go,0,0,1,False);invalid=qtext('xprv',0,0,1,False)
  fail('wrong_root',enc('ArchiveRequest',reqhead(401,'00'*32)+' '+valid),9,'WrongRoot')
  fail('wrong_root_before_bad_key',enc('ArchiveRequest',reqhead(402,'00'*32)+' '+invalid),9,'WrongRoot')
  fail('wrong_row',enc('ArchiveRequest',reqhead(403,row_=5000 if row==4996 else 4996)+' '+valid),9,'WrongRoot')
  fail('invalid_key_prefix',enc('ArchiveRequest',reqhead(404)+' '+invalid),3,'InvalidQuery')
  fail('invalid_key_checksum',enc('ArchiveRequest',reqhead(405)+' '+qtext(hd['invalid'][0][1],0,0,1,False)),3,'InvalidQuery')
  fail('invalid_point',enc('ArchiveRequest',reqhead(406)+' '+qtext(hd['invalid'][3][1],0,0,1,False)),3,'InvalidQuery')
  fail('depth_limit',enc('ArchiveRequest',reqhead(407)+' '+qtext(hd['depth255'],0,0,1,False)),3,'InvalidQuery')
  for name,start,count in [('zero_range',0,0),('range_cap',0,65),('hardened',2**31,1),('range_overflow',2**31-1,2)]:
   fail(name,enc('ArchiveRequest',reqhead(408)+' '+qtext(go,0,start,count,False)),3,'InvalidQuery')
  fail('unknown_branch',enc('ArchiveRequest',reqhead(409)+' '+qtext(go,2,0,1,False)),3,'Malformed')
  fail('duplicate_oneof',bytes.fromhex(pairs[0]['request'])+b'\x22\x00',3,'Malformed')
  fail('unknown_field',bytes.fromhex(pairs[0]['request'])+b'\x40\x01',3,'Malformed')
  fail('missing_key',enc('ArchiveRequest',reqhead(410)+' hd_range {count:1}'),3,'Malformed')
  results.append(dict(row=row,root=orig['root'],archive_count=orig['count'],archive_raw_total=orig['total'],known_nonempty_control=known,cases=pairs,negative=bad))
 data=dict(scope='original historical Devnet archive, public-only relative HD range',prior_hd_fixture_sha256='d2710194e4d5d3ffaf863946896816d7dead3670a73b71af9a3a7f614e8e4a1e',
   prior_archive_fixture_sha256='1ce98a13602a4dfd996199e5f620cc4244e0c7e9b654f07f98f54d8d206d9d64',prior_archive_rpc_fixture_sha256='5d32ee20b2078c1573ac9f8a0c4bf553756836a0bb31780a7fb2268284349236',
   schema_sha256=hashlib.sha256((H/'archive_wallet.proto').read_bytes()).hexdigest(),rows=results,positive_derived_nonzero_balance=False)
 write(H/'fixture-manifest.json',json.dumps(data,indent=2)+'\n',o.check)
 lines=['namespace kaspa.archive_address_index','priv fn hex_hd_rpc(s:str)->Vec<u8>{let .Some(v)=unhex(s,s.len()/2) else{return []};move v}',
    'test "vm archive hd canonical request bounds and root routing fields" {']
 for a in results:
  for c in a['cases']:
   lines += [f' let .Ok(q)=read_query({lit(bytes.fromhex(c["request"]))}) else{{assert false;return}}',f' assert q.row=={a["row"]}&&q.id=={c["id"]}&&q.root==hex_hd_rpc("{a["root"]}")',
    ' let .Hd(d)=q.query else{assert false;return}',f' assert d.branch=={c["branch"]}&&d.start=={c["start"]}&&d.count=={c["count"]}&&d.ecdsa=={str(c["ecdsa"]).lower()}']
  for c in a['negative']:
   if c['kind']=='Malformed':lines += [f' assert read_query({lit(bytes.fromhex(c["request"]))}) is .Err(.Malformed)']
 lines+=['}']
 for a in results:
  row=a['row'];lines += [f'test "native archive hd exact authenticated root {row} public range protocol" {{',f' let .Ok(f)=archive_fixture({row}) else{{assert false;return}}',' let .Ok(st)=kaspa.utxo_availability.from_archive(f.bound) else{assert false;return}',' let .Ok(i)=bind(f.bound,st) else{assert false;return}']
  for c in a['cases']+[a['known_nonempty_control']]:
   lines += [f' let .Message(v)=dispatch(i,{lit(bytes.fromhex(c["request"]))}) else{{assert false;return}}',f' assert v=={lit(bytes.fromhex(c["response"]))}']
  for c in a['negative']:lines += [f' assert dispatch(i,{lit(bytes.fromhex(c["request"]))}) is .{c["kind"]}']
  lines+=['}']
 write(H/'hd_rpc_tests.blood','\n'.join(lines)+'\n',o.check)
 print('Exact official-public HD archive ranges:',[(a['row'],len(a['cases']),sum(x['count']for x in a['cases']),len(a['negative']))for a in results])
if __name__=='__main__':main()
