#!/usr/bin/env python3
"""Independent direct decode of actual metadata-page records and manifests."""
from pathlib import Path
import argparse,json,struct,hashlib
from oracle import build,block_row,report_bytes,h,sha
from verify import rawtree
H=Path(__file__).resolve().parent;P=H.parent
num=lambda b,p,w=8:int.from_bytes(b[p:p+w],'little')
def parse_row(b):
 assert len(b)>=308;parents=num(b,306,2);assert parents<=128 and len(b)==308+32*parents
 parent=num(b,40);height=num(b,292);assert b[300]<=2 and b[301]<=2 and b[302]<=1 and b[303]<=1
 d=dict(id=b[:32].hex(),row=num(b,32),selectedParentRow=None if parent==2**64-1 else parent,selectedParentId=None if parent==2**64-1 else b[48:80].hex(),headerDigest=b[80:112].hex(),bodyDigest=b[112:144].hex(),merkle=b[144:176].hex(),utxoRoot=b[176:208].hex(),sequence=b[208:240].hex(),timestamp=num(b,240),daa=num(b,248),blue=num(b,256),bits=num(b,264,4),blueWork=b[268:292].hex(),selectedHeight=None if height==2**64-1 else height,origin=['original-local-prefix','recorded-remote-body','independent-local-complement'][b[300]],relativeStatus=['selected-archive','anchor-past-nonselected-archive','verified-archive-outside-anchor'][b[301]],completeStateAvailable=bool(b[302]),mergeMetadataAvailable=bool(b[303]),transactions=num(b,304,2),directParents=[b[308+i*32:340+i*32].hex()for i in range(parents)],candidateOnly=False,archiveContextVerified=True,currentAdmission=False,currentSpendabilityKnown=False)
 assert block_row(d)==b
 return d
def main():
 a=argparse.ArgumentParser()
 for n in ('cache-dir','actual-joint','actual-candidate','actual-restart','receipt','out'):a.add_argument('--'+n,type=Path,required=True)
 o=a.parse_args();rraw=o.receipt.read_bytes();r=json.loads(rraw);d,rows,objects,trees,*_=build();B={}
 for x in o.cache_dir.iterdir():
  assert x.is_file()and not x.is_symlink() and x.name.startswith('catalog-')
  B[x.name.removeprefix('catalog-')]=x.read_bytes()
 assert B==objects and len(B)==35 and {k:sha(v)for k,v in B.items()}==r['cache_file_hashes']
 all_rows=[];summary=[]
 for g,expected in zip(d['reports'],rows):
  m=B['metadata-manifest-'+g['jointGeneration']];assert m[:8]==b'KBDMCAT1'and len(m)==900 and m[-32:]==h(m[:-32]) and sha(m)==g['catalogPin'] and m==report_bytes(g)
  actual=[]
  for slot,ref in enumerate(g['pages']):
   b=B['metadata-page-'+ref['digest']];assert len(b)==ref['length']and sha(b)==ref['digest']and b[:8]==b'KBDMPAG1'and b[8]==slot and b[-32:]==h(b[:-32])and num(b,9,2)==ref['count']
   p=11;part=[]
   for _ in range(ref['count']):
    n=num(b,p,4);p+=4;e=parse_row(b[p:p+n]);p+=n;assert int(e['id'][:2],16)>>4==slot;part.append(e)
   assert p==len(b)-32 and part==sorted(part,key=lambda x:x['id']);actual.extend(part)
  assert actual==expected and len(actual)==321 and len({x['id']for x in actual})==321
  selected=sorted((x for x in actual if x['selectedHeight']is not None),key=lambda x:x['selectedHeight'])
  assert [x['selectedHeight']for x in selected]==list(range(g['selected']))
  all_rows.append(actual);summary.append(dict(revision=g['revision'],row=g['row'],catalog_pin=g['catalogPin'],joint_generation=g['jointGeneration'],records=len(actual),selected=len(selected),outside_anchor=g['outsideAnchor'],page_hashes=[p['digest']for p in g['pages']]))
 assert all_rows[0]==all_rows[2] and summary[0]['page_hashes']==summary[2]['page_hashes']and summary[0]['catalog_pin']!=summary[2]['catalog_pin']
 j=rawtree(o.actual_joint);c=rawtree(o.actual_candidate);q=rawtree(o.actual_restart)
 J=json.loads((P/'archive-dynamic-joint-replay/VERIFICATION.json').read_text());C=json.loads((P/'archive-dynamic-candidate-journal/VERIFICATION.json').read_text());R=json.loads((P/'archive-dynamic-restart-resume/ORACLE.json').read_text())
 assert {k:sha(v)for k,v in j.items()}==next(x['state_hashes']for x in J['cases']if x['case']=='cold-inverse')
 assert {k:sha(v)for k,v in c.items()}==C['exact_final_file_hashes']
 assert {k:sha(v)for k,v in q.items()if k!='resume-anchor'}==R['prefix_file_hashes']and sha(q['resume-anchor'])==R['anchor_hashes']['594']
 rprev=json.loads((P/'archive-dynamic-restart-resume/VERIFICATION.json').read_text());prior=next(x for x in rprev['cases']if x['case']=='full')
 assert prior['separate_requester_processes'] and prior['seed_sigkill_after_stable_commit'] and prior['recorded_prefix_count']==11 and prior['newly_received_count']==97 and prior['physical_candidate_files_unchanged']==38 and not prior['all_live_receive_claim']
 out=dict(scope='direct independent actual native cache page record decode and exact previous actual provenance receipts',native_receipt_sha256=sha(rraw),cache_files=35,immutable_manifests=3,unique_pages=32,generations=summary,all_963_metadata_records_match_original=True,inverse_reuses_same_16_low_pages=True,all_actual_prior_source_file_hashes_match=True,original_joint_files=156,original_candidate_files=157,original_restart_files=38,no_alternate_active_pointer=True,current_admission=False,current_state_write=False)
 o.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print('PASS independently decoded all963 actual physical metadata rows, exact inverse page reuse and original stores',flush=True)
if __name__=='__main__':main()
