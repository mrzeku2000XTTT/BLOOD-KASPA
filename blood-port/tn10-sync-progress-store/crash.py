"""Real subprocess kill only on the private offline test executable."""
import hashlib,json,select,signal,subprocess,sys
from pathlib import Path
exe=Path(sys.argv[1]);d=Path(sys.argv[2]);d.mkdir(exist_ok=False)
sync=d/'sync';cat=d/'catalog';oracle=json.loads(Path(sys.argv[3]).read_text())
ptr=d/'sync-active';cptr=d/'catalog-active.manifest';intent=d/'sync-intent'
sha=lambda a:hashlib.sha256(a).digest()
def active():
    a=ptr.read_bytes();assert a[:8]==b'KBSYACT1' and sha(a[:40])==a[40:]
    return a[8:40].hex()
def cat_digest():return sha(cptr.read_bytes()).hex()
p=subprocess.Popen([str(exe),'stage',str(sync),str(cat)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    ready,_,_=select.select([p.stdout],[],[],600);assert ready
    line=p.stdout.readline();assert line==b'CATALOGUE_AHEAD_SYNC_POINTER_OLD\n',(line,p.poll())
    assert active()==oracle[2]['generation'] and cat_digest()==oracle[3]['catalog']
    r=intent.read_bytes();assert r[:8]==b'KBSYINT1' and sha(r[:136])==r[136:]
    assert r[40:72].hex()==oracle[3]['generation']
    p.kill();p.wait(timeout=30);assert p.returncode==-signal.SIGKILL
    assert active()==oracle[2]['generation'] and cat_digest()==oracle[3]['catalog']
    print('SIGKILL after candidate manifest advanced, sync pointer old; exact durable intent retained')
finally:
    if p.poll() is None:p.kill();p.wait(timeout=30)
    p.stdin.close();p.stdout.close();p.stderr.close()
q=subprocess.run([str(exe),'resume',str(sync),str(cat)],capture_output=True,timeout=600,check=True)
assert q.stdout==b'RECOVERED_AND_ADVANCED_TO_TWO_LINKS\n',q.stdout
assert active()==oracle[6]['generation'] and cat_digest()==oracle[6]['catalog']
print('Fresh process reconciled intent, retired old route 401 and acquired row6 on fresh 402')
r=subprocess.run([str(exe),'verify',str(sync),str(cat)],capture_output=True,timeout=600,check=True)
assert r.stdout==b'FRESH_PROCESS_EXACT_ROUTES_CHECKPOINT_ZERO_ADMISSION\n',r.stdout
assert active()==oracle[6]['generation'] and cat_digest()==oracle[6]['catalog']
print('Second fresh process verified exact 2-link checkpoint, routes 403/404, nine evidence records, no admission')
