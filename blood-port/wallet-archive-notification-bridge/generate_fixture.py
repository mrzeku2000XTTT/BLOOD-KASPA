#!/usr/bin/env python3
"""Verify exact archived event proof and extract only its changed subset; never copy full corpus."""
import json,hashlib,sys
from pathlib import Path
h=Path(__file__).resolve().parent
if len(sys.argv)<3:raise SystemExit('usage: generate_fixture.py ORIGINAL_RECEIPT EVENT_VERIFICATION [--check]')
def checked(path,sha):
 b=Path(path).read_bytes();assert hashlib.sha256(b).hexdigest()==sha,path;return json.loads(b)
archive=checked(sys.argv[1],'67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53')['actual_children']
events=checked(sys.argv[2],'b43d9c814af79e1844677aed4868bd5ec24c942bec1ac47a1854c101ca17b978')['watch_event_cli']
assert events['all_live_authority_false'] and events['independent_exact_original_outpoints']
def k(r):return bytes.fromhex(r['id'])+r['index'].to_bytes(4,'little')
def maturity(r,d):
 age=d-r['daa'];assert age>=0
 return 'Stasis' if r['coinbase']and age<50 else ('Pending' if age<(100 if r['coinbase']else 10)else 'Confirmed')
def ts(rows,d):
 b={x:[0,0]for x in ['Confirmed','Pending','Stasis']}
 for row in rows:
  q=b[maturity(row,d)];q[0]+=row['value'];q[1]+=1
 a,c,e=(b[x]for x in ['Confirmed','Pending','Stasis'])
 return dict(mature=a[0],pending=c[0],stasis=e[0],mature_count=a[1],pending_count=c[1],stasis_count=e[1])
def from_receipt(v):
 assert v['outgoingSompi']=='0'
 return dict(mature=int(v['matureSompi']),pending=int(v['pendingSompi']),stasis=int(v['stasisSompiDiagnostic']),mature_count=v['matureUtxoCount'],pending_count=v['pendingUtxoCount'],stasis_count=v['stasisUtxoCount'])
def arr(x):return '['+','.join(map(str,bytes.fromhex(x)))+']'
def record(r):
 assert set(r)=={'id','index','value','version','script','daa','coinbase','creator'}
 return 'kaspa.utxostate.Record{tx_id:'+arr(r['id'])+',index:'+str(r['index'])+',amount:'+str(r['value'])+',script_version:'+str(r['version'])+',script:'+arr(r['script'])+',daa_score:'+str(r['daa'])+',coinbase:'+str(r['coinbase']).lower()+',covenant_id:.None}'
def row(r,d):return '.Some(Row{watch:1,record:'+record(r)+',bucket:.'+maturity(r,d)+'})' if r else '.None'
def total(v):return 'Totals{'+','.join(f'{x}:{y}'for x,y in v.items())+'}'
watch=events['forward']['events'][0]['address']
code=['namespace kaspa.wallet_bridge']
manifest={}
for direction in ('forward','reverse'):
 v=events[direction]
 a,b=(archive[str(v[key])]for key in ('beforeRow','afterRow'))
 assert a['root']==v['beforeRoot'] and b['root']==v['afterRoot'] and a['pov']==v['beforeDaa'] and b['pov']==v['afterDaa']
 # This fixture contains just one script; confirm all rows match the exact watched script.
 script=a['rows'][0]['script']
 assert all(r['script']==script and r['version']==0 for r in a['rows']+b['rows'])
 x,y=({k(r):r for r in t['rows']}for t in (a,b));assert len(x)==a['row_count'] and len(y)==b['row_count']
 before=ts(a['rows'],a['pov']);after=ts(b['rows'],b['pov'])
 assert before==from_receipt(v['beforeBalance']) and after==from_receipt(v['afterBalance'])
 exp=[]
 def define(kind,key):
  p,q=x.get(key),y.get(key);e=p or q
  e0=dict(kind=kind,address=watch,txid=e['id'],index=e['index'],amountSompi=str(e['value']),coinbase=e['coinbase'],before=dict(acceptingDaa=p['daa'],maturity=maturity(p,a['pov']))if p else None,after=dict(acceptingDaa=q['daa'],maturity=maturity(q,b['pov']))if q else None)
  exp.append((e0,p,q))
 for key in sorted(x.keys()-y.keys()):define('Removed',key)
 for key in sorted(y.keys()-x.keys()):define('Added',key)
 for key in sorted(x.keys()&y.keys()):
  p,q=x[key],y[key]
  assert all(p[field]==q[field]for field in ['id','index','value','script','version','coinbase'])
  if p['daa']!=q['daa']:define('Updated',key)
  elif maturity(p,a['pov'])!=maturity(q,b['pov']):define('Maturity',key)
 assert [e[0]for e in exp]==v['events'] and len(exp)==11
 ev=','.join('Event{kind:.'+e['kind']+',before:'+row(p,a['pov'])+',after:'+row(q,b['pov'])+'}'for e,p,q in exp)
 code.append('priv fn '+direction+'_fixture()->Projection{Projection{before_daa:'+str(a['pov'])+',after_daa:'+str(b['pov'])+',before:'+total(before)+',after:'+total(after)+',events:['+ev+']}}')
 manifest[direction]=dict(before_row=a['row'],after_row=b['row'],before_root=a['root'],after_root=b['root'],before=before,after=after,changed_rows=[dict(kind=e['kind'],before=p,after=q)for e,p,q in exp])
manifest['watch']=watch
def save(path,text):
 if '--check'in sys.argv:assert path.read_text()==text,path
 else:path.write_text(text)
save(h/'bridge/actual_fixture.blood','\n'.join(code)+'\n')
save(h/'fixture-manifest.json',json.dumps(manifest,indent=2)+'\n')
print('Verified exact pinned original archive+event receipts; 11 unique watched outpoints, 2 ordered directions')
