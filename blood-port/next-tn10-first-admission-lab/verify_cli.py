"""Verify the actual private proof-review node entry against a compiled upstream method and real archived source. Does not connect."""
import argparse,hashlib,json,os,subprocess,shutil
from pathlib import Path
H=Path(__file__).resolve().parent
SOURCES={'protocol/flows/src/ibd/flow.rs':'c04e5ea78cb883f2b0b17ed9edf21a412efca6d161dfade41b7023001d0e7fc7','consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233','consensus/core/src/config/bps.rs':'83d237e2160d7ccb6d4400bc0cf32e4409ae67aef751559344bc533e2b625957'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def raw(arch):
 d=bytes.fromhex(arch)
 n=int.from_bytes(d[2:10],'little');p=10
 for _ in range(n):
  k=int.from_bytes(d[p:p+8],'little');p+=8+32*k
 p+=96+8+4+8+8
 blue=int.from_bytes(d[p:p+8],'little');sz=int.from_bytes(d[p+8:p+16],'little');work=d[p+16:p+16+sz].rjust(24,b'\0')
 return blue,work.hex(),d[-32:].hex()
def run(exe,src,w,rustc,protoc):
 w.mkdir()
 for name,d in SOURCES.items():assert sha((src/name).read_bytes())==d,name
 flow=(src/'protocol/flows/src/ibd/flow.rs').read_text();p=flow.index('        let hst_header = consensus.async_get_header');end=flow.index('\n    }\n',p)
 # Exact original Rust no-shared branch, not a translated oracle.
 (w/'oracle.rs').write_text((H/'oracle-template.rs').read_text().replace('__BODY__',flow[p:end]))
 subprocess.run([rustc,'--edition=2021',w/'oracle.rs','-o',w/'oracle'],check=True)
 f=w/'fixtures';f.mkdir()
 subprocess.run(['python3',src/'blood-port/tn10-native-acquisition-node/generate.py','--check','--emit',f],check=True)
 m=json.load(open(f/'manifest.json'));r=f/'initial.roster';rp=m['files'][r.name]['sha256'];t=m['target'];g=m['configured_genesis'];prefix=w/'node'
 vs=json.load(open(src/'blood-port/cli-replay/public-tn10-same-block/vectors.json'))
 row=next(v for v in vs if v['hash']==t);blue,work,prune=raw(row['header_hex'])
 schema=src/'protocol/p2p/proto'
 enc=[protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto']
 def pb(s):return subprocess.check_output(enc,input=s.encode())
 # Actual protocol-shaped local fixture made from genuine persisted target
 # and that header's declared point; this is NOT a captured peer locator.
 def hash_field(z):return 'blockLocatorHashes { bytes:"'+''.join(chr(92)+'%03o'%x for x in bytes.fromhex(z))+'" }'
 def locator(*hs):return pb('ibdChainBlockLocator {'+' '.join(hash_field(x)for x in hs)+'}')
 expected=pb('requestPruningPointProof{}').hex()
 def call(*args):return subprocess.run([str(exe),'--offline-acquire',str(prefix),str(r),rp,*map(str,args)],capture_output=True,text=True,timeout=120)
 def good(*args):
  p=call(*args);assert p.returncode==0,(args,p.stderr);return json.loads(p.stdout)
 good('init');good('seed',m['source_pins']['initial8'],t,1,400);q=good('body',t,f/'body8.bin',m['files']['body8.bin']['sha256'])
 def tree():return {x.name:sha(x.read_bytes())for x in w.glob('node-*')if x.is_file()}
 base=tree();path=w/'locator.pbuf'
 def invoke(b,pin=None):
  path.write_bytes(b);z=call('proof-request-review',path,pin or sha(b));assert tree()==base;return z
 p=invoke(locator(t,prune));assert p.returncode==0,p.stderr;z=json.loads(p.stdout)
 assert z['requestHex']==expected and z['target']==t and z['declaredPruningPoint']==prune and z['relayBlueScore']==blue and z['relayBlueWork']==work and z['configuredPruningDepth']==1080000 and z['finalityDurationMs']==43200000
 assert z['lifecycleDigest']==q['lifecycleDigest'] and z['fixedPowVerified'] and z['requestPlanOnly']
 assert not any(z[k]for k in ['proofRequested','remoteCumulativeWorkAuthenticated','peerPruningPointAuthenticated','currentAdmissionAllowed','transmissionAllowed','synced'])
 timestamp=1633687894966
 assert subprocess.check_output([w/'oracle',str(blue),work,str(timestamp),str(z['replayClock'])],text=True).strip()=='request'
 rejects=[(locator(t,g),None),(locator(prune,t),None),(locator(t,'01'*32),None),(locator(t,prune),'00'*32),(b'\x00',None)]
 for b,pin in rejects:assert invoke(b,pin).returncode==2
 return {'scope':'offline archival candidate, fixture locator, actual native CLI and compiled upstream no-shared gate','request_hex':expected,'archived_target':t,'declared_pruning_point':prune,'blue_score':blue,'blue_work':work,'oracle_actual_archived_input':True,'refusals':len(rejects),'identical_durable_state_checks':1+len(rejects),'state':'No current import or synchronization','proofPlan':z}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('exe',type=Path);p.add_argument('source',type=Path);p.add_argument('work',type=Path);a=p.parse_args()
 print(json.dumps(run(a.exe,a.source,a.work,os.environ.get('RUSTC','rustc'),os.environ.get('PROTOC')or shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13')),indent=2))
