#!/usr/bin/env python3
"""Independent original scope6 immutable joint, metadata/body/acceptance
objects and one virtual generation manifest. No native output used."""
from pathlib import Path
import hashlib,json,runpy,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
h=lambda b:hashlib.sha256(b).digest();sha=lambda b:h(b).hex();hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little')
KEYS=('previous','id','jointGeneration','stateGeneration','checkpointPin','pathPin','root','sequence','catalogPin','bodyIndexPin','bodyRefObject','acceptedIndexPin','acceptanceTablePin','groupObject','selectedObject','proofReceipt','candidateGeneration')
NUMS=('utxoCount','selectedRows','acceptedOccurrences','ordinary','chainRemoved','chainAdded','utxoRemoved','utxoAdded','acceptedRemoved','acceptedAdded')
def manifest(r):
 b=b'KBDVCOM1'+le(r['revision'])+le(r['row'])+b''.join(hx(r[k])for k in KEYS)+b''.join(le(r[k],2)for k in NUMS);return b+h(b)
def build():
 jm=runpy.run_path(str(P/'archive-dynamic-joint-replay/oracle.py'),run_name='joint_oracle');J,JO=jm['build']()
 assert J==json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())
 mm=runpy.run_path(str(P/'archive-dynamic-block-catalog/oracle.py'),run_name='meta_oracle');M,_,_,MT,*_=mm['build']()
 bm=runpy.run_path(str(P/'archive-dynamic-body-index/oracle.py'),run_name='body_oracle');B,_,_,_,BT,*_=bm['build']()
 am=runpy.run_path(str(P/'archive-dynamic-accepted-index/oracle.py'),run_name='acceptance_oracle');A,_,_,_,_,AT,*_=am['build']()
 assert M==json.loads((P/'archive-dynamic-block-catalog/oracle.json').read_text()) and B==json.loads((P/'archive-dynamic-body-index/oracle.json').read_text()) and A==json.loads((P/'archive-dynamic-accepted-index/oracle.json').read_text())
 prior='00'*32;reports=[];trees=[];objects={};joint_names=set()
 for i,(j,m,b,a)in enumerate(zip(J['generations'],M['reports'],B['reports'],A['reports'])):
  assert (j['revision'],m['revision'],b['revision'],a['revision'])==(i,i,i,i) and j['stateGeneration']==m['stateGeneration']==b['stateGeneration']==a['stateGeneration']
  assert j['jointGeneration']==m['jointGeneration']==b['jointGeneration']==a['jointGeneration'] and j['checkpointPin']==m['checkpointPin']==b['checkpointPin']==a['checkpointPin']
  assert j['proofReceipt']==m['proofReceipt']==b['proofReceipt']==a['proofReceipt']and m['catalogPin']==b['catalogPin']==a['catalogPin'] and b['indexPin']==a['bodyIndexPin'] and b['refObject']==a['bodyRefObject'] and j['pathPin']==a['pathPin']
  r={k:j[k]for k in ('revision','row','id','jointGeneration','stateGeneration','checkpointPin','pathPin','root','sequence','proofReceipt')}
  r.update(previous=prior,catalogPin=m['catalogPin'],bodyIndexPin=b['indexPin'],bodyRefObject=b['refObject'],acceptedIndexPin=a['indexPin'],acceptanceTablePin=a['acceptanceTablePin'],groupObject=a['groupObject'],selectedObject=a['selectedObject'],candidateGeneration=a['candidateGeneration'],utxoCount=j['count'],selectedRows=a['selectedRows'],acceptedOccurrences=a['acceptedOccurrences'],ordinary=a['ordinary'],chainRemoved=len(j['removed']),chainAdded=len(j['added']),utxoRemoved=[0,11,230][i],utxoAdded=[0,230,11][i],acceptedRemoved=[0,0,147][i],acceptedAdded=[0,147,0][i])
  raw=manifest(r);assert len(raw)==620;r['virtualGeneration']=sha(raw);prior=r['virtualGeneration'];reports.append(r)
  joint_names.update(j['stateObjects']);joint_names.add('manifest-'+j['stateGeneration']);joint_names.add('joint-manifest-'+j['jointGeneration']);joint_names.update('chain-page-'+x['digest']for x in j['mapPages'])
  files={**{'joint-'+k:JO[k]for k in joint_names},**{'block-catalog-lab-index/catalog-'+k:v for k,v in MT[i].items()},**{'body-index-lab-index/body-'+k:v for k,v in BT[i].items()},**{'accepted-index-lab-index/accepted-'+k:v for k,v in AT[i].items()}}
  objects['joint-virtual-manifest-'+prior]=raw;files.update(objects);files['joint-active.manifest']=raw;trees.append(files)
 assert [len(t)for t in trees]==[83,152,204]
 assert reports[0]['root']==reports[2]['root']and reports[0]['sequence']==reports[2]['sequence']and reports[0]['pathPin']==reports[2]['pathPin']and reports[0]['selectedObject']==reports[2]['selectedObject']and reports[0]['bodyRefObject']==reports[2]['bodyRefObject']
 result=dict(scope='Original scope6 joint state + selected path + exact meta/body/accepted immutable objects, one virtual pointer, no current',reports=reports,file_counts=[len(x)for x in trees],final_file_hashes={k:sha(v)for k,v in sorted(trees[-1].items())},first_shards=['joint-'+j['stateObjects'][0]for j in J['generations']],actual_original_joint_oracle_sha256=sha((P/'archive-dynamic-joint-replay/oracle.json').read_bytes()),body_oracle_sha256=sha((P/'archive-dynamic-body-index/oracle.json').read_bytes()),accepted_oracle_sha256=sha((P/'archive-dynamic-accepted-index/oracle.json').read_bytes()),currentAdmission=False,currentStateWrite=False)
 return result,trees
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();d,_=build();p=H/'oracle.json';z=json.dumps(d,indent=2,sort_keys=True)+'\n'
 if o.check:assert p.read_text()==z
 else:p.write_text(z)
 print('Independent unified archival native generation bytes',[(x['row'],x['virtualGeneration'])for x in d['reports']],d['file_counts'],flush=True)
