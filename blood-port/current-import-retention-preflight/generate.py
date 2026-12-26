#!/usr/bin/env python3
"""Pure source-receipt oracle. No prior raw capture/physical store is read."""
from pathlib import Path
import hashlib,json,argparse
H=Path(__file__).resolve().parent; P=H.parent
h=lambda b:hashlib.sha256(b).digest(); sha=lambda b:h(b).hex(); hx=bytes.fromhex; le=lambda n,w=8:int(n).to_bytes(w,'little')
PINNED={
 'archive-virtual-atomic-commit/oracle.json':'c5c70d1a6d07425de4b1fe96a086165d42e7ef7e31cceaae7e878722a8bc3cc3',
 'archive-virtual-atomic-commit/VERIFICATION.json':'ff4936a956e61c913b9ccd7e95dd673b3aa9cbefc372781b77b600e211340389',
 'archive-virtual-generation-gc/oracle.json':'01b87b7611c5ac08ef3fc02ebc99f970ce95a265090f6b1f060a5a669120ed30',
 'archive-virtual-generation-gc/VERIFICATION.json':'335072abae50d652677ad35aad66db6caa643fcb3a6b8d1f97ef845875deae2f',
}
KEYS=('previous','id','jointGeneration','stateGeneration','checkpointPin','pathPin','root','sequence','catalogPin','bodyIndexPin','bodyRefObject','acceptedIndexPin','acceptanceTablePin','groupObject','selectedObject','proofReceipt','candidateGeneration')
NUMS=('utxoCount','selectedRows','acceptedOccurrences','ordinary','chainRemoved','chainAdded','utxoRemoved','utxoAdded','acceptedRemoved','acceptedAdded')
CAND_KEYS=('source','generation','catalogue','checkpoint','target','pruning','root','sequence','review','receipt','cover')
def manifest(r):
 b=b'KBDVCOM1'+le(r['revision'])+le(r['row'])+b''.join(hx(r[k])for k in KEYS)+b''.join(le(r[k],2)for k in NUMS)
 return b+h(b)
def entry(x,mask=False):
 name=x['name'].encode();return bytes([x['dir']]+([x['kind'],x['mask']] if mask else []))+le(len(name),2)+name+le(x['length'],4)+hx(x['digest'])
def candidate(r):
 return b'KBIRCN01'+bytes([r['kind']])+le(r['profile'],2)+le(r['visible'],2)+le(r['evidence'],2)+le(r['refs'],2)+b''.join(hx(r[k])for k in CAND_KEYS)
def build():
 pins=dict(PINNED)
 # Other captures source-only hash receipts are pinned in the generated source ledger after recording.
 for n in ('tn10-current-checkpoint-import-gate/oracle.json','tn10-compacted-evidence-store/oracle.json','tn10-compacted-evidence-store/VERIFICATION.json','trusted-pruning-window-cover-compact-join/VERIFICATION.json'):
  pins[n]=sha((P/n).read_bytes())
 for n,p in pins.items():assert sha((P/n).read_bytes())==p,n
 vr=json.loads((P/'archive-virtual-atomic-commit/oracle.json').read_text());v=json.loads((P/'archive-virtual-atomic-commit/VERIFICATION.json').read_text())
 g=json.loads((P/'archive-virtual-generation-gc/oracle.json').read_text());gv=json.loads((P/'archive-virtual-generation-gc/VERIFICATION.json').read_text())
 specs=g['specs'];assert len(specs)==203 and len({(x['dir'],x['name'])for x in specs})==203
 assert v['sole_existing_joint_active_path'] and v['original_exact_inverse'] and gv['all_shared_rollback_objects_preserved'] and gv['committed_history_protected']
 assert not v['currentAdmission'] and not v['currentStateWrite'] and not gv['currentAdmission'] and not gv['currentStateWrite']
 ledger=sha(b'KBDVGL01'+le(len(specs),2)+b''.join(entry(x,True)for x in specs));assert ledger==g['ledgerPin']==gv['ledger_pin']
 dirs=['','block-catalog-lab-index/','body-index-lab-index/','accepted-index-lab-index/']
 assert {dirs[x['dir']]+x['name']:x['digest']for x in specs}=={k:d for k,d in vr['final_file_hashes'].items()if k!='joint-active.manifest'}
 assert v['final_file_hashes']==vr['final_file_hashes']
 generations=[]
 for i,r in enumerate(vr['reports']):
  marker=manifest(r);assert len(marker)==620 and sha(marker)==r['virtualGeneration']
  assert r['revision']==i and r['previous']==(generations[-1]['active']if generations else '00'*32)
  cm=(1<<(i+1))-1
  retained=[x for x in specs if x['mask']&cm];staged=[x for x in specs if not x['mask']&cm and x['mask']&(1<<(i+1))]
  inv=sha(b'KBIRINV1'+le(len(retained),2)+b''.join(entry(x)for x in retained))
  generations.append(dict(revision=i,row=r['row'],active=r['virtualGeneration'],previous=r['previous'],proof=r['proofReceipt'],archive_candidate=r['candidateGeneration'],root=r['root'],sequence=r['sequence'],protected=len(retained),protected_bytes=sum(x['length']for x in retained),adjacent_unpublished=len(staged),inventory_pin=inv,marker_fields={k:r[k]for k in (*KEYS,*NUMS)}))
 assert [x['protected']for x in generations]==[82,151,203]
 c=json.loads((P/'tn10-current-checkpoint-import-gate/oracle.json').read_text())
 co=json.loads((P/'tn10-compacted-evidence-store/oracle.json').read_text());cov=json.loads((P/'tn10-compacted-evidence-store/VERIFICATION.json').read_text())
 cover=json.loads((P/'trusted-pruning-window-cover-compact-join/VERIFICATION.json').read_text())
 assert not cover['ordinary_current_import_allowed']
 cb=co['generations'][-1]
 assert (cb['generation'],cb['catalogue'],cb['source'],cb['compact_digest'])==(cover['original_generation'],cover['catalogue'],cover['source'],cover['compact_digest'])
 assert (cb['evidence'],cb['visible'],cb['uncaptured'])==(78,32,5)
 candidates=[]
 for a in c['current']:
  z=dict(kind=0,profile=a['profile'],visible=a['visible_count'],evidence=a['evidence_count'],refs=a['input_refs'],source=a['source_pin'],generation=a['generation'],catalogue=a['catalogue'],checkpoint=a['checkpoint_pin'],target=a['target'],pruning=a['declared_pruning'],root=a['declared_accepted_past_root'],sequence=a['declared_sequence'],review=a['review_pin'],receipt=pins['tn10-current-checkpoint-import-gate/oracle.json'],cover='00'*32)
  assert not a['pruning_header_in_source'];candidates.append(z)
 old=candidates[-1]
 # Same target/source/checkpoint but distinct candidate generation and receipt.
 assert (cb['target'],cb['source'],cb['checkpoint'])==(old['target'],old['source'],old['checkpoint'])
 candidates.append(dict(old,kind=1,profile=78,visible=cb['visible'],evidence=cb['evidence'],refs=cb['input_refs'],generation=cb['generation'],catalogue=cb['catalogue'],review=cb['compact_digest'],receipt=pins['tn10-compacted-evidence-store/VERIFICATION.json'],cover=pins['trusted-pruning-window-cover-compact-join/VERIFICATION.json']))
 for x in candidates:x['pin']=sha(candidate(x))
 # Bind old marker, candidate evidence, exact closure and present inventory.
 preflights=[]
 for a in generations:
  for c in candidates:
   material=b'KBIRREV1'+b''.join(hx(x)for x in [a['active'],a['proof'],a['archive_candidate'],ledger,c['pin'],a['inventory_pin']])+le(a['revision'])+le(a['protected'],2)+le(a['protected_bytes'])+le(0,2)+bytes([0,0,0])
   preflights.append(dict(revision=a['revision'],profile=c['profile'],pin=sha(material)))
 return dict(scope='Source-receipt-only archive rollback retention vs separately observed TN10 candidate; no physical/current authority',pins=pins,ledger=ledger,generations=generations,candidates=candidates,preflights=preflights),specs
def source(d,s):
 lines=['// Generated ONLY from exact prior source/hash receipts; no captured bodies or state bytes.','namespace kaspa.import_retention','priv fn specs()->Vec<Spec>{',' let out:Vec<Spec>=[]']
 for x in s:lines.append(' out.push(Spec{dir:%d,kind:%d,mask:%d,name:"%s",length:%d,digest:hex(b"%s")})'%(x['dir'],x['kind'],x['mask'],x['name'],x['length'],x['digest']))
 lines+=[' move out','}',f'priv fn ledger_expected()->Vec<u8>{{hex(b"{d["ledger"]}")}}','priv fn generations()->Vec<Generation>{',' let out:Vec<Generation>=[]']
 for a in d['generations']:lines.append(' out.push(Generation{revision:%d,row:%d,active:hex(b"%s"),previous:hex(b"%s"),proof:hex(b"%s"),archive_candidate:hex(b"%s"),root:hex(b"%s"),sequence:hex(b"%s")})'%(a['revision'],a['row'],a['active'],a['previous'],a['proof'],a['archive_candidate'],a['root'],a['sequence']))
 lines+=[' move out','}','priv fn candidates()->Vec<Candidate>{',' let out:Vec<Candidate>=[]']
 for a in d['candidates']:lines.append(' out.push(Candidate{kind:%d,profile:%d,visible:%d,evidence:%d,refs:%d,'%(a['kind'],a['profile'],a['visible'],a['evidence'],a['refs'])+','.join(f'{k}:hex(b"{a[k]}")'for k in CAND_KEYS)+ '})')
 lines+=[' move out','}']
 return '\n'.join(lines)+'\n'
def fixture(d):
 lines=['// Tiny metadata marker reconstruction from emitted report fields, not raw capture.','namespace kaspa.import_retention','priv fn marker_fixture(rev:u64)->Vec<u8>{',' match rev{']
 for a in d['generations']:
  lines.append(f' {a["revision"]}=>{{let b=cp(b"KBDVCOM1");le(mut b,{a["revision"]},8);le(mut b,{a["row"]},8)')
  for k in KEYS:lines.append(f' put(mut b,hex(b"{a["marker_fields"][k]}"))')
  for k in NUMS:lines.append(f' le(mut b,{a["marker_fields"][k]},2)')
  lines.append(' put(mut b,sha(b));move b},')
 lines+=[' _=>[]',' }','}','priv fn expected_review(rev:u64,profile:u64)->Vec<u8>{',' let k=rev*100+profile',' match k{']
 for x in d['preflights']:lines.append(f' {x["revision"]*100+x["profile"]}=>hex(b"{x["pin"]}"),')
 return '\n'.join(lines+[' _=>[]',' }','}'])+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();d,s=build()
 outputs={'oracle.json':json.dumps(d,sort_keys=True,indent=2)+'\n','receipt_ledger.blood':source(d,s),'fixtures.blood':fixture(d),'SOURCE-SHA256.txt':''.join(f'{v}  {k}\n'for k,v in sorted(d['pins'].items()))}
 for n,b in outputs.items():
  p=H/n
  if o.check:assert p.read_text()==b,n
  else:p.write_text(b)
 print('Exact receipt-only generations and candidates',len(d['generations']),len(d['candidates']),'nine preflight pins; protected', [x['protected']for x in d['generations']])
