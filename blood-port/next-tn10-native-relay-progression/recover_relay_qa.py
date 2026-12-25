from pathlib import Path
import sys,hashlib
base,out=map(Path,sys.argv[1:]);assert hashlib.sha256(base.read_bytes()).hexdigest()=='6ec67106b96051b81074f42757bbf19d9682a7453521ed47991ed2b4b89365fe'
s=base.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
s=s.replace('loopback-postbody-diagnostic','loopback-relay-diagnostic').replace('native-localhost-genesis-postbody-diagnostic','native-localhost-genesis-relay-diagnostic').replace('Stale or changed authority after postbody diagnostic','Stale or changed authority after relay diagnostic').replace('Stale or changed authority before postbody diagnostic receipt','Stale or changed authority before relay diagnostic receipt')
rep("q.get('field')==57 for q in obs.records[start:]","q.get('field')==2 for q in obs.records[start:]")
s=s.replace('hold exact observed final BlockBody57','hold exact observed final relay Block2')
rep("assert dict(fields(dict(fields(header))[3]))[1].hex()==root and txfull==prior_body['genesis_full_transaction_hash'] and txid==prior_body['genesis_transaction_id']", """assert dict(fields(dict(fields(header))[3]))[1].hex()==root and txfull==prior_body['genesis_full_transaction_hash'] and txid==prior_body['genesis_transaction_id']
 req10=enc('requestRelayBlocks { hashes { bytes:'+octets+' } } request_id:400')
 arly=(P/'node-relay-reference-intake/VERIFICATION.json').read_bytes();assert sha(arly)=='21c43697ac895f12ede8388229ff9810dca0a2082c3d673d47584a447654acf7'
 rows=next(x['actual_frames']for x in json.loads(arly)['cases']if x['protocol']==11)
 raw=next(x for x in rows if x['field']==2 and x['route']==400);resp2=bytes.fromhex(raw['wire_hex']);assert sha(resp2)==raw['sha256']=='0b960d05059353a3c92714ce4c41900fe6a3f13dd217796c3541b76bc1a996b0'
 assert sha(req10)=='6a0b535b69d78d8eb340f53b419f881034c0a94fa49fa28acce234d0f6fbbbef'
 relayblk=fields(dict(fields(resp2))[2]);assert dict(relayblk)[1]==header and [b for k,b in relayblk if k==2]==txs
""")
rep("[q['raw']for q in out_app]==[req53,req45,req26,req58]", "[q['raw']for q in out_app]==[req53,req45,req26,req58,req10]")
rep("[q['raw']for q in inc]==[resp54,done43,resp13,resp57]", "[q['raw']for q in inc]==[resp54,done43,resp13,resp57,resp2]")
rep('(i==3 or relay.events.index(inc[i])<relay.events.index(out_app[i+1]))for i in range(4)', '(i==4 or relay.events.index(inc[i])<relay.events.index(out_app[i+1]))for i in range(5)')
st=s.index("     assert t['knownGenesisSinkMissingBodyQueryCount']")
en=s.index('     check_state(s,latest_tree)',st)
s=s[:st]+'''     assert t['relayRequestField']==10 and t['relayResponseField']==2 and t['relayRoute']==400
     assert t['relayRequestSha256']==sha(req10) and t['relayResponseSha256']==sha(resp2)
     assert t['hypotheticalKnownGenesisInvWouldSkip'] is True and t['hypotheticalKnownGenesisLocatorLocallyRefused'] is True
     for k in ('actualUnsolicitedInvObserved','orphanLocatorIssued','currentRelayRequestAllowed','currentRelayBodyAccepted','independentMissingParentsAuthenticated','peerAncestryAuthenticated','orphanInsertAllowed','triggerIbdAllowed','ibdCompletionAllowed'):assert t[k] is False,(k,t)
'''+s[en:]
s=s.replace("actual('actual-reference-genesis-postbody',False)","actual('actual-reference-genesis-relay',False)").replace("actual('coherent-old-generation-during-reference-postbody',True)","actual('coherent-old-generation-during-reference-relay',True)").replace('race_after_observed_body_before_forwarding','race_after_observed_relay_before_forwarding').replace('same-stream locator/empty headers/full+split body and blocked postbody completion','same-stream locator/empty headers/full+split and explicit known-genesis relay read only').replace('actual fresh isolated reference-only postbody diagnostic, two local equal-genesis queries, four generation boundaries, no current ordinary sync, state or authority','actual fresh isolated reference-only known-genesis relay diagnostic and independently reconstructed archive relay review, no current authority')
rep("(req53,resp54,req45,done43,req26,resp13,req58,resp57)],'genesis_transaction_id'","(req53,resp54,req45,done43,req26,resp13,req58,resp57,req10,resp2)],'genesis_transaction_id'")
start=s.index(' def offline(name,mutate=')
end=s.index(" preflight('missing-diagnostic-flag'",start)
new_offline=r''' opath=Path(os.environ['BLOOD_RELAY_ORACLE']);assert sha(opath.read_bytes())=='79bbfee32c0a1f3eb5c58a87dc0b96bb734b5d513cb1359e6ca7254cbe43cc71'
 ospec=importlib.util.spec_from_file_location('private_independent_body',opath);bodygen=importlib.util.module_from_spec(ospec);ospec.loader.exec_module(bodygen)
 heads,bodies,meta=bodygen.sources();h=bodygen.h
 V={};ht={};bt={};info={};preimages={}
 for k,j in [('target',23),('other',36)]:
  row=heads[j];x=row['header'];body=bodies[j];canon=h.canonical(x)[0]
  assert row['id']==body['id'] and bodygen.b2(canon,b'BlockHash').hex()==row['id']
  pre=list(map(bytes.fromhex,body['preimages']));tx=[bodygen.parse_tx(q)for q in pre]
  full=[bodygen.b2(q,b'TransactionHash')for q in pre];ids=[bodygen.txid(q)for q in tx];mroot=bodygen.merkle(full)
  assert [z.hex()for z in full]==body['full_hashes'] and [z.hex()for z in ids]==body['transaction_ids'] and mroot.hex()==x['hashMerkleRoot']
  assert len(x['parents'][0]['parentHashes'])==1
  V[k]=bytes.fromhex(row['id']);V['parent_'+k]=bytes.fromhex(x['parents'][0]['parentHashes'][0]);preimages[k]=pre;ht[k]=h.headertext(x);bt[k]=' '.join('transactions { '+bodygen.txtext(q)+' }'for q in tx)
  info[k]={'id':row['id'],'merkle':mroot.hex(),'txids':[z.hex()for z in ids],'full':[z.hex()for z in full]}
 V['genesis']=gbytes;V['claim_visible']=bytes.fromhex(heads[19]['id']);assert V['target'].hex()==target and V['other'].hex()!=target
 assert info['target']['merkle']=='1af2c0482ef485fea1858cccbafffe0bd6344113c0063caf5bad1d885c281c34'
 dig=sha(b'BTN10BODY1'+V['target']+len(preimages['target']).to_bytes(8,'little')+b''.join(len(q).to_bytes(8,'little')+q for q in preimages['target']))
 assert dig=='50bf0940b4ef9a90b88e6465994400ed512682257140d11dc8ba4fba1dc79473'
 def env(name,body='',req=0,resp=0):return enc(f'{name} {{ {body} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else ''))
 def inv(k,r=0):return env('invRelayBlock',h.htext('hash',V[k]),req=r)
 def req(keys,r=417):return env('requestRelayBlocks',' '.join(h.htext('hashes',V[k])for k in keys),req=r)
 def blk(k,r=417,body=None):return env('block','header { '+ht[k]+' } '+bt[body if body else k],resp=r)
 def lreq(k='target',r=417,lim=9):return env('requestBlockLocator',h.htext('highHash',V[k])+f' limit:{lim}',req=r)
 def loc(keys,r=417):return env('blockLocator',' '.join(h.htext('hashes',V[k])for k in keys),resp=r)
 good=[inv('target'),req(['target']),blk('target'),lreq(),loc(['target','parent_target'])]
 def frames(i,v,base=good):q=list(base);q[i]=v;return q
 def bundle(frames,directions=(1,0,1,0,1)):
  assert len(frames)==len(directions)
  return b'KBNRLY01'+len(frames).to_bytes(2,'little')+b''.join(bytes([d])+len(w).to_bytes(4,'little')+w for d,w in zip(directions,frames))
 def offline(name,fs=good,mutate=lambda c:None,swap=None,expected=False,old_scope=False,claimed=None,route=417,raw=None):
  d=a.work/name;s,home=new_state(d)
  if swap:prior.replace(s,swap)
  pre=prior.tree(s);traffic=packets();wire=bundle(fs)if raw is None else raw
  bf=d/'relay-bundle.bin';bf.write_bytes(wire);pin=sha(wire)
  cmd=[str(a.client),'--offline-acquire',str(s/'node'),str(roster),rp,'offline-relay-replay-review',look,str(bf),pin];mutate(cmd);r=invoke(cmd,s,home)
  assert traffic==packets()
  if expected:
   assert r['exit']==0,r
   j=[json.loads(l)for l in r['stdout'].splitlines()if l.startswith('{')];assert len(j)==1 and j[0]['event']=='offline-reconstructed-relay-replay-review'
   t=j[0];guard(t,old_scope)
   assert t['wireBundlePin']==pin and t['relayRoute']==route and t['frameCount']==5
   for k,q in zip(('invSha256','relayRequestSha256','relayResponseSha256','orphanLocatorRequestSha256','orphanLocatorResponseSha256'),fs):assert t[k]==sha(q),(k,t)
   assert t['bodyMerkleRoot']==info['target']['merkle'] and t['bodyDigest']==dig and t['txIds']==info['target']['txids'] and t['fullHashes']==info['target']['full'] and t['transactionCount']==len(preimages['target'])
   ls=['target','parent_target']if claimed is None else claimed;assert t['locatorHashes']==[V[k].hex()for k in ls]
   has_genesis='genesis'in ls
   assert t['locatorResult']==('AuthenticatedGenesisWitness'if has_genesis else 'NoAuthenticatedBody') and t['matchedAuthenticatedBody']==(g if has_genesis else None)
   assert all(t[k]is False for k in ('actualObservedNetworkTranscript','currentRelayRequestAllowed','currentRelayBodyAccepted','peerAncestryAuthenticated','independentMissingParentsAuthenticated','orphanInsertAllowed','triggerIbdAllowed','ibdCompletionAllowed'))
  else:assert r['exit']==2 and not any(l.startswith('{')for l in r['stdout'].splitlines()) and r['stderr'],r
  check_state(s,pre)
  if swap:prior.replace(s,{k:(a.latest/k).read_bytes()for k in swap});check_state(s,latest_tree)
  cases.append({'case':name,'result':r,'bundle_sha256':pin,'packets_unchanged':True,'connections':0,'old_markers_restored':bool(swap),'coherent_historical_review_only':old_scope})
  print('PASS',name,'offline zero packets, no relay/current authority',flush=True)
 offline('source-parent-exact',expected=True)
 offline('claimed-genesis-is-only-local-body',frames(4,loc(['target','parent_target','genesis'])),expected=True,claimed=['target','parent_target','genesis'])
 offline('source-visible-extra-claim-not-ancestry',frames(4,loc(['target','claim_visible'])),expected=True,claimed=['target','claim_visible'])
 offline('repeated-parent-and-genesis-no-ancestry',frames(4,loc(['target','parent_target','parent_target','genesis'])),expected=True,claimed=['target','parent_target','parent_target','genesis'])
 alt=[inv('target'),req(['target'],418),blk('target',418),lreq(r=418),loc(['target','parent_target'],418)]
 offline('independent-route418',alt,expected=True,route=418)
 offline('coherent-older-diagnostic',swap=prior.marker_snapshot(a.old),expected=True,old_scope=True)
 offline('wrong-independent-bundle-pin',mutate=setarg(8,'00'*32))
 offline('valid-old-lookahead-current',mutate=setarg(6,manifest['generations'][1]['source_pin']))
 offline('archive-wrong-roster-pin',mutate=setarg(4,'00'*32))
 offline('wrong-inv-target',frames(0,inv('other')))
 offline('known-genesis-inv-not-current-target',frames(0,inv('genesis')))
 offline('routed-inv-refused',frames(0,inv('target',417)))
 offline('wrong-request-target',frames(1,req(['other'])))
 offline('multi-request-refused',frames(1,req(['target','other'])))
 offline('zero-request-route-refused',frames(1,req(['target'],0)))
 offline('wrong-block-route',frames(2,blk('target',418)))
 offline('wrong-real-block-id',frames(2,blk('other')))
 offline('wrong-committed-body-root',frames(2,blk('target',body='other')))
 offline('wrong-locator-high',frames(3,lreq('other')))
 offline('wrong-locator-limit',frames(3,lreq(lim=8)))
 offline('wrong-locator-request-route',frames(3,lreq(r=418)))
 offline('wrong-locator-response-route',frames(4,loc(['target','parent_target'],418)))
 offline('wrong-locator-start',frames(4,loc(['genesis','target'])))
 offline('empty-locator',frames(4,loc([])))
 offline('genuine-but-outside-capture-claim',frames(4,loc(['target','other'])))
 offline('wrong-frame-direction',raw=bundle(good,(0,0,1,0,1)))
 offline('partial-bundle',raw=bundle(good)[:-1])
 offline('trailing-bundle-byte',raw=bundle(good)+b'\0')
 offline('wrong-frame-count',raw=bundle(good[:4],(1,0,1,0)))
 offline('wrong-magic',raw=b'BADRLY01'+bundle(good)[8:])
 for marker in prior.MARKERS:offline('torn-'+marker,swap={marker:(a.old/marker).read_bytes()})
 dirty=bytearray((a.latest/'node-lifecycle').read_bytes());dirty[9]=0;dirty[356:]=bytes.fromhex(sha(dirty[:356]));offline('validly-unclean-lifecycle',swap={'node-lifecycle':bytes(dirty)})
'''
s=s[:start]+new_offline+s[end:]
out.write_text(s)
print('Independent recovered-relay QA source SHA',hashlib.sha256(out.read_bytes()).hexdigest())
