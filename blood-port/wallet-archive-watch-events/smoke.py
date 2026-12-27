#!/usr/bin/env python3
"""Independent projection from the original archive receipt and SDK maturity thresholds."""
from pathlib import Path
import sys,json,hashlib,subprocess,tempfile,collections
exe,seed,base,manifest,receipt=map(Path,sys.argv[1:])
for p,h in [(manifest,'935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625'),
            (receipt,'67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53')]:
 assert hashlib.sha256(p.read_bytes()).hexdigest()==h,p
o=json.loads(receipt.read_bytes())['actual_children'];mf=json.loads(manifest.read_bytes())
watch,absent=mf['archive'][0]['address'],mf['archive'][0]['absent_address']
script=o['4996']['rows'][0]['script']
def k(r):return bytes.fromhex(r['id'])+r['index'].to_bytes(4,'little')
def m(r,at):
 age=at-r['daa']
 assert age>=0
 return 'Stasis' if r['coinbase']and age<50 else ('Pending' if age<(100 if r['coinbase']else 10)else 'Confirmed')
def stage(r,at):return dict(acceptingDaa=r['daa'],maturity=m(r,at))
def expected(a,b,watch_on):
 x,y=o[str(a)],o[str(b)]
 ad,bd=x['pov'],y['pov']
 old={k(r):r for r in x['rows']if watch_on and r['version']==0 and r['script']==script}
 new={k(r):r for r in y['rows']if watch_on and r['version']==0 and r['script']==script}
 ev=[]
 def add(kind,p,q):
  r=p or q
  ev.append(dict(kind=kind,address=watch,txid=r['id'],index=r['index'],amountSompi=str(r['value']),coinbase=r['coinbase'],
      before=stage(p,ad)if p else None,after=stage(q,bd)if q else None))
 for i in sorted(old.keys()-new.keys()):add('Removed',old[i],None)
 for i in sorted(new.keys()-old.keys()):add('Added',None,new[i])
 for i in sorted(new.keys()&old.keys()):
  p,q=old[i],new[i]
  assert (p['id'],p['index'],p['value'],p['script'],p['coinbase'])==(q['id'],q['index'],q['value'],q['script'],q['coinbase'])
  if p['daa']!=q['daa']:add('Updated',p,q)
  elif m(p,ad)!=m(q,bd):add('Maturity',p,q)
 def balance(rows,at):
  buckets={k:[0,0]for k in ['Stasis','Pending','Confirmed']}
  for r in rows.values():buckets[m(r,at)][0]+=r['value'];buckets[m(r,at)][1]+=1
  c,p,s=(buckets[v] for v in ['Confirmed','Pending','Stasis'])
  return dict(matureSompi=str(c[0]),pendingSompi=str(p[0]),outgoingSompi='0',stasisSompiDiagnostic=str(s[0]),matureUtxoCount=c[1],pendingUtxoCount=p[1],stasisUtxoCount=s[1])
 count=collections.Counter(e['kind']for e in ev)
 return dict(beforeRow=a,beforeRoot=x['root'],beforeDaa=ad,afterRow=b,afterRoot=y['root'],afterDaa=bd,
  removed=count['Removed'],added=count['Added'],updated=count['Updated'],maturityChanged=count['Maturity'],
  events=ev,beforeBalance=balance(old,ad),afterBalance=balance(new,bd))
d=Path(tempfile.mkdtemp(prefix='wallet-events-',dir=base));p=d/'old';q=d/'new'
checks=[]
def run(prog,args,rc=0,error=None):
 r=subprocess.run([str(prog),*map(str,args)],input='',text=True,capture_output=True,cwd=d,timeout=300)
 assert r.returncode==rc,(args,r.returncode,r.stdout[:256],r.stderr[:600])
 checks.append([prog.name,str(args[0])if prog==exe else 'provision-'+str(args[1]),rc])
 if rc:
  assert not r.stdout.strip() and r.stderr.strip()
  if error:assert error in r.stderr,(args,r.stderr)
 return r
for prefix,row in [(p,4996),(q,4996),(q,5000)]:run(seed,[prefix,row])
def tree():return {str(x.relative_to(d)):hashlib.sha256(x.read_bytes()).hexdigest()for x in d.rglob('*')if x.is_file()}
initial=tree()
def cli(*args,rc=0,error=None):
 before=tree();x=run(exe,args,rc,error);assert tree()==before
 if rc:return None
 assert not x.stderr;return json.loads(x.stdout)
def request(a,b,addresses):
 i=(p if a==4996 else q);j=(p if b==4996 else q)
 v=cli('archive-watch-events',i,a,j,b,*addresses);ex=expected(a,b,watch in addresses)
 assert v.pop('mode')=='historical-watch-notification-projection'
 assert v.pop('historicalOnly')is True and v.pop('currentAuthority')is False and v.pop('liveSubscription')is False and v.pop('ownershipVerified')is False
 for field in ['beforeBalance','afterBalance']:assert v[field].pop('display') is not None
 assert v==ex,(v,ex)
 return v
forward=request(4996,5000,[watch,absent]);assert (forward['removed'],forward['added'],forward['maturityChanged'])==(2,6,3)
reverse=request(5000,4996,[absent,watch]);assert (reverse['removed'],reverse['added'],reverse['maturityChanged'])==(6,2,3)
assert request(4996,5000,[watch,absent])==forward
assert request(4996,4996,[watch])['events']==[]
assert request(5000,5000,[watch])['events']==[]
assert request(4996,5000,[absent])['events']==[]
cli('archive-watch-events',p,4996,q,5000,watch,watch,rc=2,error='Invalid or duplicate')
cli('archive-watch-events',p,4996,q,4996,watch,rc=2,error='Archive active checkpoint')
cli('archive-watch-events',p,4996,d/'missing',5000,watch,rc=2,error='Archive active checkpoint')
cli('archive-watch-events',p,4996,q,5000,mf['tn10_watch'],rc=2,error='Invalid or duplicate')
cli('archive-watch-events',p,4997,q,5000,watch,rc=2,error='Only exact public archive rows')
f=Path(str(q)+'-active.manifest');raw=f.read_bytes();bad=bytearray(raw);bad[-1]^=1;f.write_bytes(bad)
try:cli('archive-watch-events',p,4996,q,5000,watch,rc=2,error='Archive active checkpoint')
finally:f.write_bytes(raw)
assert tree()==initial
assert request(4996,5000,[watch])==forward
print(json.dumps(dict(wallet_event_subprocess_checks=len(checks),projection_requests=sum(x[1]=='archive-watch-events'for x in checks),
    forward=forward,reverse=reverse,unchanged_archive_files=True,independent_exact_original_outpoints=True,all_live_authority_false=True,
    repeated_deterministic=True,checks=checks),indent=2))
