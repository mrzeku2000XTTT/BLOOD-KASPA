#!/usr/bin/env python3
"""Independent original scope4 joint chain/map and 16-shard UTXO oracle.
Uses prior independently verified physical formats, actual original headers
and exact scope4 typed row source receipt, never Blood output.
"""
from pathlib import Path
import argparse,json,hashlib,runpy,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda b:hashlib.sha256(b).digest();le=lambda n,s=8:n.to_bytes(s,'little');hx=bytes.fromhex
OLD=P/'archive-live-intermediate-reorg-oracle';MAP=P/'archive-full-selected-chain-regression-oracle'
def build():
 u=runpy.run_path(str(OLD/'oracle.py'),run_name='old_original_scope4_oracle');state,objects=u['build']();assert json.loads((OLD/'oracle.json').read_text())==state
 m=runpy.run_path(str(MAP/'generate.py'),run_name='old_independent_map_codec');headers=json.loads((P/'archive-context-windows/source-receipt.json').read_text())['source_rows']
 # Configured Devnet genesis canonical ID, derived from original prefix.
 import gzip
 with gzip.open(P.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz','rt')as f:
  config=json.loads(next(f));genesis=json.loads(next(f))['header']['hash']
 assert config['skip_proof_of_work']
 ids=[hx(genesis)]+[hx(x['id'])for x in headers]
 prev=bytes(32);old_groups=None;old_pages=None;reports=[];all_objs=dict(objects);map_unique={};n_total=[]
 for rev,g in enumerate(state['generations']):
  groups=m['partition_maps']([ids[i]for i in g['selectedPath']]);assert len(groups)==104
  pages=[];arr=[];image_pins=[];removed=[];added=[];changed_names=[];changes=[]
  for i,page in enumerate(groups):
   base=page if rev==0 else old_groups[i]
   # prior oracle returns map as physical dict of raw keys -> values.
   rm=sum(base[k]!=page.get(k)for k in base);ad=sum(page[k]!=base.get(k)for k in page)
   removed.append(rm);added.append(ad)
   if rev>0 and rm+ad==0:
    pin=old_pages[i];assert base==page;pages.append(pin);image_pins.append(pin['image']);arr.append(le(pin['revision'])+le(pin['count'],2)+hx(pin['digest'])+le(pin['length'],4));continue
   local=0 if rev==0 else old_pages[i]['revision']+1
   image,raw=m['image_and_object'](base,page,local,rev==0)
   dg=sha(raw);named='chain-page-'+dg;ip=sha(image)
   assert named not in map_unique or map_unique[named]==raw;map_unique[named]=raw;all_objs[named]=raw
   pin=dict(revision=local,count=len(page),digest=dg,length=len(raw),image=ip)
   pages.append(pin);image_pins.append(ip);arr.append(le(local)+le(len(page),2)+hx(dg)+le(len(raw),4));changed_names.append(named);changes.append(i)
  assert sha(b'KBVMAP01'+le(len(g['selectedPath']))+b''.join(le(i)+ids[i]for i in g['selectedPath']))==g['pathPin']
  high=len(g['selectedPath'])-1
  pre=b'KBVJMAP1'+le(rev)+le(g['row'])+hx(state['proof_source'])+hx(g['proofReceipt'])+hx(g['digest'])+hx(g['checkpointPin'])+hx(g['pathPin'])+prev+le(high)+b''.join(arr)
  raw=pre+h(pre);assert len(raw)==5040;pin=sha(raw);all_objs['joint-manifest-'+pin]=raw
  report=dict(g,jointGeneration=pin,jointPrevious=prev.hex(),stateGeneration=g['digest'],chainSource=state['proof_source'],highest=high,mapImageDigests=image_pins,mapRemoved=removed,mapAdded=added,changedMapPages=len(changes),removedIdsAbsent=True,mapPages=pages,changedMapObjects=changed_names,changedMapSlots=changes)
  reports.append(report);prev=h(raw);old_groups=groups;old_pages=pages
 assert sum(reports[2]['mapRemoved'])==10 and sum(reports[2]['mapAdded'])==10 # 5 forward replacements + 5 reverse deletions and inserts
 assert sum(reports[4]['mapRemoved'])==2 and sum(reports[4]['mapAdded'])==2
 # Exact state objects remain scope4 immutable; only new map/joint marker.
 return dict(scope='original scope4 archived joint selected chain and UTXO, single pointer; no current state',prior_scope4_oracle_sha256=sha((OLD/'oracle.json').read_bytes()),prior_full_map_oracle_sha256=sha((MAP/'generate.py').read_bytes()),route=state['route'],proof_source=state['proof_source'],actual_capture=state['actual_source_capture_sha256'],generations=reports,immutable_objects={n:sha(b)for n,b in sorted(all_objs.items())},unique_state_objects=len(objects),unique_map_objects=len(map_unique),joint_manifests=len(reports)),all_objs
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--emit',type=Path);a=p.parse_args();d,objs=build();text=json.dumps(d,indent=2,sort_keys=True)+'\n';f=H/'oracle.json'
 if a.check:assert f.read_text()==text
 else:f.write_text(text)
 if a.emit:
  a.emit.mkdir(parents=True)
  for n,b in objs.items():(a.emit/n).write_bytes(b)
 print('independent joint archived generations',[(g['row'],g['jointGeneration'],g['changedMapPages'])for g in d['generations']],'immutable',len(objs),flush=True)
