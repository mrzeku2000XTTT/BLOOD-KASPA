#!/usr/bin/env python3
"""Source-only expected exact row and join pins from prior independently checked receipts.
Does not execute original generator or native runtime; reads only retained source records.
"""
import gzip,json,hashlib,runpy,argparse
from pathlib import Path
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
le=lambda x:int(x).to_bytes(8,'little')
nums=lambda xs:le(len(xs))+b''.join(le(x)for x in xs)
bx=bytes.fromhex
def expected(port):
 old=port/'archive-retained-ghostdag-context/source-receipt.json';live=port/'archive-live-contextual-depth/VERIFICATION.json';d=H/'depth/EXPECTED-DEPTH-ROW.json'
 assert sha(old.read_bytes())=='23127fcdbdd3f764592d3ae72e4386e831045181131630cc649e897da736f4d2'
 assert sha(live.read_bytes())=='19d49495fbd69e54468f2756a299f04b690d7cf1e086dd7b8a42ba4a51e354eb'
 assert sha(d.read_bytes())=='e72948f9f6637ad9ae44a6825b2b39f85e1c76c84f6df5318901922840c1ecbe'
 old=json.loads(old.read_text());live=json.loads(live.read_text())['archival_state'];depth=json.loads(d.read_text());f=port.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 assert sha(f.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(f,'rt')as g:
  assert json.loads(next(g))['skip_proof_of_work'];h=[json.loads(next(g))['header']for _ in range(321)]
 hb=runpy.run_path(str(port/'historical-transaction-replay-later/generate_vectors.py'),run_name='header_preimage')['hb'];ids=[x['hash']for x in h];idx={x:i for i,x in enumerate(ids)}
 pre=hb(h[211]);assert hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).hexdigest()==ids[211]
 b=next(x for x in old['baseline']['results']if x['row']==211);q=next(x for x in old['supplement']['results']if x['row']==211)
 assert b['derived_pmt'] is None and not b['pexact'] and len(b['pmt'])==7 and q['pexact']and q['dexact']and q['higher']and q['matched']
 assert q['sp']==206 and q['blue']==[206,204,205]and q['red']==[] and q['sizes']=={'203':5,'204':3,'205':2,'206':2}
 direct=[idx[x]for x in h[211]['parentsByLevel'][0]];expanded=[[idx[x]for x in a]for a in h[211]['parentsByLevel']];assert direct==[206,205,204]and all(set(a)==set(b)for a,b in zip(expanded,q['parents']))
 assert q['derived_daa']==h[211]['daaScore']==206 and q['derived_bits']==h[211]['bits']==0x1e1b132f and q['derived_pmt']==1231006606918<h[211]['timestamp']
 non=[i for i in q['blue']+q['red']if i==0 or h[i]['blueScore']<max(0,q['score']-64)];assert not non
 r=dict(source=old['source'],trusted_capture=live['trustedCapture'],ibd_headers=live['gdHeaderPin'],retained=live['retainedReceipt'],descriptor=live['descriptor'],supplemented_seed=old['supplement']['initial_digest'],supplemented_digest=old['supplement']['result_digest'])
 assert r['source']==depth['source']and r['trusted_capture']==depth['trusted_pin']and r['ibd_headers']==depth['header_pin']and r['supplemented_digest']==live['gdSupplementedDigest']
 gd=le(q['sp'])+nums(q['blue'])+nums(q['red']);sizes=sorted((int(i),n)for i,n in q['sizes'].items());gd+=le(len(sizes))+b''.join(le(i)+le(n)for i,n in sizes)+le(q['score'])+q['work'].to_bytes(24,'big')
 levels=le(len(q['parents']))+b''.join(nums(a)for a in q['parents']);cache=lambda k,stop,steps:bytes([q[stop]])+le(q[steps])+nums(q[k])
 wire=b'KBRG2111'+b''.join(bx(r[k])for k in ['source','trusted_capture','ibd_headers','retained','descriptor','supplemented_seed','supplemented_digest'])+le(211)+bx(ids[211])+hashlib.sha256(pre).digest()+bx(ids[206])+bx(ids[320])+bx(h[211]['pruningPoint'])+gd+nums(direct)+levels+le(q['derived_daa'])+le(q['derived_bits'])+le(q['derived_pmt'])+nums(non)+cache('daa','dstop','dsteps')+cache('pmt','pstop','psteps')
 convert=lambda a:[ids[i]for i in a]
 r.update(scope='source-only expected diagnostic, not native test or physical records',row_pin=sha(wire),row=211,point=206,high=320,id=ids[211],point_id=ids[206],high_id=ids[320],declared_pruning=h[211]['pruningPoint'],preimage_digest=sha(pre),preimage_bytes=len(pre),selected=ids[206],direct_parents=convert(direct),blues=convert(q['blue']),reds=convert(q['red']),non_daa=convert(non),difficulty_samples=convert(q['daa']),pmt_samples=convert(q['pmt']),expanded_parents=[convert(x)for x in expanded],derived_parent_levels=[convert(x)for x in q['parents']],sparse=[dict(id=ids[i],size=n)for i,n in sizes],score=q['score'],work_be=q['work'].to_bytes(24,'big').hex(),daa=q['derived_daa'],bits=q['derived_bits'],pmt=q['derived_pmt'],complete_numeric=True,historical_archive_only=True,consensus_status_issued=False,current_import_allowed=False,expected_baseline_row_available=False,prior_baseline_pmt_samples=7)
 assert r['id']==depth['id']and r['selected']==depth['selected']and r['direct_parents']==depth['direct_parents']and r['declared_pruning']==depth['declared_point']
 transcript='1b36b3e3dcb772ef16afc367994d90261180fdcdd17041b73b3102a8d72c8249'
 joined=dict(scope=r['scope'],join_pin=sha(b'KBH211J1'+bx(live['identity'])+bx(live['wholePin'])+bx(transcript)+bx(r['row_pin'])+bx(depth['row_pin'])),gd_row_pin=r['row_pin'],depth_row_pin=depth['row_pin'],complete_identity=live['identity'],whole_pin=live['wholePin'],transcript_pin=transcript,archive_only=True,physical_commit_available=False,actual_status=False,actual_write=False,current_admission=False,missing=['AuthenticatedPredecessorStatus','PhysicalFullHeader','PhysicalFullGhostdag','PhysicalNonDaa','PhysicalDepth','PhysicalGlobalReachability','PhysicalHeadersSelectedTip','GenerationBoundCompactAndRelations','CompleteStagingHistory','AtomicHeaderOwner'])
 return r,joined
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('blood_port',type=Path);p.add_argument('--record',action='store_true');a=p.parse_args();g,j=expected(a.blood_port)
 if a.record:
  (H/'EXPECTED-GD-ROW.json').write_text(json.dumps(g,sort_keys=True,indent=2)+'\n');(H/'EXPECTED-JOIN.json').write_text(json.dumps(j,sort_keys=True,indent=2)+'\n')
 print('Source-only expected GD and join pins',g['row_pin'],j['join_pin'])
