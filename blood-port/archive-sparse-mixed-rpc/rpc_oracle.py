#!/usr/bin/env python3
"""Independent exact official response bytes from original public reference.
Only runtime-varying mixed proof/route and joint identity use the independently
reconstructed physical oracle, never native RPC output."""
from pathlib import Path
import runpy,sys,json,hashlib,subprocess,shutil
D=Path(__file__).resolve().parent;P=D.parent;sys.dont_write_bytecode=True
S=runpy.run_path(str(P/'archive-dynamic-joint-rpc-stats/rpc_oracle.py'),run_name='historical_statistics')
A=runpy.run_path(str(P/'archive-dynamic-joint-rpc-acceptance/rpc_oracle.py'),run_name='historical_acceptance')
Q=runpy.run_path(str(P/'archive-dynamic-joint-rpc-populated/rpc_oracle.py'),run_name='historical_populated')
L=runpy.run_path(str(P/'archive-dynamic-joint-rpc-lane-proof/rpc_oracle.py'),run_name='historical_lane')
B=runpy.run_path(str(P/'archive-dynamic-joint-rpc-body/rpc_oracle.py'),run_name='historical_body')
R=runpy.run_path(str(P/'archive-dynamic-joint-rpc-range/rpc_oracle.py'),run_name='historical_range')
sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex
proto,roundtrip=S['proto'],S['roundtrip']
def custom(which,txt):
 return subprocess.check_output([S['PRO'],f'-I{D}',f'--encode=blood.archive.mixed.v1.MixedArchiveStats{which}','mixed_stats.proto'],input=txt.encode())
def custom_roundtrip(which,b):
 t=subprocess.check_output([S['PRO'],f'-I{D}',f'--decode=blood.archive.mixed.v1.MixedArchiveStats{which}','mixed_stats.proto'],input=b).decode()
 assert custom(which,t)==b;return t
def statsreq(d,n,pin=None):return custom('Request',f'id:{n} joint_generation:{S["octets"](pin or d["joint_generation"])}')
def statsresp(d,n):return custom('Response',S['stats_text'](dict(d,id=n)))
def prepare():
 g,t,pop,meta=Q['source']();lg,lrows,lmeta=L['source']()
 assert lg['ids']==g['ids'] and t['acceptanceTablePin']=='4dd18e97dedf5a4d318fa6a5fadb8ba5d2b1d5af841d340ecdf96d1a53361633'
 assert lmeta['tablePin']=='516d16a980f2a38de517abb91854ef7061d3fe841a4fbdfb27c99d7ef70d246c'
 return g,t,pop,meta,lrows,lmeta
def build(physical,prepared=None):
 g,t,pop,meta,lrows,lmeta=prepared or prepare();j=physical['generations'][1];z=physical['binding'];assert j['row']==320 and j['archiveScope']==7 and j['proofReceipt']==z['mixed_identity']
 d=S['sg'](1);old_gen=d['joint_generation'];d.pop('summary_pin')
 assert d['checkpoint_utxo_root']==j['root'] and d['checkpoint_sequence']==j['sequence'] and d['selected_height']==j['highest'] and d['sink_hash']==j['id']
 d.update(joint_generation=j['jointGeneration'],state_generation=j['stateGeneration'],checkpoint_pin=j['checkpointPin'],selected_path_pin=j['pathPin'],scope='Custom450 skip-PoW mixed source archive; no current virtual authority',archive_scope=7,mixed_proof_identity=z['mixed_identity'],original_content_identity=z['original_identity'],recorded_source_digest=z['recorded_pin'],fresh_route_pin=z['route_pin'],mixed_source_receipt=z['source_receipt'],recorded_bodies=11,newly_received_bodies=97,chain_source_pin=z['source_pin'])
 raw=custom('Response',S['stats_text'](d));d['summary_pin']=sha(b'KBMSTAT1'+raw)
 base='/blood.archive.v1.MixedChainArchive/';path=base+'MessageStream_'+j['jointGeneration'];spath=base+'ReadStats_'+j['jointGeneration']
 cases=[]
 def add(name,q,ans,where=path,code=0):cases.append((name,q,code,ans,where))
 # Historical-only sink and explicit unavailable original virtual estimates.
 c=S['build'](1)[0][0];add(c[0],c[1],c[3])
 add('mixed-provenance-stats',[statsreq(d,1),statsreq(d,9)],[statsresp(d,1),statsresp(d,9)],spath)
 # Exact source accepted IDs, including selected-chain fork.
 ds=[A['diff'](g,t,320,st,None,True)for st in (211,256,319)]
 add('accepted-chain-and-forks',[A['request'](g,n,ds[n-1]['start'],None,True)for n in (1,2,3)],[A['response'](n,ds[n-1])for n in (1,2,3)])
 v,vi=Q['v2_resp'](g,t,pop,1,320,319,3,None);ids=[e['id']for e in pop[320]][::-1];selector=('hash',g['ids'][320]);tx,ti=Q['tx_resp'](g,pop,2,320,selector,ids)
 add('populated-v2-and-accepting-block',[Q['v2_req'](1,g['ids'][319],3,None),Q['tx_req'](2,selector,ids)],[v,tx])
 # Verify that original receipt-derived KIP21 lane proof works after scope7
 # reopen, including non-inclusion and explicit archival side-block refusal.
 lq=[];la=[];pi=[]
 for n,(r,key) in enumerate([(320,k)for k in L['KEYS']]+[(206,L['CB'])],1):
  x=lrows[r];lq.append(L['wire_req'](n,x['point'],key));items=[(hx(l['key']),L['leaf'](hx(l['tip']),l['score']))for l in x['lanes']]
  proof,val=L['canonical_proof'](items,key);assert L['verify_root'](key,val,proof).hex()==x['root']
  lane=next((l for l in x['lanes']if hx(l['key'])==key),None);assert (val is None)==(lane is None)
  f=f'smtProof:{L["quote"](proof)}'
  if lane:f+=f' laneTip:{L["quote"](hx(lane["tip"]))} laneBlueScore:{lane["score"]}'
  f+=' '+' '.join(f'{field}:{L["quote"](hx(x[k]))}'for field,k in [('payloadAndCtxDigest','payload'),('parentSeqCommit','parent_seq'),('inactivityShortcut','shortcut_seq')])
  la.append(proto('KaspadResponse',f'id:{n} getSeqCommitLaneProofResponse {{{f}}}'))
  pi.append(dict(id=n,row=r,key=key.hex(),present=lane is not None,lane=lane,terminal=proof[32],proofBytes=len(proof),proofSha256=sha(proof),root=x['root'],sequence=x['sequence']))
 for n,(r,e)in enumerate(((319,'block not in active archived selected chain'),(203,'block before explicit archival proof floor')),6):
  lq.append(L['wire_req'](n,g['ids'][r],L['CB']));la.append(L['wire_err'](n,e))
 add('lane-inclusion-noninclusion-and-refusals',lq,la)
 # Local complement 319 is explicitly local, not part of 108 remote bodies.
 # Body 320 and source 319 remain distinguishable from selected-chain status.
 pairs=[B['get_full'](g,n,row)for n,row in enumerate((211,319,320),1)]
 add('complete-original-bodies',[q for q,a in pairs],[a for q,a in pairs])
 good=c[1][0];sq=statsreq(d,1)
 add('current-official-path',[good],[],'/protowire.RPC/MessageStream',12)
 add('scope6-namespace-with-scope7-generation',[good],[],'/blood.archive.v1.ChainArchive/MessageStream_'+j['jointGeneration'],12)
 add('scope7-namespace-with-scope6-generation',[good],[],base+'MessageStream_'+old_gen,12)
 add('old-scope6-stats-pin',[statsreq(d,1,old_gen)],[],spath,9)
 add('malformed-after-valid',[good,b'\xff'],[],path,3)
 add('duplicate-request-id',[good,good],[],path,3)
 add('wrong-schema-on-stats',[good],[],spath,3)
 add('current-notification',[proto('KaspadRequest','id:1 notifyVirtualChainChangedRequest{}')],[],path,12)
 for name,req,code,ans,p in cases:
  for r in ans:
   if p==spath:custom_roundtrip('Response',r)
   else:roundtrip('KaspadResponse',r)
 assert len(cases)==14 and len(pi)==5
 return cases,dict(stats=d,acceptance=ds,populated=vi,accepting_block=ti,lane_proofs=pi,lane_table=lmeta),lrows
def verify_actual_lane(raws,info,rows):
 return [L['actual_proof'](raws[x['id']-1],x,rows)for x in info['lane_proofs']]
if __name__=='__main__':
 # Deterministic independent source smoke with arbitrary *diagnostic* pins;
 # actual runtime uses independently derived observed route/recorded pins.
 f=runpy.run_path(str(P/'archive-sparse-mixed-admission/physical_oracle.py'),run_name='mixed_physical')
 d,_=f['build']('11'*32,'22'*32);c,i,_=build(d)
 print('independent scope7 query plan',len(c),'connections',sum(len(x[3])for x in c),'responses',i['stats']['selected_prefix_accepted_id_occurrences'],'selected accepted IDs',flush=True)
