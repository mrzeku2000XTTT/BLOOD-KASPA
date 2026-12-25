"""Kill only the private child fixture process after two stable shard writes."""
import hashlib,json,os,select,signal,subprocess,sys
from pathlib import Path
exe=Path(sys.argv[1]);base=Path(sys.argv[2]);base.mkdir(exist_ok=False)
oracle=json.loads(Path(sys.argv[3]).read_text())['generations'];prefix=base/'fixture'
ptr=base/'fixture-active.manifest'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=subprocess.Popen([str(exe),'stage',str(prefix)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    ready,_,_=select.select([p.stdout],[],[],600)
    if not ready:raise TimeoutError('stage marker did not arrive')
    line=p.stdout.readline()
    assert line==b'STAGED_TWO_OF_FIVE\n', (line,p.poll())
    old=sha(ptr);assert old==oracle[0]['manifest']
    n=len(list(base.glob('fixture-shard-*')));assert n==66,n
    # Real process death, fixed known point after two stable immutable writes.
    p.kill();p.wait(timeout=30)
    assert p.returncode==-signal.SIGKILL,p.returncode
    assert sha(ptr)==old
    print('SIGKILL after 2/5 staged shards: old active pointer intact, 66 shard objects')
finally:
    if p.poll() is None:p.kill();p.wait(timeout=30)
    p.stdin.close();p.stdout.close();p.stderr.close()
q=subprocess.run([str(exe),'resume',str(prefix)],capture_output=True,timeout=600,check=True)
assert q.stdout==b'RESUMED_COMMIT_6820\n',q.stdout
assert sha(ptr)==oracle[1]['manifest']
assert len(list(base.glob('fixture-shard-*')))==69
print('Fresh process resumed remaining immutable writes and activated exact row5000 manifest')
r=subprocess.run([str(exe),'verify',str(prefix)],capture_output=True,timeout=600,check=True)
assert r.stdout==b'FRESH_PROCESS_6820_ROOT_VERIFIED\n',r.stdout
assert sha(ptr)==oracle[1]['manifest']
print('Second fresh process rebuilt all 6820 disk records and verified original root')
