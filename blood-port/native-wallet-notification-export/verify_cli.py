#!/usr/bin/env python3
"""Cold CLI and independent original protobuf schema encoding/decoding verification."""
from pathlib import Path
import sys,hashlib,json,subprocess,tempfile
exe,old,new,tn,manifest,event_receipt,archive_receipt,proto,protoc,reconcile_receipt=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,w):
 b=p.read_bytes();assert sha(b)==w,p;return json.loads(b)
assert sha(proto.read_bytes())=='0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06'
v=read(event_receipt,'b43d9c814af79e1844677aed4868bd5ec24c942bec1ac47a1854c101ca17b978')['watch_event_cli']
m=read(manifest,'935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625')
orig=read(archive_receipt,'67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53')['actual_children']
prior=read(reconcile_receipt,'5c264bc66313829cb844ce953da145766e5dc089dbdfcc88c860d1c4cd5fc24f')['cold_cli']
watch,absent,tnwatch=m['archive'][0]['address'],m['archive'][0]['absent_address'],m['tn10_watch']
roots={p.parent.resolve()for p in [old,new,tn]}
def tree():return {str(f):sha(f.read_bytes())for p in roots for f in p.rglob('*')if f.is_file()}
start=tree();checks=[];proto_checks=[]
def call(*args,rc=0,error=None):
 state=tree();r=subprocess.run([str(exe),*map(str,args)],input='',capture_output=True,text=True,timeout=300)
 assert tree()==state
 assert r.returncode==rc,(args,r.returncode,r.stdout[:256],r.stderr[:600])
 checks.append([args[0],rc])
 if rc==2:
  assert not r.stdout.strip() and r.stderr.strip()
  if error:assert error in r.stderr,(args,r.stderr)
  return None
 if args[0]=='--help':return r.stdout
 assert not r.stderr
 return json.loads(r.stdout)
def enc(t,b,decode=False):
 cmd=[str(protoc),'-I',str(proto.parent),('--decode=' if decode else '--encode=')+t,str(proto)]
 r=subprocess.run(cmd,input=b,capture_output=True,timeout=90)
 assert r.returncode==0,r.stderr.decode(errors='replace')
 return r.stdout
def check_payload(a,t,text):
 body=enc(t,text.encode())
 assert a==dict(messageType=t,payloadHex=body.hex(),sha256=sha(body))
 decoded=enc(t,body,True);assert enc(t,decoded)==body
 proto_checks.append([t,len(body),sha(body)])
def key(x):return bytes.fromhex(x['txid'])+x['index'].to_bytes(4,'little')
def original_key(x):return bytes.fromhex(x['id'])+x['index'].to_bytes(4,'little')
def entry(e,row,side):
 assert e['txid']==row['id']and e['index']==row['index'] and e['amountSompi']==str(row['value']) and e[side]['acceptingDaa']==row['daa'] and e['coinbase']==row['coinbase']
 return 'address:'+json.dumps(e['address'])+' outpoint{transactionId:'+json.dumps(row['id'])+' index:'+str(row['index'])+'} utxoEntry{amount:'+str(row['value'])+' scriptPublicKey{version:'+str(row['version'])+' scriptPublicKey:'+json.dumps(row['script'])+'} blockDaaScore:'+str(row['daa'])+' isCoinbase:'+str(row['coinbase']).lower()+'}'
def source(row):
 a=orig[str(row)]
 return dict(scope='AuthenticatedHistoricalFixtureRoot',archiveRow=row,blockId=a['header'],utxoRoot=a['root'],daa=a['pov'],completeUtxoRows=a['row_count'])
def verify_export(obj,a,b,addresses,events):
 r=obj['receipt'];assert set(obj)=={'receipt','receiptSha256'}
 assert obj['receiptSha256']==sha(json.dumps(r,separators=(',',':'),ensure_ascii=True).encode())
 assert r['schema']=='blood.wallet.historical-notification-export.v1' and r['rustReference']=='2607c4629fe3eddad4e957247c6955358fc96e04'
 assert r['rpcProtoSha256']==sha(proto.read_bytes())and r['archiveReferenceSha256']=='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'
 assert r['network']=='devnet-reference' and r['before']==source(a) and r['after']==source(b) and r['watchAddresses']==sorted(addresses)
 assert r['payloadOrder']=='CanonicalOutpointSetsNotArrivalOrder' and r['historicalOnly'] is True and r['receiptIntegrityOnly'] is True
 assert all(r[x]is False for x in ['actualNotificationOrderKnown','actualTransportFramesObserved','currentAuthority','ownershipVerified','liveBalanceAvailable','persistentWrites'])
 x,y=({original_key(w):w for w in orig[str(i)]['rows']}for i in [a,b])
 ad=sorted([e for e in events if e['kind']in ['Added','Updated']],key=key)
 rm=sorted([e for e in events if e['kind']in ['Removed','Updated']],key=key)
 assert r['addedCount']==len(ad) and r['removedCount']==len(rm) and r['pairedMetadataUpdates']==sum(e['kind']=='Updated'for e in events)
 assert r['maturityDiagnostics']==[e for e in events if e['kind']=='Maturity']
 if ad or rm:
  t=' '.join('added{'+entry(e,y[key(e)],'after')+'}'for e in ad)+' '+' '.join('removed{'+entry(e,x[key(e)],'before')+'}'for e in rm)
  check_payload(r['utxosChanged'],'protowire.UtxosChangedNotificationMessage',t)
 else:assert r['utxosChanged']is None
 if source(a)['daa']!=source(b)['daa']:check_payload(r['virtualDaaEndpoint'],'protowire.VirtualDaaScoreChangedNotificationMessage','virtualDaaScore:'+str(source(b)['daa']))
 else:assert r['virtualDaaEndpoint']is None
 return r
assert 'archive-watch-export' in call('--help')
args=['archive-watch-export',old,4996,new,5000,watch,absent]
f=call(*args);rf=verify_export(f,4996,5000,[watch,absent],v['forward']['events'])
assert rf['addedCount']==6 and rf['removedCount']==2 and len(rf['maturityDiagnostics'])==3
assert call(*args)==f and call('archive-watch-export',old,4996,new,5000,absent,watch)==f
r=call('archive-watch-export',new,5000,old,4996,watch,absent);rr=verify_export(r,5000,4996,[watch,absent],v['reverse']['events'])
assert rr['addedCount']==2 and rr['removedCount']==6 and len(rr['maturityDiagnostics'])==3
assert call('archive-watch-export',new,5000,old,4996,absent,watch)==r and r['receiptSha256']!=f['receiptSha256']
for a,row,b,row2,w in [(old,4996,old,4996,watch),(new,5000,new,5000,watch),(old,4996,new,5000,absent)]:
 e=call('archive-watch-export',a,row,b,row2,w);verify_export(e,row,row2,[w],[])
# Bind digest to watch roster even if actual affected set is unchanged.
single=call('archive-watch-export',old,4996,new,5000,watch);s=verify_export(single,4996,5000,[watch],v['forward']['events'])
assert s['utxosChanged']==rf['utxosChanged'] and single['receiptSha256']!=f['receiptSha256']
assert call('archive-watch-reconcile',old,4996,new,5000,watch,absent)==prior['real_forward']
assert call('archive-watch-reconcile',new,5000,old,4996,watch,absent)==prior['real_reverse']
e=call('archive-watch-events',old,4996,new,5000,watch,absent);assert e['events']==v['forward']['events']
n=call('node-balance',tn,tnwatch,rc=3);assert n['balance']is None and n['availability']=='UnavailableUnsynced' and not n['liveBalanceAvailable']
for args,error in [
 (['archive-watch-export',old,4996,new,4996,watch],'Archive active checkpoint'),
 (['archive-watch-export',old,4997,new,5000,watch],'Only exact public archive rows'),
 (['archive-watch-export',old,4996,new,5000,watch,watch],'Invalid or duplicate'),
 (['archive-watch-export',old,4996,new,5000,tnwatch],'Invalid or duplicate'),
 (['archive-watch-export',old,4996,new.parent/'no-such-prefix',5000,watch],'Archive active checkpoint'),
 (['current-watch-export',tn,tnwatch],'Unsupported read-only'),
 (['sign',tn],'Unsupported read-only'),(['broadcast',tn],'Unsupported read-only')]:
 call(*args,rc=2,error=error)
with tempfile.TemporaryDirectory(prefix='wallet-export-corrupt-')as tmp:
 p=Path(tmp)/'bad';raw=bytearray(Path(str(new)+'-active.manifest').read_bytes());raw[-1]^=1;Path(str(p)+'-active.manifest').write_bytes(raw)
 call('archive-watch-export',old,4996,p,5000,watch,rc=2,error='Archive active checkpoint')
assert tree()==start
print(json.dumps(dict(native_cold_subprocess_checks=len(checks),archive_export_commands=sum(x[0]=='archive-watch-export'for x in checks),
 original_protobuf_encode_and_decode_checks=len(proto_checks),protoc_receipts=proto_checks,cold_files=len(start),all_cold_files_unchanged=True,
 forward=f,reverse=r,legacy_reconcile_exact=True,legacy_events_exact=True,current_unsynced_refused=True,checks=checks),indent=2))
