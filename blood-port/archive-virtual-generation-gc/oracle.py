#!/usr/bin/env python3
"""Independent exact original combined archive per-generation reachability.
Source-only ledger of paths, lengths, SHA256 and reference masks; no raw
capture, immutable object bytes or arbitrary deletion targets persisted."""
from pathlib import Path
import hashlib,json,runpy,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
h=lambda b:hashlib.sha256(b).digest();sha=lambda b:h(b).hex();hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little')
DIRS=['','block-catalog-lab-index','body-index-lab-index','accepted-index-lab-index']
AUTH='VC-GC-LAB-AUTHORIZATION';ZERO='00'*32
def rel(r):
 return (DIRS[r['dir']]+'/'if r['dir']else '')+r['name']
def spec_bytes(r):return bytes([r['dir'],r['kind'],r['mask']])+le(len(r['name']),2)+r['name'].encode()+le(r['length'],4)+hx(r['digest'])
def marker(proof,candidate,active,stage,ledger):
 a=b'KBDVGCP1'+b''.join(map(hx,(proof,candidate,active,stage,ledger)));pin=sha(a)
 b=b'KBDVGC01'+b''.join(map(hx,(proof,candidate,active,stage,ledger,pin)))
 return b+h(b),pin
def build():
 vm=runpy.run_path(str(P/'archive-virtual-atomic-commit/oracle.py'),run_name='prior_combined_oracle');V,T=vm['build']();assert V==json.loads((P/'archive-virtual-atomic-commit/oracle.json').read_text())
 J=json.loads((P/'archive-dynamic-joint-replay/oracle.json').read_text())['generations'];M=json.loads((P/'archive-dynamic-block-catalog/oracle.json').read_text())['reports'];B=json.loads((P/'archive-dynamic-body-index/oracle.json').read_text())['reports'];A=json.loads((P/'archive-dynamic-accepted-index/oracle.json').read_text())['reports'];R=V['reports'];mask={}
 for i,(j,m,b,a,r)in enumerate(zip(J,M,B,A,R)):
  paths={'joint-'+k for k in j['stateObjects']}
  paths.update(['joint-manifest-'+j['stateGeneration'],'joint-joint-manifest-'+j['jointGeneration'],'joint-virtual-manifest-'+r['virtualGeneration']])
  paths.update('joint-chain-page-'+z['digest']for z in j['mapPages'])
  paths.update('block-catalog-lab-index/catalog-metadata-page-'+e['digest']for e in m['pages']);paths.add('block-catalog-lab-index/catalog-metadata-manifest-'+r['jointGeneration'])
  paths.update(['body-index-lab-index/body-ref-object-'+b['refObject'],'body-index-lab-index/body-manifest-'+r['jointGeneration']])
  paths.update(['accepted-index-lab-index/accepted-group-object-'+a['groupObject'],'accepted-index-lab-index/accepted-selected-object-'+a['selectedObject'],'accepted-index-lab-index/accepted-manifest-'+r['jointGeneration']])
  for path in paths:mask[path]=mask.get(path,0)|(1<<i)
  assert set(mask)==set(T[i])-{'joint-active.manifest'}
 specs=[]
 for k,m in mask.items():
  p=Path(k);role=DIRS.index(''if str(p.parent)=='.'else str(p.parent));kind=0 if p.name.startswith('joint-virtual-manifest-')else 1 if 'manifest-'in p.name else 2
  raw=T[-1][k];digest=sha(raw);assert p.name.endswith(digest) or (role>0 and kind==1 and any(p.name.endswith(z["jointGeneration"])for z in R))
  # Catalog/body/accepted manifests are named by exact joint generation,
  # not own digest. Allow this only for their three fixed role prefixes.
  specs.append(dict(dir=role,kind=kind,mask=m,name=p.name,length=len(raw),digest=digest))
 specs.sort(key=lambda x:(x['kind'],x['dir'],x['name']))
 assert len(specs)==203 and len({rel(x)for x in specs})==203
 ledger=sha(b'KBDVGL01'+le(len(specs),2)+b''.join(map(spec_bytes,specs)));plans=[];proof=R[0]['proofReceipt'];candidate=R[0]['candidateGeneration']
 for rev,r in enumerate(R):
  active=ZERO if rev==0 else R[rev-1]['virtualGeneration'];stage=r['virtualGeneration'];cm=(1<<rev)-1;bit=1<<rev
  protected=[x for x in specs if x['mask']&cm];shared=[x for x in specs if (x['mask']&cm)and(x['mask']&bit)];eligible=[x for x in specs if not(x['mask']&cm)and(x['mask']&bit)]
  auth,pin=marker(proof,candidate,active,stage,ledger);assert len(auth)==232
  assert {rel(x)for x in protected}==(set()if rev==0 else set(T[rev-1])-{'joint-active.manifest'})
  assert {rel(x)for x in eligible}==set(T[rev])-{'joint-active.manifest'}-{rel(x)for x in protected}
  plans.append(dict(stagedRevision=rev,active=active,staged=stage,proof=proof,candidate=candidate,ledgerPin=ledger,planPin=pin,authorizationSha256=sha(auth),protectedFiles=len(protected),sharedWithStaged=len(shared),eligibleFiles=len(eligible),eligibleManifestFiles=sum(x['kind']!=2 for x in eligible),eligiblePayloadFiles=sum(x['kind']==2 for x in eligible),eligibleBytes=sum(x['length']for x in eligible),eligibleNames=[rel(x)for x in eligible]))
 out=dict(scope='Exact bounded original combined virtual-state archive reachability ledger, committed lineage and only adjacent stage candidates',ledgerPin=ledger,immutableFiles=len(specs),specs=specs,plans=plans,prior_virtual_oracle_sha256=sha((P/'archive-virtual-atomic-commit/oracle.json').read_bytes()),currentAdmission=False,currentStateWrite=False)
 return out,V,T
def render(d):
 z=['// Generated reference mask ledger for exact independently verified original archive.', 'namespace kaspa.dynamic_store','priv fn vgc_expected_ledger()->Vec<u8>{dyn_hex(b"'+d['ledgerPin']+'")}', 'priv fn vgc_specs()->Vec<GcSpec>{',' let a:Vec<GcSpec>=[]']
 for r in d['specs']:
  z.append(' a.push(GcSpec{dir:%d,kind:%d,mask:%d,name:"%s",length:%d,digest:dyn_hex(b"%s")})'%(r['dir'],r['kind'],r['mask'],r['name'],r['length'],r['digest']))
 z+=[' move a','}'];return '\n'.join(z)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();d,*_=build()
 for f,text in [('oracle.json',json.dumps(d,indent=2,sort_keys=True)+'\n'),('retention_ledger.blood',render(d))]:
  p=H/f
  if o.check:assert p.read_text()==text
  else:p.write_text(text)
 print('Independent exact combined reachability',d['ledgerPin'],[(p['stagedRevision'],p['protectedFiles'],p['sharedWithStaged'],p['eligibleFiles'],p['eligibleManifestFiles'])for p in d['plans']],flush=True)
