"""Kill only our owned offline fixture executable after real inner publications."""
import hashlib,json,select,signal,subprocess,sys
from pathlib import Path
exe=Path(sys.argv[1]);d=Path(sys.argv[2]);d.mkdir(exist_ok=False);prefix=d/'node'
o=json.loads(Path(sys.argv[3]).read_text())['generations']
sha=lambda b:hashlib.sha256(b).hexdigest()
marker=d/'node-published-active';archive=d/'node-archive-active.manifest';sync=d/'node-sync-active'
def digest():return sha(marker.read_bytes())
def checkinners():
    assert sha(archive.read_bytes())==o[1]['archive']
    assert sync.read_bytes()[8:40].hex()==o[1]['sync']
    for k,page in enumerate(o[1]['pages']):
        if page['count']:assert sha((d/f'node-page-{k:02x}-active.manifest').read_bytes())==page['digest']
p=subprocess.Popen([str(exe),'stage',str(prefix)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    ready,_,_=select.select([p.stdout],[],[],1200);assert ready
    line=p.stdout.readline();assert line==b'ALL_INNER_GENERATIONS_READY_GLOBAL_STILL_OLD\n',(line,p.poll())
    checkinners();assert digest()==o[0]['digest']
    p.kill();p.wait(timeout=30);assert p.returncode==-signal.SIGKILL
    checkinners();assert digest()==o[0]['digest']
    print('SIGKILL after actual archive/sync/page pointers advanced; old global marker independently verified',flush=True)
finally:
    if p.poll() is None:p.kill();p.wait(timeout=30)
    p.stdin.close();p.stdout.close();p.stderr.close()
r=subprocess.run([str(exe),'resume',str(prefix)],capture_output=True,check=True,timeout=1200)
assert r.stdout==b'FRESH_PROCESS_ACTIVATED_EXACT_COMBINED_GENERATION\n',r.stdout
assert digest()==o[1]['digest'];checkinners()
print('Fresh process opened old immutable component generations, then activated exactly the new selection',flush=True)
q=subprocess.run([str(exe),'verify',str(prefix)],capture_output=True,check=True,timeout=1200)
assert q.stdout==b'COLD_REOPEN_6820_ARCHIVAL_263_CURRENT_EVIDENCE_ZERO_ADMISSION\n',q.stdout
assert digest()==o[1]['digest'];checkinners()
print('Second fresh process verified exact published marker plus archival UTXO and 263 current evidence only.',flush=True)
