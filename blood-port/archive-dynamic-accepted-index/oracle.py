#!/usr/bin/env python3
"""Independent original ordered acceptance + selected tx reverse index.
Compares the sibling accepted-ID oracle, but derives from original exact
context/typed acceptance receipts and original body-reference source."""
from pathlib import Path
import hashlib,json,runpy,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
h=lambda b:hashlib.sha256(b).digest();sha=lambda b:h(b).hex();hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little')
def entry_bytes(x):return le(x['ordinal'],2)+hx(x['id'])+hx(x['fullHash'])
def group_bytes(x):
 return le(x['row'],2)+hx(x['id'])+hx(x['sequence'])+le(len(x['groups']),2)+b''.join(le(g['sourceRow'],2)+hx(g['sourceId'])+hx(g['bodyDigest'])+le(len(g['entries']),2)+b''.join(map(entry_bytes,g['entries'])) for g in x['groups'])
def group_object(rows):
 b=b'KBDACGR1'+le(len(rows),2)+le(sum(len(x['groups'])for x in rows),2)+le(sum(len(y['entries'])for x in rows for y in x['groups']),2)+b''.join(map(group_bytes,rows));return b+h(b)
def selection_bytes(chain,groups,refs):
 b=b'KBDACIX1'+le(len(chain),2)+le(groups,2)+le(len(refs),2)+b''.join(le(x['row'],2)+hx(x['id'])for x in chain)
 b+=b''.join(hx(x['id'])+b''.join(le(x[k],2)for k in ('height','accepting','group','sourceRow','ordinal'))for x in refs);return b+h(b)
def manifest(r):
 b=b'KBDACMF1'+le(r['revision'])+le(r['row'])+b''.join(hx(r[k])for k in ('jointGeneration','stateGeneration','checkpointPin','catalogPin','bodyIndexPin','bodyRefObject','proofReceipt','candidateGeneration','pathPin','acceptanceTablePin','groupObject','selectedObject'))
 b+=b''.join(le(r[k],2)for k in ('allAcceptingBlocks','allSourceGroups','allOccurrences','selectedRows','selectedSourceGroups','acceptedOccurrences','ordinary','coinbase'))+le(r['groupBytes'],4)+le(r['selectedBytes'],4);return b+h(b)
def build():
 m=runpy.run_path(str(P/'archive-dynamic-body-index/oracle.py'),run_name='prior_body_ref_oracle');D,BREFS,bodies,_,_,MROWS,*_=m['build']()
 assert D==json.loads((P/'archive-dynamic-body-index/oracle.json').read_text())
 byrow={x['row']:x for x in BREFS}
 s=json.loads((P/'archive-context-windows/source-receipt.json').read_text());g=json.loads((P/'genesis-bootstrap/source-receipt.json').read_text())['fixtures']['Devnet'];frames={x['row']:x for x in s['frames'][:320]}
 assert len(frames)==320
 tx={0:[dict(ordinal=0,id=g['genesis_tx_id'],fullHash=g['genesis_tx_full_hash'])]}
 for row,x in frames.items():
  assert len(x['ordinary_ids'])==len(x['ordinary_fulls'])
  tx[row]=[dict(ordinal=0,id=x['current_coinbase_id'],fullHash=x['current_coinbase_full'])]+[dict(ordinal=i,id=a,fullHash=b)for i,(a,b)in enumerate(zip(x['ordinary_ids'],x['ordinary_fulls']),1)]
  assert len(tx[row])==byrow[row]['transactions']
 ext=json.loads((P/'historical-transaction-replay-extended/source-receipt.json').read_text())['Custom450']['steps']
 later=json.loads((P/'historical-transaction-replay-later/source-receipt.json').read_text())['Custom450']['steps']
 receipt={int(k):v for k,v in {**ext,**later}.items()};assert set(receipt)==set(range(213,321))
 rows=[];a=b'KBACRPC1'+le(320);rpc=[];empty=0
 for row,x in frames.items():
  order=x['window']['ordered_mergeset'];assert order[0]==x['window']['selected'] and len(set(order))==len(order) and order==x['window']['blues']and not x['window']['reds']
  a+=le(row)+hx(x['id'])+le(len(order));groups=[];rpcgroups=[]
  if row in receipt:
   t=receipt[row];assert t['merges']==order and t['header']==x['id'] and t['root']==x['declared_utxo_root'] and t['declined']==0
   assert len(t['sources'])==len(order)
  else:assert all(len(tx[z])==1 for z in order)
  for idx,src in enumerate(order):
   ref=byrow[src];body=ref['bodyDigest'];source=ref['id'];entries=tx[src][:1]if idx==0 else []
   if row in receipt:
    rr=receipt[row]['sources'][idx];assert rr['row']==src and rr['id']==source and not rr['declined']
    assert len(rr['accepted'])==len(tx[src])-1
    for y in rr['accepted']:
     ord=y['ordinal'];assert y['row']==src and ord>0 and y['id']==tx[src][ord]['id'] and y['full_hash']==tx[src][ord]['fullHash'];entries=entries+[tx[src][ord]]
   empty+=not entries
   groups.append(dict(sourceRow=src,sourceId=source,bodyDigest=body,entries=entries))
   rpcgroups.append(dict(sourceRow=src,sourceId=source,entries=[{k:e[k]for k in ('ordinal','id')}for e in entries]))
   a+=hx(source)+le(len(entries))+b''.join(le(t['ordinal'])+hx(t['id'])for t in entries)
  rows.append(dict(row=row,id=x['id'],sequence=x['declared_sequence_root'],groups=groups))
  flat=[t['id']for y in rpcgroups for t in y['entries']];rpc.append(dict(row=row,id=x['id'],sources=rpcgroups,flatAccepted=flat,sourceGroups=len(groups),acceptedCount=len(flat)))
  if row in receipt:assert len(flat)==1+receipt[row]['accepted']
 R=json.loads((P/'archive-dynamic-joint-rpc-acceptance/ACCEPTANCE-ORACLE.json').read_text())
 assert R['records']==rpc and R['rows']==320 and R['sourceGroups']==936 and R['acceptedIds']==616 and R['emptySourceGroups']==empty==427 and sha(a)==R['acceptanceTablePin']=='4dd18e97dedf5a4d318fa6a5fadb8ba5d2b1d5af841d340ecdf96d1a53361633'
 shared=group_object(rows);assert len(shared)==126110
 key='group-object-'+sha(shared);objects={key:shared};reports=[];selections=[];trees=[];queries=[]
 J=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations']
 assert rows==sorted(rows,key=lambda x:x['row'])
 for jj,br in zip(J,D['reports']):
  chain=[dict(row=i,id=byrow[i]['id'])for i in jj['selectedPath']];rg=[];gn=0;occ=[]
  for height,c in enumerate(chain[1:],1):
   block=rows[c['row']-1];assert block['id']==c['id'] and block['groups'][0]['sourceId']==chain[height-1]['id']
   for i,group in enumerate(block['groups']):
    gn+=1
    for e in group['entries']:
     rg.append(dict(id=e['id'],height=height,accepting=c['row'],group=i,sourceRow=group['sourceRow'],ordinal=e['ordinal']))
     occ.append(dict(entry=e,acceptingId=c['id'],acceptingRow=c['row'],acceptingHeight=height,acceptingSequence=block['sequence'],sourceId=group['sourceId'],sourceRow=group['sourceRow'],sourceGroup=i,bodyReference=byrow[group['sourceRow']],archivalAcceptedPast=True,currentAdmission=False))
  rg.sort(key=lambda x:tuple(x[k]for k in ('id','height','accepting','group','sourceRow','ordinal')));occ.sort(key=lambda x:(x['entry']['id'],x['acceptingHeight'],x['acceptingRow'],x['sourceGroup'],x['sourceRow'],x['entry']['ordinal']))
  sel=selection_bytes(chain,gn,rg);assert len(sel)==(12782 if jj['revision']==1 else 5248)
  objects['selected-object-'+sha(sel)]=sel
  ordinary=sum(x['ordinal']>0 for x in rg)
  r={k:br[k]for k in ('revision','row','jointGeneration','stateGeneration','checkpointPin','catalogPin','proofReceipt','candidateGeneration')}
  r.update(bodyIndexPin=br['indexPin'],bodyRefObject=br['refObject'],pathPin=jj['pathPin'],acceptanceTablePin=sha(a),groupObject=sha(shared),selectedObject=sha(sel),allAcceptingBlocks=320,allSourceGroups=936,allOccurrences=616,selectedRows=len(chain),selectedSourceGroups=gn,acceptedOccurrences=len(rg),ordinary=ordinary,coinbase=len(rg)-ordinary,groupBytes=len(shared),selectedBytes=len(sel))
  assert len(rg)==(215 if jj['revision']==1 else 68) and ordinary==(107 if jj['revision']==1 else 0) and gn==(319 if jj['revision']==1 else 207)
  raw=manifest(r);assert len(raw)==464;r['indexPin']=sha(raw);reports.append(r);objects['manifest-'+r['jointGeneration']]=raw;selections.append((chain,rg));queries.append(occ);trees.append(dict(objects))
 assert selections[0]==selections[2] and queries[0]==queries[2] and len(objects)==6
 l={tuple(x.values())for x in selections[0][1]};hi={tuple(x.values())for x in selections[1][1]};assert l<hi and len(hi-l)==147
 high_occ=queries[1];old={x['entry']['id']for x in queries[0]};added=[x for x in high_occ if x['entry']['id']not in old]
 assert len(added)==147 and sum(x['entry']['ordinal']!=0 for x in added)==107 and all(x['sourceRow']not in (319,320)for x in high_occ)
 ids=dict(genesis_tx=tx[0][0]['id'],local211_coinbase=tx[211][0]['id'],ordinary_new=next(x['entry']['id']for x in added if x['entry']['ordinal']!=0),comp319_coinbase=tx[319][0]['id'],own320_coinbase=tx[320][0]['id'],own320_ordinary=tx[320][1]['id'],block_low=byrow[211]['id'],block_high=byrow[320]['id'],block_comp319=byrow[319]['id'],block_genesis=byrow[0]['id'])
 # A selected accepting block containing at least one source with no entries.
 ids['selected_with_empty_groups']=next(rows[x['row']-1]['id']for x in selections[0][0][1:] if any(not g['entries']for g in rows[x['row']-1]['groups']))
 summary=dict(scope='Original archival accepted transaction-ID index, exact ordered source groups and selected generation; no current',acceptanceTablePin=sha(a),allAcceptingBlocks=320,allSourceGroups=936,allOccurrences=616,emptySourceGroups=427,reports=reports,original_body_index_oracle_sha256=sha((P/'archive-dynamic-body-index/oracle.json').read_bytes()),sibling_acceptance_oracle_sha256=sha((P/'archive-dynamic-joint-rpc-acceptance/ACCEPTANCE-ORACLE.json').read_bytes()),index_files=len(objects),file_hashes={k:sha(v)for k,v in sorted(objects.items())},added_on_forward=147,ordinary_added_on_forward=107,removed_on_inverse=147,ordinary_removed_on_inverse=107,inverse_reuses_low_index=True,ids=ids,currentAdmission=False)
 return summary,rows,selections,queries,objects,trees,BREFS,tx
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();d,*_=build();f=H/'oracle.json';z=json.dumps(d,indent=2,sort_keys=True)+'\n'
 if o.check:assert f.read_text()==z
 else:f.write_text(z)
 print('Independent actual accepted source/index',d['allSourceGroups'],d['allOccurrences'],d['emptySourceGroups'],[(x['row'],x['acceptedOccurrences'],x['indexPin'])for x in d['reports']],flush=True)
