"""One actual persisted current generation, exact request bytes, and replayed proof gate."""
import argparse,hashlib,importlib.util,json,os,shutil,struct,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def read_source(raw,pin,target):
 assert raw[:8]==b'KBNACQ01';off=10;out=None
 for _ in range(int.from_bytes(raw[8:10],'little')):
  source=raw[off:off+32].hex();clock,n=struct.unpack_from('<QH',raw,off+32);off+=42
  for _ in range(n):
   h=raw[off:off+32].hex();sz=struct.unpack_from('<I',raw,off+32)[0];off+=36
   b=raw[off:off+sz];off+=sz
   if source==pin and h==target:
    assert out is None and hashlib.blake2b(b,digest_size=32,key=b'BlockHash').hexdigest()==h
    out=b,clock
 assert off==len(raw)and out is not None
 return out
def run(exe,src,store,w,protoc):
 w.mkdir();prefix=w/'node'
 spec=importlib.util.spec_from_file_location('terminal_fixture',P/'next-tn10-authority-integration/fixture.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 proof=m.gen(src);proof_path=w/'official-genesis-proof.bin';proof_path.write_bytes(proof)
 manifest=json.loads((src/'blood-port/tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 oracle=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 r=store/'split/consumer/expanded24.roster';rp=manifest['files'][r.name]['sha256'];look=manifest['reference_pin'];t=manifest['target_id']
 assert sha(r.read_bytes())==rp and oracle['target']==t
 def tree(directory):return {p.name:sha(p.read_bytes())for p in directory.glob('node-*')if p.is_file()}
 original_store=tree(store)
 for p in store.glob('node-*'):
  if p.is_file():shutil.copy2(p,w/p.name)
 assert tree(w)==original_store and len(original_store)>=16
 local_genesis=proof[14:46].hex()
 header,clock=read_source(r.read_bytes(),look,t);declared=header[-32:].hex()
 assert declared==oracle['declared_pruning']!=local_genesis
 schema=src/'protocol/p2p/proto';pc=[protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto']
 def pb(s):return subprocess.check_output(pc,input=s.encode())
 def fld(z):return 'blockLocatorHashes { bytes:"'+''.join(chr(92)+'%03o'%x for x in bytes.fromhex(z))+'" }'
 def loc(*hs):return pb('ibdChainBlockLocator {'+' '.join(fld(x)for x in hs)+'}')
 expected=pb('requestPruningPointProof{}').hex();assert expected=='820300'
 locator=w/'no-shared-locator.pbuf';locraw=loc(t,declared);locator.write_bytes(locraw)
 prev=[look,str(locator),sha(locraw)];report=[]
 def call(cmd,*args,deny=False,pin=rp):
  b=tree(w)
  q=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(r),pin,cmd,*map(str,args)],capture_output=True,text=True,timeout=360)
  assert tree(w)==b and tree(store)==original_store,(cmd,'state changed')
  report.append({'command':cmd,'exit':q.returncode})
  if deny:
   assert q.returncode==2 and not q.stdout,(cmd,args,q.returncode,q.stdout,q.stderr)
   return q.stderr
  assert q.returncode==0,(cmd,args,q.returncode,q.stderr);return json.loads(q.stdout)
 def prog(*args,deny=False):return call('proof-progression',*prev,*args,deny=deny)
 def common(q):
  assert q['event']=='offline-proof-progression' and q['network']=='kaspa-testnet-10'
  assert q['target']==t and q['sourcePin']==look and q['generation']==oracle['generation']
  assert q['candidateReviewPin']==oracle['review_pin'] and q['declaredPruningPoint']==declared and q['localPruningPoint']==local_genesis and q['proofRequestHex']==expected
  assert not any(q[k]for k in ['remoteProofAuthenticated','wireResponseCorrelatedToLiveRequest','nextTrustedRequestAllowed','nextSmtRequestAllowed','nextUtxoRequestAllowed','stateImportAllowed','transmissionAllowed','synced'])
 a=prog();common(a);assert a['phase']=='NeedCompletePeerProof' and a['blocker']=='NeedCompletePeerProof' and a['nextExactWireRequestHex']==expected and not a['archivedWireReceiptComplete'] and not a['proofPointMatchesRequested'] and a['proofReferences']==a['proofChunks']==0
 b=prog(proof_path,sha(proof));common(b)
 assert b['phase']=='ArchiveProofReviewedBlocked' and b['blocker']=='LocalGenesisCannotAdvance' and b['nextExactWireRequestHex'] is None and b['archivedWireReceiptComplete'] and not b['proofPointMatchesRequested']
 assert b['proofPoint']==local_genesis and b['proofReferences']==b['proofChunks']==251
 c=call('proof-request-review',locator,sha(locraw));assert c['requestHex']==expected and c['lifecycleDigest']==a['lifecycleDigest'] and c['target']==a['target'] and c['declaredPruningPoint']==declared and c['replayClock']==clock
 d=call('proof-terminal',look,proof_path,sha(proof));assert all(d[k]==b[k]for k in ['target','generation','sourcePin','candidateReviewPin','blocker','proofReferences','proofChunks','proofPoint','declaredPruningPoint'])
 e=call('candidate-review',t);assert e['generationDigest']==a['generation'] and e['lifecycleDigest']==a['lifecycleDigest'] and not e['admissionAllowed'] and 'AdoptedProcessingPruning' in e['writeBarriers']
 assert call('locator-review',locator,sha(locraw))['phase']=='no-shared'
 # All success and refusal queries reopen a single current generation. No
 # reading a fabricated terminal flag or accepting an external pin as
 # consensus authority.
 prog(proof_path,'00'*32,deny=True)
 def refused(name,raw):
  p=w/(name+'.bin');p.write_bytes(raw);assert 'Malformed or incomplete' in prog(p,sha(raw),deny=True)
 rbad=bytearray(proof);rbad[14:46]=bytes.fromhex(declared);refused('retagged-current-point',rbad)
 rbad=bytearray(proof);rbad[10]^=1;refused('wrong-proof-route',rbad)
 trunc=bytearray(proof);trunc[46:48]=struct.pack('<H',251);pos=48
 for _ in range(251):pos+=4+struct.unpack_from('<I',trunc,pos)[0]
 refused('missing-terminal',bytes(trunc[:pos]));refused('extra-byte',proof+b'\0')
 for name,locbad in [('known-genesis',loc(t,local_genesis)),('wrong-point',loc(t,'01'*32)),('reverse',loc(declared,t))]:
  p=w/(name+'.pbuf');p.write_bytes(locbad);call('proof-progression',look,p,sha(locbad),deny=True)
 call('proof-progression','00'*32,locator,sha(locraw),deny=True)
 call('proof-progression',*prev,pin='00'*32,deny=True)
 assert prog()==a
 return {'scope':'Native archived TN10 proof progression, exact offline no-shared request, complete prior genesis receipt rejected as current authority','target':t,'local_store_files':len(original_store),'original_store_unchanged':tree(store)==original_store,'proof_fixture_sha256':sha(proof),'request_protoc_hex':expected,'native_calls':report,'state_digest_aggregate':sha(b''.join(k.encode()+b'\0'+bytes.fromhex(v)for k,v in sorted(original_store.items()))),'native_binary_sha256':sha(exe.read_bytes()),'before':a,'after':b,'isolated_candidate_write_barriers':e['writeBarriers']}
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for arg in ['exe','src','store','work','receipt']:p.add_argument(arg,type=Path)
 a=p.parse_args();z=run(a.exe,a.src,a.store,a.work,os.environ.get('PROTOC')or shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'))
 a.receipt.write_text(json.dumps(z,indent=2)+'\n');print('PASS',len(z['native_calls']),'real native queries, exact protoc request, historical complete receipt refused as current authority,',z['local_store_files'],'files unchanged per query')
