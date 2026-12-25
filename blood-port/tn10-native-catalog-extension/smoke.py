"""Separate actual production read-only CLI, private native fixture writer, SIGKILL, and fresh recovery."""
import hashlib,json,select,signal,subprocess,sys
from pathlib import Path
exe=Path(sys.argv[1]);driver=Path(sys.argv[2]);folder=Path(sys.argv[3]);folder.mkdir(exist_ok=False);prefix=folder/'node'
oracle=json.loads(Path(sys.argv[4]).read_text())['generations']
sha=lambda b:hashlib.sha256(b).hexdigest()
def file_state():return {p.name:sha(p.read_bytes())for p in folder.iterdir()if p.is_file()}
def stat(j,clean,epoch):
    before=file_state()
    r=subprocess.run([str(exe),'--offline-catalog-status',str(prefix)],capture_output=True,check=True,timeout=1200)
    assert file_state()==before,'read-only status mutated disk'
    x=json.loads(r.stdout);o=oracle[j]
    assert x['mode']=='offline-native-catalog-status' and x['genesisVerified'] and x['cleanShutdown']==clean and x['lifecycleEpoch']==epoch
    assert x['globalGeneration']==j and x['globalDigest']==o['global_digest'] and x['archiveRow']==o['archive_row'] and x['archiveRoot']==o['archive_root']
    assert x['indexedEvidence']==o['global_count'] and x['syncGeneration']==j and x['syncDigest']==o['generation'] and x['sourcePin']==o['source_pin'] and x['checkpointPin']==o['checkpoint_pin']
    assert x['sourceCount']==o['source_count'] and x['isolatedBodies']==o['isolated_bodies'] and x['inputReferences']==o['input_refs'] and x['currentEvidence']==o['count'] and x['highWater']==o['high_water']
    assert x['routes']==[dict(route=z['route'],id=z['id'],staged=z['staged'],transmitAllowed=False)for z in o['routes']]
    assert x['currentSyncExact'] and x['currentAdmitted']==0
    for k in ('archiveEligibleCurrentTN10','currentHistoryAuthenticated','currentAdmissionAllowed','currentActiveUtxo','publicNetworkStarted'):assert not x[k]
    assert sha((folder/'node-catalog-published-active').read_bytes())==o['global_digest']
    assert (folder/'node-sync-active').read_bytes()[8:40].hex()==o['generation']
    return x
p=subprocess.Popen([str(driver),'stage',str(prefix)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    ready,_,_=select.select([p.stdout],[],[],1200);assert ready
    line=p.stdout.readline()
    if line!=b'STAGED_ACTUAL_ROUTE403_404_DURABLE\n':
        e=p.stderr.read() if p.poll() is not None else b''
        raise AssertionError((line,p.poll(),e))
    s=stat(8,False,1);assert s['routes'][0]['staged'] and s['routes'][1]['staged']
    before=file_state();p.kill();p.wait(timeout=30);assert p.returncode==-signal.SIGKILL;assert file_state()==before
    print('Native catalog CLI read exact two staged original body receipts while lifecycle open; SIGKILL preserved all bytes.',flush=True)
finally:
    if p.poll() is None:p.kill();p.wait(timeout=30)
    p.stdin.close();p.stdout.close();p.stderr.close()
# Distinct native process reopens previously staged receipts and validates
# the independent 16-generation tape/catalog/global hashes while advancing.
r=subprocess.run([str(driver),'resume',str(prefix)],capture_output=True,timeout=1200)
assert r.returncode==0 and r.stdout==b'CLEAN_RESTART_FINAL_NINE_ROW_SOURCE\n',(r.returncode,r.stdout,r.stderr)
s=stat(15,True,2);assert s['sourceCount']==9 and s['isolatedBodies']==9 and s['inputReferences']==103 and s['currentEvidence']==37 and s['indexedEvidence']==298
print('Fresh native recovery preserved staged route authority boundary, advanced all nine observed rows, cleanly shut down.',flush=True)
print('Separate production native CLI reports exact 298 indexed evidence / 37 current partial / 103 input refs; no writes, zero current admission.',flush=True)
# A corrupt generation never silently falls back to older coherent state.
marker=folder/'node-catalog-published-active';old=marker.read_bytes();bad=bytearray(old);bad[50]^=1;marker.write_bytes(bad)
before=file_state();r=subprocess.run([str(exe),'--offline-catalog-status',str(prefix)],capture_output=True,timeout=1200)
assert r.returncode!=0 and r.stdout==b'' and file_state()==before
marker.write_bytes(old);stat(15,True,2);print('Corrupted current global selection refused, exact restoration verified.',flush=True)
