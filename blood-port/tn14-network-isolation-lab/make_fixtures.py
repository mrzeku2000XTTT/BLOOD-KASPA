"""Independent protowire fixture construction; no network, node or user data."""
import json,re,struct,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
fn=here/'fixture_tests.blood'
ref=json.loads((here.parent/'tn14-profile-lab/reference.json').read_text())
tn10raw=bytes(map(int,re.search(r'let data: Vec<u8> = \[([^\]]+)\]',(here.parent/'core-workspace/header/parser_tests.blood').read_text().split('test "testnet_genesis" {')[1])[1].split(',')))
tn14raw=bytes.fromhex(ref['preimage'])
h=lambda b:hashlib.blake2b(b,key=b'BlockHash',digest_size=32).digest()
assert h(tn10raw).hex()=='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
assert h(tn14raw).hex()==ref['genesis']
def vi(n):
    v=bytearray()
    while n>=128:v.append((n&127)|128);n>>=7
    v.append(n);return bytes(v)
def fvi(k,n):return vi(k*8)+vi(n)
def field(k,b):return vi(k*8+2)+vi(len(b))+b
def env(k,id,b):return fvi(101,id)+field(k,b)
current=field(1,b'testnet')
server=lambda net:fvi(1,1)+fvi(2,2)+field(3,b'synthetic-fixture')+field(4,net)+fvi(5,1)+fvi(6,1)+fvi(7,100)
d={'genesis10':tn10raw,'genesis14':tn14raw,'current':env(1002,1,current),'server10':env(1093,3,server(b'testnet-10')),'server14':env(1093,3,server(b'testnet-14')),'server_wrong_type':env(1093,3,server(b'testnet')),'server_wrong_port':env(1093,3,server(b'16210')),'server_no_name':env(1093,3,fvi(1,1)),'server_dup':env(1093,3,server(b'testnet-14')+field(4,b'testnet-14')),'server_changed_id':env(1093,9,server(b'testnet-14')),'server_error':env(1093,3,server(b'testnet-14')+field(1000,b'fail')),'server_bad_bool':env(1093,3,field(4,b'testnet-14')+fvi(6,2)),'server_wrong_wire':env(1093,3,fvi(4,14)),'current_wrong_type':env(1002,1,field(1,b'mainnet')),'current_full_name':env(1002,1,field(1,b'testnet-14')),'dup_id':fvi(101,1)+env(1002,1,current),'req_net':env(1001,1,b''),'req_srv':env(1092,3,b'')}
d['marker10']=b'BLOODNET'+bytes([1,10,0,0,2,0])+h(tn10raw)
d['marker14']=b'BLOODNET'+bytes([1,14,1,1,3,0])+h(tn14raw)
s='// Generated independently by make_fixtures.py. RPC replies are synthetic.\nnamespace kaspa.network_isolation\n'
for n,b in d.items():s+='fn '+n+'()->Vec<u8>{['+','.join(map(str,b))+']}\n'
if fn.exists():assert fn.read_text()==s
else:fn.write_text(s)
print('verified',len(d),'offline fixtures')
