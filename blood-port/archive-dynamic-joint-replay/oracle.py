#!/usr/bin/env python3
"""Independent original archive state and selected-chain map byte oracle.
Existing independent shard/WAL and page codecs; bounded original typed rows
and selected path, no Blood output used as expected values."""
from pathlib import Path
import argparse,hashlib,json,sys,runpy,subprocess
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest();h=lambda b:hashlib.sha256(b).digest();hx=bytes.fromhex;le=lambda n,s=8:int(n).to_bytes(s,'little')
def build():
 later=P/'historical-transaction-replay-later'
 if not (later/'source-receipt.json').exists():subprocess.run([sys.executable,str(later/'materialize.py')],check=True,timeout=600)
 prior=P/'archive-history-bridge/generate.py';g={'__file__':str(prior)};exec(compile(prior.read_text().split('rows=(0,211,')[0],str(prior),'exec'),g)
 d=json.loads((P/'archive-dynamic-admission/FIXTURES.json').read_text());body_receipt=json.loads((P/'archive-dynamic-admission/VERIFICATION.json').read_text());assert body_receipt['archival_state_verified'] and body_receipt['archive_checkpoint']==d
 statecodec=runpy.run_path(str(P/'archive-ibd-durable-state/oracle.py'),run_name='independent_original_state_codec');physical=statecodec['physical'];muhash=statecodec['muhash'];redo=statecodec['redo']
 maps=runpy.run_path(str(P/'archive-full-selected-chain-regression-oracle/generate.py'),run_name='independent_original_map_codec')
 ids=[hx(x['header']['hash'])for x in g['blocks']];source=h(b'KBDJSRC1'+b''.join(hx(d[k])for k in ('local_prefix_pin','supplement_sha256','graph_pin','body_pin')))
 prev_state=bytes(32);prev_joint=bytes(32);old_state=None;old_groups=None;old_pages=None;state_objs={};map_objs={};joint_objs={};out=[];previous_path=[]
 for rev,row in enumerate((211,320,211)):
  rec=d['checkpoints'][str(row)];rows=g['states'][row];raw=[g['raw'](r)for r in rows];assert len(raw)==rec['count'] and muhash(raw)==rec['root'] and g['cp'](row).hex()==rec['pin']
  state=[{}for _ in range(16)]
  for r in raw:
   i,k,v=physical(r);assert k not in state[i];state[i][k]=v
  en=[];im=[];so=[];diffs=[]
  for i,new in enumerate(state):
   old=new if old_state is None else old_state[i];ob,image,rem,add=redo(old,new,rev);dg=sha(ob);name='shard-'+dg;assert state_objs.get(name,ob)==ob;state_objs[name]=ob;so.append(name);en.append(le(len(new),2)+hx(dg)+le(len(ob),4));im.append(sha(image));diffs.append([rem,add])
  data=b'KBBSH001'+le(rev)+b'\x06'+le(row)+hx(rec['id'])+hx(rec['root'])+hx(rec['sequence'])+le(len(rows))+prev_state+b''.join(en);manifest=data+h(data);assert len(manifest)==801;sd=sha(manifest);state_objs['manifest-'+sd]=manifest
  path=g['selected'](row);assert 319 not in path;pathpin=h(b'KBVMAP01'+le(len(path))+b''.join(le(i)+ids[i]for i in path));common=row;pathrem=[];pathadd=[]
  if rev:
   n=0
   while n<min(len(previous_path),len(path))and previous_path[n]==path[n]:n+=1
   assert n and previous_path[n-1]==211;common=211;pathrem=previous_path[n:][::-1];pathadd=path[n:]
  high=len(path)-1;groups=maps['partition_maps']([ids[i]for i in path]);assert len(groups)==104
  pages=[];arr=[];mimages=[];mrem=[];madd=[];changed=[];slots=[]
  for i,page in enumerate(groups):
   base=page if old_groups is None else old_groups[i];rm=sum(base[k]!=page.get(k)for k in base);ad=sum(page[k]!=base.get(k)for k in page);mrem.append(rm);madd.append(ad)
   if rev and rm+ad==0:
    old=old_pages[i];assert base==page;pages.append(old);mimages.append(old['image']);arr.append(le(old['revision'])+le(old['count'],2)+hx(old['digest'])+le(old['length'],4));continue
   local=0 if rev==0 else old_pages[i]['revision']+1;image,ob=maps['image_and_object'](base,page,local,rev==0);dg=sha(ob);name='chain-page-'+dg;assert map_objs.get(name,ob)==ob;map_objs[name]=ob;changed.append(name);slots.append(i);ip=sha(image);mimages.append(ip);pagepin=dict(revision=local,count=len(page),digest=dg,length=len(ob),image=ip);pages.append(pagepin);arr.append(le(local)+le(len(page),2)+hx(dg)+le(len(ob),4))
  pre=b'KBDJMAP1'+le(rev)+le(row)+source+hx(d['identity'])+hx(sd)+hx(rec['pin'])+pathpin+prev_joint+le(high)+b''.join(arr);raw_joint=pre+h(pre);assert len(raw_joint)==5040;jd=sha(raw_joint);joint_objs['joint-manifest-'+jd]=raw_joint
  status=dict(scope='archival skip-PoW dynamic joint journal only',archiveScope=6,revision=rev,row=row,id=rec['id'],root=rec['root'],sequence=rec['sequence'],count=len(rows),previous=prev_state.hex(),digest=sd,proofReceipt=d['identity'],checkpointPin=rec['pin'],verifiedDiskRoot=rec['root'],canonicalRows=len(rows),imageDigests=im,jointGeneration=jd,jointPrevious=prev_joint.hex(),stateGeneration=sd,chainSource=source.hex(),pathPin=pathpin.hex(),highest=high,mapImageDigests=mimages,mapRemoved=mrem,mapAdded=madd,changedMapPages=len(changed),removedIdsAbsent=True,common=common,removed=pathrem,added=pathadd,localExtraRow=319,localExtraSelected=False,archivalOnly=True,currentAdmissionAllowed=False,activeCurrentStateWriteAllowed=False)
  out.append(dict(**status,stateObjects=so,stateDiffCounts=diffs,mapPages=pages,changedMapObjects=changed,changedMapSlots=slots,selectedPath=path,selectedIDs=[ids[i].hex()for i in path]));old_groups=groups;old_state=state;old_pages=pages;prev_state=h(manifest);prev_joint=h(raw_joint);previous_path=path
 assert len(out[1]['added'])==40 and len(out[2]['removed'])==40 and out[0]['selectedIDs']==out[2]['selectedIDs'] and sum(out[1]['mapRemoved'])==1 and sum(out[1]['mapAdded'])==81 and sum(out[2]['mapRemoved'])==81 and sum(out[2]['mapAdded'])==1
 objects={**state_objs,**map_objs,**joint_objs};assert len(objects)==len(state_objs)+len(map_objs)+len(joint_objs)
 result=dict(scope='original dynamic actual ArchiveProof scope6 joint selected chain and typed UTXO; no current',route=[211,320,211],actual_dynamic_archive_receipt_sha256=sha((P/'archive-dynamic-admission/VERIFICATION.json').read_bytes()),actual_dynamic_archive_capture_sha256=sha((P/'archive-dynamic-admission/ACTUAL-DYNAMIC-ARCHIVE.json').read_bytes()),archive_proof_identity=d['identity'],source_pin=source.hex(),generations=out,immutable_objects={n:sha(x)for n,x in sorted(objects.items())},unique_state_objects=len(state_objs),unique_map_objects=len(map_objs),joint_manifests=len(joint_objs))
 return result,objects
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--emit',type=Path);o=p.parse_args();r,objs=build();txt=json.dumps(r,indent=2,sort_keys=True)+'\n';f=H/'oracle.json'
 if o.check:assert f.read_text()==txt
 else:f.write_text(txt)
 if o.emit:
  o.emit.mkdir();
  for n,b in objs.items():(o.emit/n).write_bytes(b)
 print('Independent scope6 original joint generations',[(z['row'],z['jointGeneration'],z['changedMapPages'])for z in r['generations']],'immutable',len(objs))
