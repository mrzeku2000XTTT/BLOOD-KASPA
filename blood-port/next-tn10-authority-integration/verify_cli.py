"""Exercise compiled unified node against its genuine persisted 24-row capture."""
from pathlib import Path
import json,subprocess,hashlib,struct,sys
H=Path(__file__).resolve().parent
exe,source,store,fixture,out=map(Path,sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
m=json.loads((source/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text())
oracle=json.loads((source/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
roster=store/'split/consumer/expanded24.roster';pin=m['files']['expanded24.roster']['sha256'];look=m['reference_pin'];p=store/'node'
assert sha(roster.read_bytes())==pin
def tree():return {f.name:sha(f.read_bytes()) for f in store.glob('node-*') if f.is_file()}
before=tree();assert len(before)>=16
raw=fixture.read_bytes()
assert sha(raw)==sha(fixture.read_bytes())
def run(*args,deny=False):
 z=subprocess.run([str(exe),'--offline-acquire',str(p),str(roster),pin,'proof-terminal',look,*map(str,args)],capture_output=True,text=True,timeout=360)
 assert tree()==before,'unexpected node state mutation'
 if deny:
  assert z.returncode==2 and not z.stdout,(z.returncode,z.stdout,z.stderr)
  return
 assert z.returncode==0,(z.returncode,z.stdout,z.stderr)
 q=json.loads(z.stdout)
 assert q['target']==oracle['target'] and q['declaredPruningPoint']==oracle['declared_pruning'] and q['generation']==oracle['generation'] and q['sourcePin']==oracle['source_pin'] and q['candidateReviewPin']==oracle['review_pin']
 assert not any(q[k] for k in ('nextTrustedRequestAllowed','nextSmtRequestAllowed','nextUtxoRequestAllowed','stateImportAllowed','synced'))
 return q
results=[]
a=run();assert a['blocker']=='NeedCompletePeerProof' and a['proofReferences']==a['proofChunks']==0;results.append(a)
b=run(fixture,sha(raw));assert b['blocker']=='LocalGenesisCannotAdvance' and b['proofPoint']==b['localPruningPoint'] and b['proofPoint']!=b['declaredPruningPoint'] and b['proofReferences']==b['proofChunks']==251;results.append(b)
run(fixture,'00'*32,deny=True)
# All following corruptions have freshly recomputed outer pins, testing the
# native parser/terminal gate rather than only the file-hash check.
controls={}
def refused(name,r):
 f=out.parent/(name+'.bin');f.write_bytes(r);run(f,sha(r),deny=True);controls[name]=True
trunc=bytearray(raw);trunc[46:48]=struct.pack('<H',251)
pos=48
for i in range(251):n=struct.unpack_from('<I',trunc,pos)[0];pos+=4+n
refused('missing-terminal',bytes(trunc[:pos]))
wrong=bytearray(raw);wrong[14]^=1
refused('wrong-claimed-point',wrong)
bad=bytearray(raw);bad[10]^=1
refused('wrong-route',bad)
refused('extra-byte',raw+b'\0')
assert tree()==before
out.write_text(json.dumps({'scope':'actual persisted 24-row captured candidate, exact previously captured official v11 genesis proof replay','reports':results,'outer_pin_refused':True,'controls':controls,'node_files_unchanged':len(before),'state_digest_aggregate':sha(b''.join(k.encode()+b'\0'+bytes.fromhex(v)for k,v in sorted(before.items()))),'binary_sha256':sha(exe.read_bytes())},indent=2)+'\n')
print('PASS actual 24-row exact current candidate, complete official genesis proof refused, 5 negative controls,',len(before),'state files unchanged',flush=True)
