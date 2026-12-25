"""Build original current source candidate transcripts for dependency BFS.
Rows17/19/21 use exact original archived producer Block response payload
with diagnostic route re-encoded; target23 uses prior canonical isolated
body reconstruction. All INV/locators are hypothetical, not peer traffic."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,subprocess
sha=lambda b:hashlib.sha256(b).hexdigest()
def modfile(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def dep_pack(groups):
 return b'KBNDEP01'+struct.pack('<H',len(groups))+b''.join(struct.pack('<H',len(g))+b''.join(struct.pack('<I',len(b))+b for b in g)for g in groups)
def generate(src,store,out,protoc,relay_fixture):
 bp=src/'blood-port';rf=modfile('relay_fixture',Path(__file__).resolve().parent.parent/'next-tn10-native-relay-progression/fixture.py')
 h=modfile('header_fixture',bp/'peer-header-transport/verify_headers.py')
 m=json.loads((bp/'tn10-public-capture24-adapter/fixture-manifest.json').read_text())
 raw=(store/'split/consumer/expanded24.roster').read_bytes();assert sha(raw)==m['files']['expanded24.roster']['sha256']
 p=10;rows=[]
 for _ in range(int.from_bytes(raw[8:10],'little')):
  pin=raw[p:p+32].hex();clock,n=struct.unpack_from('<QH',raw,p+32);p+=42
  for _ in range(n):
   id=raw[p:p+32].hex();size=struct.unpack_from('<I',raw,p+32)[0];p+=36;pre=raw[p:p+size];p+=size
   if pin==m['reference_pin']:
    assert hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).hexdigest()==id
    rows.append((id,pre,h.parse_preimage(pre)))
 assert p==len(raw)and len(rows)==24
 target23=relay_fixture/'source-parent.bin';mi=json.loads((relay_fixture/'manifest.json').read_text())
 assert sha(target23.read_bytes())==mi['vectors']['source-parent']['sha256']
 f=target23.read_bytes();pos=10;fs=[]
 for i in range(5):
  d,ln=struct.unpack_from('<BI',f,pos);pos+=5;fs.append(f[pos:pos+ln]);pos+=ln
 assert pos==len(f);old23=fs[2]
 schema=src/'protocol/p2p/proto'
 def pb(text):return subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=text.encode())
 def octets(id):return '"'+''.join(chr(92)+'%03o'%b for b in bytes.fromhex(id))+'"'
 def ht(n,id):return n+' { bytes:'+octets(id)+' }'
 summaries={};bundles={}
 g='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
 for i in (17,19,21,23):
  route=500+i;id,pre,parsed=rows[i];parents=[x.hex()for x in parsed['levels'][0]]
  if i==23:old=old23;expected_root=mi['bodyInfo']['root']
  else:
   old=(store/'split/producer'/f'reply{i}.wire').read_bytes();pair=next(x for x in m['pairs']if x['row']==i)
   assert sha(old)==pair['response_sha256'] and pair['id']==id
   expected_root=pair['body_root']
  payload=dict(rf.fields(old))[2]
  header=dict(rf.fields(payload))[1]
  # Exact independently encoded canonical header from actual source row.
  hh=subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.BlockHeader','p2p.proto'],input=h.header_text(parsed).encode())
  assert header==hh and parsed['merkle'].hex()==expected_root
  full=rf.blob(2,payload)+rf.scalar(101,route)
  text=subprocess.check_output([protoc,'-I'+str(schema),'--decode=protowire.KaspadMessage','messages.proto'],input=full)
  assert pb(text.decode())==full
  inv=pb('invRelayBlock {'+ht('hash',id)+'}')
  req=pb('requestRelayBlocks {'+ht('hashes',id)+'} request_id:'+str(route))
  lr=pb('requestBlockLocator {'+ht('highHash',id)+' limit:9} request_id:'+str(route))
  claim=[id]+parents+([g]if i==19 else [])
  loc=pb('blockLocator {'+' '.join(ht('hashes',q)for q in claim)+'} response_id:'+str(route))
  records=[(1,inv),(0,req),(1,full),(0,lr),(1,loc)]
  bundles[i]=rf.pack(records)
  summaries[str(i)]={'id':id,'parents':parents,'locatorClaims':claim,'route':route,'bundleSha':sha(bundles[i]),'frameSha':[sha(b)for _,b in records]}
 configs={'two-groups':[[19,17],[23,21]],'single-chain':[[19,17]],'target-no-pool':[[19]],'unrelated-pool':[[23,21]],'duplicate-pool':[[19,17,17]],'target-as-pool':[[19,19]],'duplicate-group':[[19,17],[19,17]]}
 output={}
 for name,groups in configs.items():
  b=dep_pack([[bundles[i]for i in group]for group in groups]);(out/(name+'.bin')).write_bytes(b);output[name]={'sha':sha(b),'groups':groups}
 assert summaries['19']['parents']==[summaries['17']['id']]
 assert summaries['23']['parents']==[rows[22][0]]
 report={'scope':'Actual isolated persisted canonical current source rows, original archive relay payloads; reconstructed INV/locator only','rows':summaries,'fixtures':output,'root16':rows[16][0],'parent22':rows[22][0]}
 (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for n in ('source','store','out','relay_fixture'):p.add_argument(n,type=Path)
 p.add_argument('--protoc',required=True);a=p.parse_args();a.out.mkdir();generate(a.source,a.store,a.out,a.protoc,a.relay_fixture)
