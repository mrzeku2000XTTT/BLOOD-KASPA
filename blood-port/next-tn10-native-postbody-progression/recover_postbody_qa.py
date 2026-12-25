from pathlib import Path
import sys,hashlib
root,out=map(Path,sys.argv[1:]);base=root/'blood-port/next-tn10-ibd-header-regression/verify_native.py'
assert hashlib.sha256(base.read_bytes()).hexdigest()=='9e087b63051e567d1a3a97542c81e469c334c9e7f95f80a2fe63b40e749f06a3'
s=base.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep('H=Path(__file__).resolve().parent;P=H.parent','H=Path(__file__).resolve().parent;P=Path(os.environ["BLOOD_QA_SOURCE"])/"blood-port"')
s=s.replace('hold exact observed Done43','hold exact observed final BlockBody57').replace("q.get('field')==43 for q in obs.records[start:]","q.get('field')==57 for q in obs.records[start:]")
s=s.replace('loopback-header-diagnostic','loopback-postbody-diagnostic').replace('native-localhost-genesis-header-diagnostic','native-localhost-genesis-postbody-diagnostic')
rep("oracle=json.loads((H/'fixture-receipt.json').read_text());assert oracle['vectors']['request_genesis0']['sha256']==sha(req45)", """oracle=json.loads((P/'next-tn10-ibd-header-regression/fixture-receipt.json').read_text());assert oracle['vectors']['request_genesis0']['sha256']==sha(req45)
 req26=enc('requestIBDBlocks { hashes { bytes:'+octets+' } } request_id:23')
 req58=enc('requestBlockBodies { hashes { bytes:'+octets+' } } request_id:24')
 capbody=(P/'peer-sync-checkpoint/fixtures/genesis-capture.json').read_bytes();assert sha(capbody)=='6f2b0efca7c190fec5860f9c0a1512918a657cef51961f0dfcc1d2082e596f70'
 caps={(q['field'],q['route']):bytes.fromhex(q['wire_hex'])for q in json.loads(capbody)['frames']}
 assert caps[54,0]==resp54 and caps[43,0]==done43
 resp13=caps[13,23];resp57=caps[57,24]
 old_body=(P/'next-tn10-ibd-body-regression/NATIVE-VERIFICATION.json').read_bytes();assert sha(old_body)=='bee0bf2cb64f4750cbf3dd5609effa1d0fb8f0b3800ee164a6b957978080a559'
 prior_body=json.loads(old_body);assert prior_body['exact_messages_hex']==[v.hex()for v in (req53,resp54,req45,done43,req26,resp13,req58,resp57)]
 def fields(raw):
  out=[];p=0
  while p<len(raw):
   tag,p=tap.varint(raw,p);w=tag&7
   if w==0:b,p=tap.varint(raw,p)
   elif w==2:
    n,p=tap.varint(raw,p);assert n<=len(raw)-p;b=raw[p:p+n];p+=n
   else:raise AssertionError('unexpected protobuf type')
   out.append((tag>>3,b))
  return out
 blk=fields(dict(fields(resp13))[13]);header=dict(blk)[1];txs=[b for k,b in blk if k==2];split=[b for k,b in fields(dict(fields(resp57))[57])if k==1]
 assert len(txs)==1 and txs==split
 tx=dict(fields(txs[0]));assert set(tx)<=set([1,4,5,6,8,9]) and all(tx.get(k,0)==0 for k in (1,4,6,9))
 subnet=dict(fields(tx[5]))[1];assert subnet==bytes([1])+bytes(19)
 canonical=bytes(2+8+8+8)+subnet+bytes(8)+len(tx[8]).to_bytes(8,'little')+tx[8]
 txfull=hashlib.blake2b(canonical,key=b'TransactionHash',digest_size=32).hexdigest();txid=hashlib.blake2b(canonical,key=b'TransactionID',digest_size=32).hexdigest();root=txfull
 assert dict(fields(dict(fields(header))[3]))[1].hex()==root and txfull==prior_body['genesis_full_transaction_hash'] and txid==prior_body['genesis_transaction_id']
 ar=(P/'next-tn10-authority-regression/VERIFICATION.json').read_bytes();assert sha(ar)=='f607b43ed7b0e75cc24761cb2cecbbd006ccd0c67e933fdae7e5a4e0dd495089'
 old_oracle=next(x['output']for x in json.loads(ar)['reports']if x['test']=='coherent-older-baseline');new_oracle=next(x['output']for x in json.loads(ar)['reports']if x['test']=='coherent-new-baseline')
 def guard(t,is_old=False):
  o=old_oracle if is_old else new_oracle;gen=manifest['generations'][1 if is_old else 7]
  for k in ('target','generation','sourcePin','candidateReviewPin','lifecycleDigest'):assert t[k]==o[k],(k,t)
  assert t['catalog']==gen['catalog'] and t['protocol']==11 and t['localGenesis']==g
  assert t['currentBlocker']=='NeedCompletePeerProof' and t['candidateIsolatedBodyPresent'] and t['candidateBodyDigest']=='50bf0940b4ef9a90b88e6465994400ed512682257140d11dc8ba4fba1dc79473'
  parent='8921b1441f78465bfb500c5a9c189835b2474005f1257e188ca0170950368479'
  assert t['directParents']==t['missingAuthenticatedOrphanParents']==[parent] and t['orphanParentPreflightBlocked']
  assert t['currentMissingBodyQueryRefused'] and t['currentMissingBodyCount'] is None and t['orphanRevalidationResults'] is None
  for k in ('currentMissingBodyIndexAuthenticated','orphanExecutorAvailable','orphanRevalidationAttempted','orphanQueueAuthority','currentCompleteAllowed','currentAdmissionAllowed','stateImportAllowed','stateWritten','publicNetworkStarted','synced'):assert t[k] is False,(k,t)
  assert t['postTransferAuthorityRechecked'] is True""")
rep("[q['raw']for q in out_app]==[req53,req45]","[q['raw']for q in out_app]==[req53,req45,req26,req58]")
rep("[q['raw']for q in inc]==[resp54,done43]","[q['raw']for q in inc]==[resp54,done43,resp13,resp57]")
rep('assert relay.events.index(out_app[0])<relay.events.index(inc[0])<relay.events.index(out_app[1])<relay.events.index(inc[1])','assert all(relay.events.index(out_app[i])<relay.events.index(inc[i]) and (i==3 or relay.events.index(inc[i])<relay.events.index(out_app[i+1]))for i in range(4))')
s=s.replace('Stale or changed authority after header diagnostic','Stale or changed authority after postbody diagnostic')
st=s.index("     assert t['target']==target and t['generation']==generation and t['protocol']==11")
en=s.index('     check_state(s,latest_tree)',st)
s=s[:st]+'''     guard(t)
     assert t['candidateRow']==23
     for k,v in [('locatorRequestSha256',req53),('locatorResponseSha256',resp54),('headerRequestSha256',req45),('doneHeadersSha256',done43),('fullRequestSha256',req26),('fullResponseSha256',resp13),('splitRequestSha256',req58),('splitResponseSha256',resp57)]:assert t[k]==sha(v),(k,t)
     assert t['transactionId']==txid and t['transactionFullHash']==txfull and t['bodyMerkleRoot']==root
     assert t['knownGenesisSinkMissingBodyQueryCount']==t['knownGenesisRelayMissingBodyQueryCount']==0 and t['missingBodyQueryTargets']==[g,g] and t['localMissingBodyQueryPasses']==2
     q=t['queryChronologyMs'];assert len(q)==4 and sorted(q)==q
     assert t['diagnosticSnapshotFlagsReportedOnly'] is True and t['currentSnapshotAuthenticated'] is False
     assert t['postbodyPhaseBeforeCompletion']=='NeedOrphans' and t['completionRefusal']=='Incomplete'
     assert t['ibdCompletionAllowed'] is False and t['newBodyRequestsIssuedAfterDiagnostic']==0
     assert t['generationBoundaryChecks']==4 and t['generationAuditCompleted'] is False and t['generationWritePlanIssued'] is False
'''+s[en:]
needle=" preflight('missing-diagnostic-flag'"
idx=s.index(needle)
s=s[:idx]+''' def offline(name,mutate=lambda c:None,swap=None,expected=False,old_scope=False):
  s,home=new_state(a.work/name)
  if swap:prior.replace(s,swap)
  pre=prior.tree(s);traffic=packets()
  cmd=[str(a.client),'--offline-acquire',str(s/'node'),str(roster),rp,'offline-postbody-current-review',look];mutate(cmd);r=invoke(cmd,s,home)
  assert traffic==packets()
  if expected:
   assert r['exit']==0,r
   j=[json.loads(l)for l in r['stdout'].splitlines()if l.startswith('{')];assert len(j)==1 and j[0]['event']=='offline-postbody-current-review';guard(j[0],old_scope)
  else:assert r['exit']==2 and not any(l.startswith('{')for l in r['stdout'].splitlines()) and r['stderr'],r
  check_state(s,pre)
  if swap:prior.replace(s,{k:(a.latest/k).read_bytes()for k in swap});check_state(s,latest_tree)
  cases.append({'case':name,'result':r,'packets_unchanged':True,'connections':0,'old_markers_restored':bool(swap),'coherent_historical_review_only':old_scope})
  print('PASS',name,'offline zero packets, no current readiness',flush=True)
 offline('offline-current-exact',expected=True)
 offline('offline-missing-lookahead',lambda c:c.pop())
 offline('offline-extra-argument',lambda c:c.append('unexpected'))
 offline('offline-invalid-lookahead',setarg(6,'not-hex'))
 offline('offline-wrong-lookahead',setarg(6,'00'*32))
 offline('offline-wrong-roster',setarg(4,'00'*32))
 for marker in prior.MARKERS:offline('offline-torn-'+marker,swap={marker:(a.old/marker).read_bytes()})
 offline('offline-coherent-older-markers',swap=prior.marker_snapshot(a.old),expected=True,old_scope=True)
 offline('offline-valid-old-lookahead',setarg(6,manifest['generations'][1]['source_pin']))
 dirty=bytearray((a.latest/'node-lifecycle').read_bytes());dirty[9]=0;dirty[356:]=bytes.fromhex(sha(dirty[:356]));offline('offline-validly-unclean-lifecycle',swap={'node-lifecycle':bytes(dirty)})
'''+s[idx:]
s=s.replace("actual('actual-reference-equal-genesis',False)","actual('actual-reference-genesis-postbody',False)").replace("actual('coherent-old-generation-during-reference-done',True)","actual('coherent-old-generation-during-reference-postbody',True)").replace('race_after_observed_done_before_forwarding','race_after_observed_body_before_forwarding').replace('same-stream locator+empty headers with no advancement','same-stream locator/empty headers/full+split body and blocked postbody completion').replace('actual fresh isolated reference-only known-genesis locator/empty-header diagnostic; no current ordinary sync, state or authority','actual fresh isolated reference-only postbody diagnostic, two local equal-genesis queries, four generation boundaries, no current ordinary sync, state or authority')
rep("(req53,resp54,req45,done43)],'original_older_files_unchanged'","(req53,resp54,req45,done43,req26,resp13,req58,resp57)],'genesis_transaction_id':txid,'genesis_full_transaction_hash':txfull,'genesis_body_merkle_root':root,'original_older_files_unchanged'")
out.write_text(s)
print('Recovered fresh QA harness, not original lost file hash', hashlib.sha256(out.read_bytes()).hexdigest())
