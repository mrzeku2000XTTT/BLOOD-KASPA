#!/usr/bin/env python3
"""Derive fixed receipt projection only; no physical stores or raw captures."""
from pathlib import Path
import argparse,json,hashlib
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex;le=lambda n,w=8:int(n).to_bytes(w,'little')
SRC=('current-import-retention-preflight/PACKAGE-SHA256.txt','current-import-retention-preflight/oracle.json','current-import-retention-preflight/VERIFICATION.json','current-import-retention-preflight/STAGED-SHA256.txt','tn10-unified-compact-pruning-readiness/VERIFICATION.json','current-pruning-recovery-prerequisite/VERIFICATION.json','archive-virtual-generation-gc/oracle.json')
def build():
 pins={n:sha((P/n).read_bytes())for n in SRC}
 r=json.loads((P/SRC[1]).read_text());v=json.loads((P/SRC[2]).read_text());n=json.loads((P/SRC[4]).read_text());p=json.loads((P/SRC[5]).read_text());g=json.loads((P/SRC[6]).read_text())
 c=r['candidates'][-1];assert c['profile']==78 and c['evidence']==78
 a=next(i['result']for i in n['native_process_checks']if i['case']=='distinct-real-local-genesis' and i['rc']==0)
 repeat=next(i['result']for i in n['native_process_checks']if i['case']=='repeat-cold-local' and i['rc']==0);assert repeat==a
 for x,y in [('sourcePin','source'),('originalGeneration','generation'),('catalogue','catalogue'),('checkpoint','checkpoint'),('target','target'),('compactDigest','review'),('observedDeclaredPruning','pruning'),('visibleHeaders','visible'),('evidenceObjects','evidence'),('inputReferences','refs')]: assert a[x]==c[y],x
 for k in ('activeStateWriteAllowed','currentAdoptionAllowed','currentImportAllowed','currentPredecessorAuthenticated','networkStarted','observedBundleIsPruningProof','observedPointHeaderPresent','observedRelayStatusAuthenticated','synced'):assert not a[k]
 assert a['firstRefusal']=='MissingLocalProof' and a['fixedDeclaredTargetVerified'] and a['missingPointIds']==[c['pruning']] and len(a['missingDirectIds'])==5 and len(a['missingHigherIds'])==41
 lg=a['localGenesis'];assert lg['distinctNativeLocalGenesisVerified'] and lg['isolatedPreviousProofReauthenticated'] and lg['proofLevels']==251 and not lg['ordinaryPredecessorAvailable'] and not lg['currentAdoptionAllowed'] and lg['nativePersistenceRefusal']=='UnadoptedPruning' and lg['nativePruningHistoryRefusal']=='MissingPoint'
 for k in ('current_import_allowed','current_ordinary_predecessor_authenticated','current_pruning_metadata_authenticated','current_accepted_past_authenticated','current_writes_allowed','physical_discard_allowed'):assert not p[k]
 assert p['current_actual_fixed_target_headers']==32 and p['current_required_roles']==11 and p['missing_points']==1
 assert v['native_passed']==5 and not v['currentImportAllowed'] and not v['currentWriteAllowed'] and not v['discardAllowed'] and not v['physicalBytesChecked']
 assert g['ledgerPin']==r['ledger']
 native=pins[SRC[4]];prereq=pins[SRC[5]]
 results=[]
 for x in r['preflights']:
  if x['profile']!=78:continue
  gen=r['generations'][x['revision']]
  b=b'KBJCWAIT'+b''.join(hx(i)for i in [x['pin'],gen['active'],c['pin'],c['source'],c['generation'],c['catalogue'],c['checkpoint'],c['target'],c['pruning'],c['root'],c['sequence'],native,prereq,lg['point'],lg['proofDigest']])+le(gen['protected'],2)+bytes([5,41,1,0,0,0])
  results.append(dict(revision=x['revision'],pin=sha(b),archive_generation=gen['active'],protected=gen['protected'],retention_review=x['pin']))
 return dict(scope='Requirement-only current joint commit handoff; source receipt identity no new physical/current authority',prior_pins=pins,current_profile=c,native_receipt=native,prerequisite_receipt=prereq,local_genesis=lg['point'],local_genesis_proof=lg['proofDigest'],direct_missing=a['missingDirectIds'],higher_missing=a['missingHigherIds'],point_missing=a['missingPointIds'],results=results),r,g
def source(d):
 c=d['current_profile']; fields=['pin','source','generation','catalogue','checkpoint','target','pruning','root','sequence']
 lines=['// Generated frozen actual native refusal receipt projection; not a proof.','namespace kaspa.current_joint_requirement']
 for key,val in [('native_receipt',d['native_receipt']),('prerequisite_receipt',d['prerequisite_receipt']),('local_genesis',d['local_genesis']),('local_genesis_proof',d['local_genesis_proof'])]+[(f'candidate_{k}',c[k])for k in fields]:
  lines.append(f'priv fn {key}()->Vec<u8>{{hex(b"{val}")}}')
 lines.append('priv fn archive_generations()->Vec<Vec<u8>>{['+','.join(f'hex(b"{x["archive_generation"]}")'for x in d['results'])+']}')
 return '\n'.join(lines)+'\n'
def fixtures(d,r,g):
 # Test-only source recipe from previously emitted fields. No internal
 # issuer/helper of the prior package is exported to this consumer.
 c=r['candidates'];keys=('previous','id','jointGeneration','stateGeneration','checkpointPin','pathPin','root','sequence','catalogPin','bodyIndexPin','bodyRefObject','acceptedIndexPin','acceptanceTablePin','groupObject','selectedObject','proofReceipt','candidateGeneration')
 nums=('utxoCount','selectedRows','acceptedOccurrences','ordinary','chainRemoved','chainAdded','utxoRemoved','utxoAdded','acceptedRemoved','acceptedAdded')
 lines=['// Public-API-only tests: exact prior archive receipt metadata and inventory claims.','namespace kaspa.current_joint_requirement','priv fn candidate_fixture(i:u64)->kaspa.import_retention.Candidate{',' match i{']
 for i,a in enumerate(c):
  lines.append(' %d=>kaspa.import_retention.Candidate{kind:%d,profile:%d,visible:%d,evidence:%d,refs:%d,'%(i,a['kind'],a['profile'],a['visible'],a['evidence'],a['refs'])+','.join(f'{k}:hex(b"{a[k]}")'for k in ('source','generation','catalogue','checkpoint','target','pruning','root','sequence','review','receipt','cover'))+'},')
 lines+=[' _=>candidate_fixture(2)',' }','}','priv fn marker_fixture(rev:u64)->Vec<u8>{',' match rev{']
 for a in r['generations']:
  lines.append(f' {a["revision"]}=>{{let b=cp(b"KBDVCOM1");le(mut b,{a["revision"]},8);le(mut b,{a["row"]},8)')
  for k in keys:lines.append(f' put(mut b,hex(b"{a["marker_fields"][k]}"))')
  for k in nums:lines.append(f' le(mut b,{a["marker_fields"][k]},2)')
  lines.append(' put(mut b,sha(b));move b},')
 lines+=[' _=>[]',' }','}','priv fn inventory_fixture(rev:u64)->Vec<kaspa.import_retention.Artifact>{',' let out:Vec<kaspa.import_retention.Artifact>=[]',' let m=(1u64<<(rev+1))-1']
 for x in g['specs']:
  lines.append(' if (m&%d)!=0{out.push(kaspa.import_retention.Artifact{dir:%d,name:"%s",length:%d,digest:hex(b"%s")})}'%(x['mask'],x['dir'],x['name'],x['length'],x['digest']))
 lines+=[' move out','}','priv fn expected(rev:u64)->Vec<u8>{',' match rev{']+[f' {a["revision"]}=>hex(b"{a["pin"]}"),'for a in d['results']]+[' _=>[]',' }','}']
 return '\n'.join(lines)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();d,r,g=build()
 # All prior frozen package files verify independently, not just receipt SHA.
 for l in (P/SRC[0]).read_text().splitlines():
  z,name=l.split('  ');assert sha((P/'current-import-retention-preflight'/name).read_bytes())==z,name
 out={'oracle.json':json.dumps(d,sort_keys=True,indent=2)+'\n','pins.blood':source(d),'fixtures.blood':fixtures(d,r,g),'SOURCE-SHA256.txt':''.join(f'{v}  {k}\n'for k,v in sorted(d['prior_pins'].items()))}
 for n,b in out.items():
  p=H/n
  if o.check:assert p.read_text()==b,n
  else:p.write_text(b)
 print('Three exact final78 current-joint requirement pins; no authority')
