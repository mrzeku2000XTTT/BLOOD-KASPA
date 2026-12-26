#!/usr/bin/env python3
"""Actual native proof-backed archive IBD replay. Input raw byte transcript
must be the actual independently verified loopback transport receipt."""
from pathlib import Path
import hashlib,json,subprocess,sys,os
H=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
from pack_transcript import pack,sha,le
def main():
 assert len(sys.argv)==5
 exe,receipt,local,out=map(Path,sys.argv[1:]);out.mkdir(parents=True,exist_ok=True)
 m=json.loads((H/'fixture-manifest.json').read_text());l=local.read_bytes();assert sha(l)==m['local_file_sha256']
 transcript,events,p=pack(receipt);t=out/'actual-transcript.bin';t.write_bytes(transcript);tp=sha(transcript);assert tp==p['transcript_sha256']
 # Consumer executable must not contain any complete significant actual
 # received app body wire; local complement contains no received rows.
 binary=exe.read_bytes();body_wires=[raw for d,f,req,res,raw,payload in events if d=='recv' and f==57]
 assert len(body_wires)==115 and all(len(w)>64 for w in body_wires)
 assert not any(w in binary or w.hex().encode() in binary for w in body_wires)
 def command(loc=local,lp=m['local_file_sha256'],wire=t,wp=tp):
  return [str(exe),str(loc),lp,str(wire),wp,'--archive-skip-pow-only']
 def tree():return {str(k):sha(k.read_bytes())for k in (local,t,receipt) if k.is_file()}
 before=tree()
 z=subprocess.run(command(),capture_output=True,text=True,timeout=600)
 assert z.returncode==0 and not z.stderr,(z.returncode,z.stderr,z.stdout)
 r=json.loads(z.stdout)
 assert tree()==before
 for k,j in [('sourcePin','source_header_pin'),('lowId','low_id'),('highId','high_id'),('lowRoot','low_root'),('lowSequence','low_sequence'),('lowSnapshotPin','low_snapshot_pin'),('highRoot','high_root'),('highSequence','high_sequence')]:assert r[k]==m[j],(k,r[k],m[j])
 checkpoint_manifest=H.parent/'archive-history-bridge/fixture-manifest.json'
 tip=json.loads(checkpoint_manifest.read_text())['checkpoints']['320']
 assert r['highCheckpointPin']==tip['digest']=='eed89c96a34e04c0d862fbeb80b5484c0e07de16e8e2fa2fe816f4587a11507c' and r['highId']==tip['id'] and r['highRoot']==tip['root'] and r['highSequence']==tip['seq']
 assert r['lowCount']==198 and r['highCount']==422 and r['selectedSteps']==41 and r['receivedRows']==115 and r['localComplementRows']==205 and r['originalBodyRows']==320 and r['originalOrdinary']==109
 assert r['locatorResponses']==5 and r['headerChunks']==r['headerAcks']==5 and r['bodyBatches']==2 and r['bodyResponses']==115 and r['applicationEvents']==139
 assert r['localPin']==m['local_file_sha256'] and r['transcriptPin']==tp
 ordpin=sha(b''.join(le(q)for q in m['ordered_received_rows']));assert r['exactOrderPin']==ordpin
 pin=sha(b'KBAIBD01'+b''.join(bytes.fromhex(x)for x in [r['localPin'],r['transcriptPin'],r['sourcePin'],r['lowSnapshotPin'],r['highCheckpointPin'],ordpin]));assert r['receipt']==pin
 assert r['archivalReferenceEvidenceComplete'] and r['reconstructedFromReceivedBodies'] and r['skipPowArchive']
 assert not any(r[k]for k in ['actualCurrentHistoryAuthenticated','currentAdmissionAllowed','activeStateWriteAllowed'])
 print('PASS actual archived wire replay, 115 received +205 local complement, full320 state, point206 and high320 exact, 139 actual IBD phase events',flush=True)
 # Negative transcripts derived from actual incoming transport; no
 # simulated positive/current claims. Recomputed outer pin does not
 # authorize mismatched body or missing/wrong response route.
 def serialize(e):
  return b'KBATRN01'+le(11,2)+le(77,4)+le(len(e),4)+b''.join(bytes([0 if d=='send'else 1])+le(len(raw),4)+raw for d,f,req,res,raw,payload in e)
 body_indices=[i for i,(d,f,_,_,_,_) in enumerate(events)if d=='recv' and f==57]
 tests=[]
 def bad(label,args,allowed):
  q=subprocess.run(args,capture_output=True,text=True,timeout=240);assert q.returncode==2 and q.stderr.strip()in allowed and not q.stdout,(label,q.returncode,q.stderr,q.stdout)
  tests.append({'case':label,'refusal':q.stderr.strip(),'unchanged_primary_inputs':tree()==before});assert tree()==before
 bad('wrong independent local pin',command(lp='00'*32),{'LocalPin'})
 bad('wrong observed transcript pin',command(wp='00'*32),{'TranscriptPin'})
 a=events.copy();i,j=body_indices[0],body_indices[-1];assert a[i][4]!=a[j][4];a[i],a[j]=a[j],a[i]
 v=serialize(a);f=out/'swapped-observed-bodies.bin';f.write_bytes(v)
 bad('swapped actual first/last observed body with valid recomputed file pin',command(wire=f,wp=sha(v)),{'ReceivedBody','Malformed'})
 a=events.copy();i=body_indices[0];e=a[i];raw=e[4];assert raw.endswith(b'\xa8\x06\x4d') # field101 response route77
 a[i]=(*e[:4],raw[:-1]+bytes([78]),e[5]);v=serialize(a);f=out/'wrong-body-route.bin';f.write_bytes(v)
 bad('wrong actual body response route with valid recomputed file pin',command(wire=f,wp=sha(v)),{'Ordering','Malformed'})
 (out/'gate-receipt.json').write_text(json.dumps({'scope':'Actual received nonempty original archival IBD transcript, full native archive proof and original ordinary state gates; skip-PoW archival only, no current admission','binary_sha256':sha(binary),'actual_transport':p,'prior_independent_high_checkpoint_manifest_sha256':sha(checkpoint_manifest.read_bytes()),'compiled_consumer_contains_zero_complete_received_body_envelopes':True,'read_only_primary_inputs_unchanged':True,'report':r,'negative_tests':tests},indent=2)+'\n')
 print('PASS four actual-derived negative tests, no current authority or writes',flush=True)
if __name__=='__main__':main()
