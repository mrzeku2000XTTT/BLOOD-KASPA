"""Kill only our owned private offline lifecycle executable."""
import hashlib,json,select,signal,subprocess,sys
from pathlib import Path
exe=Path(sys.argv[1]);d=Path(sys.argv[2]);d.mkdir(exist_ok=False);prefix=d/'node'
o=json.loads(Path(sys.argv[3]).read_text());s=json.loads(Path(sys.argv[4]).read_text())
sha=lambda a:hashlib.sha256(a).digest()
marker=d/'node-lifecycle';genesis=d/'node-genesis';ptr=d/'node-sync-active'
def md():return sha(marker.read_bytes()).hex()
def gd():return sha(genesis.read_bytes()).hex()
def active():return ptr.read_bytes()[8:40].hex()
p=subprocess.Popen([str(exe),'stage',str(prefix)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    ready,_,_=select.select([p.stdout],[],[],600);assert ready
    line=p.stdout.readline();assert line==b'OPEN_LIFECYCLE_OLDER_THAN_VERIFIED_SYNC\n',(line,p.poll())
    assert md()==o['markers'][5]['digest'] and active()==s[1]['generation'] and gd()==o['genesis_image_sha256']
    p.kill();p.wait(timeout=30);assert p.returncode==-signal.SIGKILL
    assert md()==o['markers'][5]['digest'] and active()==s[1]['generation']
    print('SIGKILL with open lifecycle at old generation; newer verified sync and exact genesis remain')
finally:
    if p.poll() is None:p.kill();p.wait(timeout=30)
    p.stdin.close();p.stdout.close();p.stderr.close()
r=subprocess.run([str(exe),'resume',str(prefix)],capture_output=True,check=True,timeout=600)
assert r.stdout==b'UNCLEAN_RESTART_VERIFIED_AND_CLEAN_SHUTDOWN\n',r.stdout
assert md()==o['markers'][7]['digest'] and active()==s[1]['generation'] and gd()==o['genesis_image_sha256']
print('Fresh process proves descendant generation, reopens unclean epoch, then records exact clean shutdown')
q=subprocess.run([str(exe),'verify',str(prefix)],capture_output=True,check=True,timeout=600)
assert q.stdout==b'FRESH_PROCESS_CLEAN_GENESIS_AND_PHASE_READ_ONLY\n',q.stdout
assert md()==o['markers'][7]['digest']
print('Second fresh process verifies clean marker, exact local genesis and read-only partial query')
