"""Rebuild actual persisted source target23 full Block wire from exact
original canonical header/body; INV and locator are illustrative archive
diagnostics, not observed historical packets or claims of ancestry."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,struct,subprocess
sha=lambda b:hashlib.sha256(b).hexdigest()
def var(n):
 o=bytearray()
 while n>=128:o.append((n&127)|128);n>>=7
 o.append(n);return bytes(o)
def take(raw,p):
 v=0;s=0
 while True:
  b=raw[p];p+=1;v|=(b&127)<<s
  if b<128:return v,p
  s+=7;assert s<64
def fields(raw):
 p=0;o=[]
 while p<len(raw):
  k,p=take(raw,p)
  if k&7==0:v,p=take(raw,p)
  elif k&7==2:
   n,p=take(raw,p);assert n<=len(raw)-p;v=raw[p:p+n];p+=n
  else:raise AssertionError('wire')
  o.append((k>>3,v))
 return o
def blob(k,v):return var(k*8+2)+var(len(v))+v
def scalar(k,v):return var(k*8)+var(v)
def pack(records):return b'KBNRLY01'+struct.pack('<H',len(records))+b''.join(struct.pack('<BI',i,len(x))+x for i,x in records)
def generate(src,store,out,protoc):
 f=src/'blood-port/next-tn10-native-body-progression/fixture.py'
 assert sha(f.read_bytes())==next(line.split('  ')[0]for line in(f.parent/'SHA256SUMS').read_text().splitlines()if line.endswith('  fixture.py'))
 spec=importlib.util.spec_from_file_location('body_fixture',f);mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 _,info,headers,frames=mod.generate(src,store,protoc)
 assert len(headers)==1 and len(frames)==2 and frames[1][0]==1
 target=info['id'];g='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
 oracle=json.loads((src/'blood-port/tn10-current-checkpoint-import-gate/oracle.json').read_text())['current'][0]
 parent=oracle['missing_authenticated_direct'];assert len(parent)==1
 parent=parent[0];assert bytes.fromhex(parent)in(store/'split/consumer/expanded24.roster').read_bytes()
 route=401
 def escaped(x):return '"'+''.join(chr(92)+'%03o'%b for b in bytes.fromhex(x))+'"'
 def hash_text(n,x):return n+' { bytes:'+escaped(x)+' }'
 schema=src/'protocol/p2p/proto'
 def pb(text):return subprocess.check_output([protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=text.encode())
 txs=[v for k,v in fields(dict(fields(frames[1][1]))[57]) if k==1]
 assert len(txs)==1
 full_nested=blob(1,headers[0])+b''.join(blob(2,t)for t in txs)
 block=blob(2,full_nested)+scalar(101,route)
 text=subprocess.check_output([protoc,'-I'+str(schema),'--decode=protowire.KaspadMessage','messages.proto'],input=block)
 assert pb(text.decode())==block
 inv=pb('invRelayBlock { '+hash_text('hash',target)+' }')
 req=pb('requestRelayBlocks { '+hash_text('hashes',target)+' } request_id:'+str(route))
 lr=pb('requestBlockLocator { '+hash_text('highHash',target)+' limit:9 } request_id:'+str(route))
 def loc(ids,rt=route):return pb('blockLocator { '+' '.join(hash_text('hashes',x)for x in ids)+' } response_id:'+str(rt))
 lists={'source-parent':[target,parent],'fabricated-genesis-claim':[target,parent,g],'unknown-claim':[target,'ff'*32],'wrong-high':[parent,target],'wrong-route':[target,parent]}
 records={}
 for name,ls in lists.items():
  wire=loc(ls,route+1 if name=='wrong-route'else route)
  rs=[(1,inv),(0,req),(1,block),(0,lr),(1,wire)]
  bundle=pack(rs);(out/(name+'.bin')).write_bytes(bundle)
  records[name]={'sha256':sha(bundle),'locatorHashes':ls,'frameHashes':[sha(x)for _,x in rs]}
 report={'scope':'Actual exact archived target23 canonical header and isolated body reconstructed in full Block; INV and locator illustrative, not observed peer or accepted ancestry','bodyInfo':info,'parent':parent,'genesis':g,'route':route,'vectors':records}
 (out/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(report,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('store',type=Path);p.add_argument('out',type=Path);p.add_argument('--protoc',required=True);a=p.parse_args()
 a.out.mkdir();generate(a.source,a.store,a.out,a.protoc)
