#!/usr/bin/env python3
"""Original stats/accepted-path differential and explicit cold source
readiness, exact protobuf independent of runtime returned fields."""
from pathlib import Path
import runpy,sys,hashlib,subprocess,json
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
S=runpy.run_path(str(P/'archive-dynamic-joint-rpc-stats/rpc_oracle.py'),run_name='prior_original_stats')
A=runpy.run_path(str(P/'archive-dynamic-joint-rpc-acceptance/rpc_oracle.py'),run_name='prior_original_acceptance')
proto,roundtrip=S['proto'],S['roundtrip'];sha=lambda b:hashlib.sha256(b).hexdigest()
def custom(which,txt):
 return subprocess.check_output([S['PRO'],f'-I{D}',f'--encode=blood.archive.coldmixed.v1.ColdMixedArchiveStats{which}','cold_stats.proto'],input=txt.encode())
def check_custom(which,b):
 t=subprocess.check_output([S['PRO'],f'-I{D}',f'--decode=blood.archive.coldmixed.v1.ColdMixedArchiveStats{which}','cold_stats.proto'],input=b).decode();assert custom(which,t)==b;return t
def statsreq(d,n,pin=None):return custom('Request',f'id:{n} joint_generation:{S["octets"](pin or d["joint_generation"])}')
def statsresp(d,n):return custom('Response',S['stats_text'](dict(d,id=n)))
def build(physical,fresh,rev,prepared=None):
 g,t=prepared or A['table']();z=physical['binding'];j=physical['generations'][rev];tip=j['row'];assert j['archiveScope']==7 and j['proofReceipt']==z['mixed_identity'] and tip==(320 if rev==1 else 211)
 d=S['sg'](rev,g);d.pop('summary_pin')
 assert d['checkpoint_utxo_root']==j['root']and d['checkpoint_sequence']==j['sequence']and d['selected_height']==j['highest']and d['sink_hash']==j['id']
 d.update(joint_generation=j['jointGeneration'],state_generation=j['stateGeneration'],checkpoint_pin=j['checkpointPin'],selected_path_pin=j['pathPin'],scope='Custom450 skip-PoW cold mixed source archive; no current virtual authority',archive_scope=7,mixed_proof_identity=z['mixed_identity'],original_content_identity=z['original_identity'],recorded_source_digest=z['recorded_pin'],fresh_route_pin=z['route_pin'],mixed_source_receipt=z['source_receipt'],recorded_bodies=11,newly_received_bodies=97,chain_source_pin=z['source_pin'],cold_recorded_fresh_receipt=fresh,cold_recorded_events=158,cold_revalidated=True,read_only=True,no_redial=True)
 d['summary_pin']=sha(b'KBCSTAT1'+custom('Response',S['stats_text'](d)))
 base='/blood.archive.v1.ColdMixedArchive/';path=base+'MessageStream_'+j['jointGeneration'];spath=base+'ReadStats_'+j['jointGeneration']
 old=physical['generations'][2 if rev==1 else 1]['jointGeneration'];c=S['build'](rev,g)[0][0]
 ds=[A['diff'](g,t,tip,start,None,True)for start in ((211,319)if rev==1 else(320,319))]
 good=c[1][0]
 out=[(c[0],c[1],0,c[3],path),
 ('cold-scope7-readiness',[statsreq(d,1),statsreq(d,9)],0,[statsresp(d,1),statsresp(d,9)],spath),
 ('selected-transition-differential',[A['request'](g,n,x['start'],None,True)for n,x in enumerate(ds,1)],0,[A['response'](n,x)for n,x in enumerate(ds,1)],path),
 ('other-generation-route',[good],12,[],base+'MessageStream_'+old),
 ('other-generation-stats-pin',[statsreq(d,1,old)],9,[],spath),
 ('current-official-route',[good],12,[],'/protowire.RPC/MessageStream')]
 for name,req,code,ans,p in out:
  for r in ans:
   if p==spath:check_custom('Response',r)
   else:roundtrip('KaspadResponse',r)
 return out,d,ds
