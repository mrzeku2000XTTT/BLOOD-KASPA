#!/usr/bin/env python3
"""Independent original archive block metadata/page bytes. No Blood output."""
from pathlib import Path
import hashlib,gzip,json,argparse,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;h=lambda b:hashlib.sha256(b).digest();sha=lambda b:h(b).hex();hx=bytes.fromhex;le=lambda n,s=8:int(n).to_bytes(s,'little');ZERO=bytes(32)
def block_row(x):
 origin={'original-local-prefix':0,'recorded-remote-body':1,'independent-local-complement':2}[x['origin']]
 relative={'selected-archive':0,'anchor-past-nonselected-archive':1,'verified-archive-outside-anchor':2}[x['relativeStatus']]
 parent=x['selectedParentRow'];height=x['selectedHeight'];parents=x['directParents']
 return hx(x['id'])+le(x['row'])+le(parent if parent is not None else 2**64-1)+(hx(x['selectedParentId'])if parent is not None else ZERO)+b''.join(hx(x[k])for k in ('headerDigest','bodyDigest','merkle','utxoRoot','sequence'))+b''.join(le(x[k])for k in ('timestamp','daa','blue'))+le(x['bits'],4)+hx(x['blueWork'])+le(height if height is not None else 2**64-1)+bytes([origin,relative,x['completeStateAvailable'],x['mergeMetadataAvailable']])+le(x['transactions'],2)+le(len(parents),2)+b''.join(map(hx,parents))
def report_bytes(x):
 b=b'KBDMCAT1'+le(x['revision'])+le(x['row'])+b''.join(hx(x[k])for k in ('anchorId','jointGeneration','stateGeneration','checkpointPin','proofReceipt','chainSource','pathPin'))
 b+=b''.join(le(x[k],2)for k in ('total','selected','pastNonselected','outsideAnchor','recordedOrigin','snapshots'))
 b+=b''.join(le(p['count'],2)+hx(p['digest'])+le(p['length'],4)for p in x['pages']);return b+h(b)
def build():
 s=json.loads((P/'archive-context-windows/source-receipt.json').read_text());src=P.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 assert sha(src.read_bytes())==s['source_sha256']
 with gzip.open(src,'rt')as f:
  config=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(321)]
 assert config['skip_proof_of_work']
 genesis=json.loads((P/'genesis-bootstrap/source-receipt.json').read_text())['fixtures']['Devnet'];header=[genesis['header_preimage']]+[b['header_preimage']for b in s['source_rows'][:320]];body=[genesis['body_fixture']]+[b['body_wire']for b in s['source_rows'][:320]]
 ids=[b['header']['hash']for b in blocks];assert ids==[genesis['genesis_hash']]+[b['id']for b in s['source_rows'][:320]]
 at={x:i for i,x in enumerate(ids)};parents=[[]]+[b['header']['parentsByLevel'][0]for b in blocks[1:]];past=[{0}];ctx={x['row']:x for x in s['frames']}
 for row in range(1,321):
  p=[at[x]for x in parents[row]];assert all(x<row for x in p);past.append({row}.union(*(past[i]for i in p)));assert p[0]==ctx[row]['window']['selected']
 joint=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())
 maps=[];reports=[];objects={};trees=[];sofar={}
 for g in joint['generations']:
  row=g['row'];selected=g['selectedPath'];assert 319 not in past[row];height={n:i for i,n in enumerate(selected)};rows=[]
  for i,b in enumerate(blocks):
   z=b['header'];sp=at[parents[i][0]]if i else None
   rel='selected-archive'if i in height else 'anchor-past-nonselected-archive'if i in past[row]else 'verified-archive-outside-anchor'
   origin='original-local-prefix'if i<=211 else'independent-local-complement'if i==319 else'recorded-remote-body'
   x=dict(id=z['hash'],row=i,selectedParentRow=sp,selectedParentId=ids[sp]if sp is not None else None,headerDigest=sha(hx(header[i])),bodyDigest=sha(hx(body[i])),merkle=z['hashMerkleRoot'],utxoRoot=z['utxoCommitment'],sequence=z['acceptedIdMerkleRoot'],timestamp=z['timestamp'],daa=z['daaScore'],blue=z['blueScore'],bits=z['bits'],blueWork=z['blueWork'],selectedHeight=height.get(i),origin=origin,relativeStatus=rel,completeStateAvailable=i==0 or i>=211,mergeMetadataAvailable=i==0 or i>=212,transactions=len(b['transactions']),directParents=parents[i],candidateOnly=False,archiveContextVerified=True,currentAdmission=False,currentSpendabilityKnown=False)
   assert len(hx(x['blueWork']))==24 and len(block_row(x))==308+32*len(parents[i]);rows.append(x)
  rows.sort(key=lambda x:x['id']);refs=[];pages=[]
  for i in range(16):
   r=[x for x in rows if hx(x['id'])[0]>>4==i];b=b'KBDMPAG1'+bytes([i])+le(len(r),2)+b''.join(le(len(block_row(x)),4)+block_row(x)for x in r);b+=h(b);dg=sha(b);name='metadata-page-'+dg
   assert name not in objects or objects[name]==b;objects[name]=b;sofar[name]=b
   refs.append(dict(count=len(r),digest=dg,length=len(b)));pages.append(name)
  r=dict(revision=g['revision'],row=row,anchorId=g['id'],jointGeneration=g['jointGeneration'],stateGeneration=g['stateGeneration'],checkpointPin=g['checkpointPin'],proofReceipt=g['proofReceipt'],chainSource=g['chainSource'],pathPin=g['pathPin'],total=321,selected=len(height),pastNonselected=len(past[row])-len(height),outsideAnchor=321-len(past[row]),recordedOrigin=108,snapshots=111,pages=refs)
  b=report_bytes(r);assert len(b)==900;dg=sha(b);name='metadata-manifest-'+g['jointGeneration'];objects[name]=b;sofar[name]=b
  reports.append(dict(**r,catalogPin=dg));maps.append(rows);trees.append(dict(sofar))
 assert maps[0]==maps[2] and reports[0]['pages']==reports[2]['pages'] and reports[0]['catalogPin']!=reports[2]['catalogPin']
 # Exact candidate-only lookup oracle for previously actually recorded full
 # discovery and 37-observation real process restart prefix.
 dynamic=json.loads((P/'archive-live-dynamic-receiver/ACTUAL-DYNAMIC.json').read_text());fix=json.loads((P/'archive-live-dynamic-receiver/FIXTURES.json').read_text())
 ev=dynamic['cases'][0]['events'];order=fix['body_order'];rec=[x for x in ev if x['direction']=='recv'and x['field']==2];assert len(rec)==108
 unwrap=runpy.run_path(str(P/'archive-live-on-demand-peer/verify_live.py'),run_name='prior_actual_envelope_decoder')['envelope']
 rec_digest={}
 for n,e in zip(order,rec):field,req,res,payload=unwrap(hx(e['wire_hex']));assert field==2 and req==0;rec_digest[ids[n]]=sha(payload)
 cases=dict(first_body=ids[order[0]],first_unreceived_at37=ids[order[11]],last_body=ids[order[-1]],local319=ids[319],high320=ids[320],low211=ids[211],genesis=ids[0])
 descriptor=dict(scope='original archive verified block context metadata by hash; immutable cache keyed existing scope6 joint generation; no current',source_sha256=s['source_sha256'],reports=reports,original_joint_oracle_sha256=sha((P/'archive-dynamic-joint-replay/oracle.json').read_bytes()),unique_page_objects=len([k for k in objects if k.startswith('metadata-page-')]),unique_cache_objects=len(objects),cache_file_hashes={k:sha(v)for k,v in sorted(objects.items())},example_ids=cases,rows321_per_generation=True,candidates_only_cannot_mint_archive=True)
 return descriptor,maps,objects,trees,order,ids,rec_digest
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();d,*_=build();p=H/'oracle.json';v=json.dumps(d,indent=2,sort_keys=True)+'\n'
 if o.check:assert p.read_text()==v
 else:p.write_text(v)
 print('Independent actual metadata',[(x['row'],x['selected'],x['pastNonselected'],x['outsideAnchor'],x['catalogPin'])for x in d['reports']],d['unique_cache_objects'],'cache objects')
