"""Kill exclusively our private offline native fixture process at a stage boundary."""
import hashlib,json,select,signal,subprocess,sys
from pathlib import Path
exe=Path(sys.argv[1]);d=Path(sys.argv[2]);d.mkdir(exist_ok=False);prefix=d/'fixture'
oracle=json.loads(Path(sys.argv[3]).read_text())['crash_generations'];ptr=d/'fixture-active.manifest'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=subprocess.Popen([str(exe),'stage',str(prefix)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    ready,_,_=select.select([p.stdout],[],[],600)
    assert ready
    line=p.stdout.readline();assert line==b'STAGED_ONE_OF_TWO\n',(line,p.poll())
    old=sha(ptr);assert old==oracle[0]['hash']
    assert len(list(d.glob('fixture-candidate-*')))==2
    p.kill();p.wait(timeout=30);assert p.returncode==-signal.SIGKILL
    assert sha(ptr)==old
    print('SIGKILL after one of two new candidate writes: old header-only manifest unchanged')
finally:
    if p.poll() is None:p.kill();p.wait(timeout=30)
    p.stdin.close();p.stdout.close();p.stderr.close()
q=subprocess.run([str(exe),'resume',str(prefix)],capture_output=True,timeout=600,check=True)
assert q.stdout==b'REBOUND_AND_COMMITTED_THREE_NO_ADMISSION\n',q.stdout
assert sha(ptr)==oracle[1]['hash'] and len(list(d.glob('fixture-candidate-*')))==3
print('Fresh process reconstructed actual pipeline and routed session, activated three evidence objects')
r=subprocess.run([str(exe),'verify',str(prefix)],capture_output=True,timeout=600,check=True)
assert r.stdout==b'FRESH_PROCESS_CANDIDATES_REBOUND_ZERO_ADMISSION\n',r.stdout
assert sha(ptr)==oracle[1]['hash']
print('Second fresh process rebound all exact sources and confirmed zero current admissions/state writes')
