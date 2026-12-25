"""Make a genuine older candidate checkpoint with existing verified offline native CLI."""
import json,hashlib,subprocess,sys,shutil
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def prepare(exe,src,store,out):
 out.mkdir()
 # Keep actual execution in a new isolated directory, with read-only
 # external fixture bytes never overwritten.
 m=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 r=store/'split/consumer/expanded24.roster';pin=m['files'][r.name]['sha256']
 assert sha(r.read_bytes())==pin
 body=store/'split/consumer/body23.bin';bp=m['files'][body.name]['sha256'];assert sha(body.read_bytes())==bp
 pref=out/'node';prefix=[str(exe),'--offline-acquire',str(pref),str(r),pin]
 def execute(*args):
  p=subprocess.run(prefix+list(map(str,args)),capture_output=True,text=True,timeout=360)
  assert p.returncode==0,(p.stdout,p.stderr)
  q=json.loads(p.stdout);return q
 execute('init')
 look=m['reference_pin'];target=m['target_id'];p0=m['pools'][0]['pin']
 q=execute('batch-seed',look,p0,target,1,m['first_route'])
 assert q['native']['progress']['generationDigest']==m['generations'][0]['generation']
 q=execute('batch-body',look,target,body,bp)
 g=q['native']['progress'];expect=m['generations'][1]
 assert g['generationDigest']==expect['generation'] and g['catalogDigest']==expect['catalog'] and g['sourcePin']==expect['source_pin']
 assert g['visibleHeaders']==expect['source_count'] and g['isolatedBodies']==expect['isolated_bodies']
 assert not any(q['native'][k] for k in ('synced','networkStarted','currentAdmissionAllowed','currentActiveUtxo'))
 # Check actual old marker digests are the original independently pinned
 # native captured generation, not modified to fit our hypothesis.
 assert (out/'node-sync-active').read_bytes()[8:40].hex()==expect['generation']
 assert sha((out/'node-catalog-active.manifest').read_bytes())==expect['catalog']
 print('PASS genuine historical generation 1 prepared; files',(len(list(out.glob('node-*')))),flush=True)
 return q
if __name__=='__main__':
 prepare(*map(Path,sys.argv[1:]))
