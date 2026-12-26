#!/usr/bin/env python3
"""Independent public original archive + physical map stats. Official
schemas only for truthful sink fields/refusals, own scoped stats schema."""
from pathlib import Path
import sys,runpy,json,hashlib,subprocess,shutil
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
r=runpy.run_path(str(P/'archive-dynamic-joint-rpc-range/rpc_oracle.py'),run_name='original_range')
proto,roundtrip,topology,graph=(r[x]for x in ('proto','roundtrip','topology','graph'))
sha=lambda raw:hashlib.sha256(raw).hexdigest()
PRO=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13')
SCOPE="Custom450 skip-PoW archive; no current virtual authority"
COUNT_REFUSAL="archival coverage is not estimated block count; current virtual DAA and retention root unavailable"
DAG_REFUSAL="current virtual parents, difficulty, past median time, DAA and pruning authority unavailable"
def custom(which,txt):
 assert PRO
 return subprocess.check_output([PRO,f'-I{H}',f'--encode=blood.archive.v1.{which}','archive_stats.proto'],input=txt.encode())
def custom_roundtrip(which,b):
 txt=subprocess.check_output([PRO,f'-I{H}',f'--decode=blood.archive.v1.{which}','archive_stats.proto'],input=b)
 assert custom(which,txt.decode())==b
 return txt.decode()
def octets(h):return '"'+''.join('\\%03o'%x for x in bytes.fromhex(h))+'"'
def qstr(s):return json.dumps(s)
def stats_text(d):
 fields=[]
 for k,v in d.items():
  if isinstance(v,bool):fields.append(f'{k}:{str(v).lower()}')
  elif isinstance(v,int):fields.append(f'{k}:{v}')
  elif isinstance(v,list):fields.extend(f'{k}:{octets(h)}'for h in v)
  elif k=='scope':fields.append(f'{k}:{qstr(v)}')
  else:fields.append(f'{k}:{octets(v)}')
 return ' '.join(fields)
def sg(rev,prepared=None):
 g=prepared or topology();j=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][rev];tip=j['row'];view=graph(g,tip);b=g['blocks'][tip]['header']
 assert [g['ids'][i]for i in view['chain']]==j['selectedIDs'];assert b['hash']==j['id'] and b['utxoCommitment']==j['verifiedDiskRoot'] and b['acceptedIdMerkleRoot']==j['sequence']
 # Verify original accepted chain count using prior independent source
 # receipts; no dependency on actual response table output.
 f=P/'archive-dynamic-joint-rpc-acceptance/ACCEPTANCE-ORACLE.json';assert sha(f.read_bytes())=='cafcb5179513c90de7b7fc95eab15d30be4ce094ee31a26f8ff9b65f0a121d40'
 t=json.loads(f.read_text());accepted=sum(t['records'][i-1]['acceptedCount']for i in view['chain']if i)
 blocks=g['blocks'];assert len(blocks)==321 and all(q['transactions']for q in blocks)
 # Bridge retains genesis plus all source-sealed complete checkpoints
 # row211..320. This count is not an assertion of physical retention.
 d=dict(joint_generation=j['jointGeneration'],revision=rev,scope=SCOPE,sink_row=tip,sink_hash=b['hash'],sink_blue_score=b['blueScore'],sink_daa_score=b['daaScore'],sink_timestamp_ms=b['timestamp'],sink_bits=b['bits'],sink_blue_work_be=int(b['blueWork'],16).to_bytes(24,'big').hex(),sink_header_declared_pruning_point=b['pruningPoint'],checkpoint_utxo_root=b['utxoCommitment'],checkpoint_sequence=b['acceptedIdMerkleRoot'],state_generation=j['stateGeneration'],checkpoint_pin=j['checkpointPin'],selected_height=j['highest'],selected_hashes_including_genesis=len(view['chain']),coverage_headers=tip+1,coverage_complete_bodies=sum(bool(x['transactions'])for x in blocks[:tip+1]),coverage_body_transaction_occurrences=sum(len(x['transactions'])for x in blocks[:tip+1]),retained_headers=len(blocks),retained_complete_bodies=sum(bool(x['transactions'])for x in blocks),retained_body_transaction_occurrences=sum(len(x['transactions'])for x in blocks),coverage_tip_hashes=[g['ids'][i]for i in view['tips']],coverage_sink_anticone=len(view['anticone']),verified_checkpoint_utxo_rows=j['count'],selected_prefix_accepted_id_occurrences=accepted,coverage_complete_snapshot_count=1+max(0,tip-210),retained_complete_snapshot_count=111,current_admission_allowed=False,actual_virtual_authority=False,active_current_state_write_allowed=False,current_pruning_authority=False,archival_only=True,skip_pow=True,selected_path_pin=j['pathPin'])
 pre=custom('ArchiveStatsResponse',stats_text(d));d['summary_pin']=sha(b'KBASTAT1'+pre)
 return d
def statsreq(d,n,pin=None):return custom('ArchiveStatsRequest',f'id:{n} joint_generation:{octets(pin or d["joint_generation"])}')
def statsresp(d,n):return custom('ArchiveStatsResponse',stats_text(dict(d,id=n)))
def build(rev,prepared=None):
 d=sg(rev,prepared);base='/blood.archive.v1.ChainArchive/MessageStream_';statsbase='/blood.archive.v1.ChainArchive/ReadStats_';path=base+d['joint_generation'];spath=statsbase+d['joint_generation']
 cmds=[('GetSinkRequest','GetSinkResponse',f'sink:"{d["sink_hash"]}"'),('getSinkBlueScoreRequest','getSinkBlueScoreResponse',f'blueScore:{d["sink_blue_score"]}'),('getBlockCountRequest','getBlockCountResponse',f'error {{message:{qstr(COUNT_REFUSAL)}}}'),('getBlockDagInfoRequest','getBlockDagInfoResponse',f'error {{message:{qstr(DAG_REFUSAL)}}}')]
 req=[proto('KaspadRequest',f'id:{i} {q} {{}}')for i,(q,a,f) in enumerate(cmds,1)]
 ans=[proto('KaspadResponse',f'id:{i} {a} {{{f}}}')for i,(q,a,f) in enumerate(cmds,1)]
 one=statsreq(d,1);good=req[0]
 cs=[('official-historical-sink-and-unsupported-virtual',req,0,ans,path)]
 if rev==1:
  ids=[1,9];cs.append(('scoped-archive-stats',[statsreq(d,i)for i in ids],0,[statsresp(d,i)for i in ids],spath))
  cs.extend([('current-official-path',[good],12,[],'/protowire.RPC/MessageStream'),('wrong-generation',[good],12,[],base+'ff'*32),('forged-stats-generation',[statsreq(d,1,'ff'*32)],9,[],spath),('wrong-schema-on-stats',[good],3,[],spath),('malformed-after-valid-stats',[one,b'\xaa'],3,[],spath),('original-getheaders-unimplemented',[proto('KaspadRequest','id:1 getHeadersRequest{}')],12,[],path)])
  assert len(cs)==8
 else:
  cs.append(('inverse-scoped-archive-stats',[one],0,[statsresp(d,1)],spath))
  old=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'][1]['jointGeneration']
  cs.extend([('old-high-stats-path',[one],12,[],statsbase+old),('old-high-stats-pin',[statsreq(d,1,old)],9,[],spath),('duplicate-archive-stats-id',[one,one],3,[],spath),('live-current-sync-refused',[proto('KaspadRequest','id:1 getSyncStatusRequest{}')],12,[],path)])
  assert len(cs)==6
 for name,req,c,ans,p in cs:
  for v in ans:
   if '/ReadStats_' in p:custom_roundtrip('ArchiveStatsResponse',v)
   else:roundtrip('KaspadResponse',v)
 return cs,d
def cases(rev):return build(rev)[0]
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');o=p.parse_args()
 g=topology();rows=[]
 for rev in (1,2):
  cs,d=build(rev,g);rows.append(dict(statistics=d,cases=[dict(case=n,code=c,requests=len(q),responses=len(a),path=p,responseSha256=[sha(y)for y in a])for n,q,c,a,p in cs]))
  print('Independent archive counts',rev,d['coverage_headers'],d['coverage_body_transaction_occurrences'],d['retained_headers'],d['retained_body_transaction_occurrences'],'selected',d['selected_hashes_including_genesis'],'accepted',d['selected_prefix_accepted_id_occurrences'],'UTXO',d['verified_checkpoint_utxo_rows'],'pin',d['summary_pin'],flush=True)
 out=dict(scope='independently source-derived historical statistics, not current virtual DAA or retention count estimates',generations=rows);f=H/'STATS-ORACLE.json';s=json.dumps(out,indent=2)+'\n'
 if o.check:assert f.read_text()==s
 else:f.write_text(s)
