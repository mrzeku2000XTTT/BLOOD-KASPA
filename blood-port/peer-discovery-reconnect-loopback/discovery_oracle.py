#!/usr/bin/env python3
"""Independent actual bound port oracle using official pinned protobuf."""
from pathlib import Path
import argparse,hashlib,shutil,subprocess,json,base64,gzip
D=Path(__file__).resolve().parent;P=D.parent;SCHEMA=P.parent/'protocol/p2p/proto';R=P/'archive-live-dynamic-reconnect';sha=lambda b:hashlib.sha256(b).hexdigest()
CASES=[('full',11,'Ok'),('stale-route',10,'Ok'),('duplicate-body',11,'Ok'),('exhausted',10,'Ok'),('malformed',11,'Malformed'),('duplicate',10,'Duplicate'),('forbidden-ip',11,'Forbidden'),('port-overflow',10,'Malformed'),('mapped-ip',11,'Forbidden'),('privileged-port',10,'Forbidden'),('empty',11,'Empty'),('wrong-route',10,'Route'),('cap',11,'Bounds')]
def pack(text):
 p=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert p
 b=subprocess.check_output([p,f'-I{SCHEMA}','--encode=protowire.KaspadMessage','messages.proto'],input=text.encode())
 subprocess.check_output([p,f'-I{SCHEMA}','--decode=protowire.KaspadMessage','messages.proto'],input=b)
 return b
def addr(ip,port):return 'addressList { ip:"'+''.join('\\%03o'%x for x in ip)+'" port:'+str(port)+' }'
def build(target):
 assert 1024<=target<=65535
 base=addr([127,0,0,1],target);req=pack('requestAddresses {}');empty=pack('addresses {}');assert req==bytes([50,0])and empty==bytes([10,0])
 plans=[]
 for i,(name,v,status) in enumerate(CASES):
  route='';body=base
  if i==4:body=addr([127,0,0,1,9],target)
  elif i==5:body=base+' '+base
  elif i==6:body=addr([192,0,2,1],target)
  elif i==7:body=addr([127,0,0,1],65536)
  elif i==8:body=addr([0]*10+[255,255,127,0,0,1],target)
  elif i==9:body=addr([127,0,0,1],80)
  elif i==10:body=''
  elif i==11:route='response_id:99 '
  elif i==12:body=' '.join(addr([127,0,0,1],20000+k)for k in range(17))
  result=pack(route+'addresses {'+body+'}')
  events=[dict(direction=d,wire_hex=b.hex(),wire_sha256=sha(b),wire_bytes=len(b))for d,b in [('recv',req),('send',empty),('send',req),('recv',result)]]
  plans.append(dict(mode=name,protocol=v,status=status,events=events))
 raw=gzip.decompress(base64.b64decode((R/'FIXTURES.json.gz.b64').read_bytes()));assert sha(raw)=='a1df69473baad90bd95a582415e9cfadbbbe9cbd4bd6bb14c57b3f93a00145ae';archive=json.loads(raw)
 return dict(scope='Independently encoded exact official local discovery wire at observed ephemeral loopback archive listener',target=target,plans=plans,archive_prior_fixture_sha256=sha(raw)),archive
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--port',type=int,required=True);o=a.parse_args();d,_=build(o.port);print(json.dumps(d,indent=2))
