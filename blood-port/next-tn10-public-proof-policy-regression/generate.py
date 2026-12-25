"""Independent offline allowlist + protocol fixture oracle (no DNS/network)."""
import argparse,hashlib,ipaddress,json,re,struct,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).digest()
def mk(rows,magic=b'KBTPAL01',count=None):
 return magic+struct.pack('<H',len(rows)if count is None else count)+b''.join(ipaddress.IPv4Address(ip).packed+struct.pack('<H',port)for ip,port in rows)
def vi(n):
 a=bytearray()
 while n>=128:a.append((n&127)|128);n>>=7
 a.append(n);return bytes(a)
def envelope(field,req=71,resp=0,payload=b''):
 r=vi(field*8+2)+vi(len(payload))+payload
 if resp:r+=vi(101*8)+vi(resp)
 if req:r+=vi(102*8)+vi(req)
 return r
def main(source,protoc,write=False):
 params=(source/'consensus/core/src/config/params.rs').read_bytes()
 network=(source/'consensus/core/src/network.rs').read_bytes()
 assert sha(params).hex()=='dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233'
 assert sha(network).hex()=='3b9673db515465d0839f99c0771bcd2a5adcd0f2da1731f7b5794e3070e18aa4'
 tn10=params.decode().split('pub const TESTNET_PARAMS: Params = Params {',1)[1].split('net: NetworkId::with_suffix(NetworkType::Testnet, 10)',1)[0]
 assert re.findall(r'"([^"]+)"',tn10)==['seeder1-tn.kaspad.net','dnsseeder-kaspa-testnet.x-con.at','n-testnet-10.kaspa.ws']
 assert 'Some(10) => 16211,' in network.decode()
 proto=source/'protocol/p2p/proto/messages.proto'
 b=proto.read_bytes();assert sha(b).hex()=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
 fields=[(name,int(n))for name,n in re.findall(r'^\s+\w+Message\s+(\w+)\s*=\s*(\d+)\s*;',b.decode(),re.M)]
 assert ('requestPruningPointProof',48) in fields
 assert 'uint32 response_id = 101;' in b.decode() and 'uint32 request_id = 102;' in b.decode()
 proof=subprocess.check_output([protoc,'-I'+str(proto.parent),'--encode=protowire.KaspadMessage',proto.name],input=b'requestPruningPointProof {} request_id:71')
 assert proof==envelope(48) and proof.hex()=='820300b00647'
 ok=mk([('1.1.1.1',16211),('8.8.8.8',16211)])
 alt=mk([('9.9.9.9',16211)])
 max16=mk([(f'11.1.1.{i}',16211)for i in range(1,17)])
 allow_bad={'empty':b'','bad_magic':mk([('1.1.1.1',16211)],b'KBTPAL02'),'zero_count':mk([]),'wrong_count':mk([('1.1.1.1',16211)],count=2),'truncated':ok[:-1],'extended':ok+b'\x00','duplicate':mk([('1.1.1.1',16211)]*2),'unsorted':mk([('8.8.8.8',16211),('1.1.1.1',16211)]),'count_17':mk([(f'11.1.1.{i}',16211)for i in range(1,18)]),'port_mainnet':mk([('1.1.1.1',16111)]),'port_tn14':mk([('1.1.1.1',16811)]),'port_rpc':mk([('1.1.1.1',16210)]),'port_zero':mk([('1.1.1.1',0)])}
 # Globally unreachable / reserved ranges chosen as endpoint fixtures.
 # No DNS or socket operations occur, and no IP is ever contacted.
 denied_prefixes=['0.0.0.0/8','10.0.0.0/8','100.64.0.0/10','127.0.0.0/8','169.254.0.0/16','172.16.0.0/12','192.0.0.0/24','192.0.2.0/24','192.88.99.0/24','192.168.0.0/16','198.18.0.0/15','198.51.100.0/24','203.0.113.0/24','224.0.0.0/4','240.0.0.0/4']
 denied=[]
 for pre in denied_prefixes:
  n=ipaddress.IPv4Network(pre);denied+=list(map(str,[n.network_address,n.broadcast_address]))
 deny_ips={i:mk([(i,16211)])for i in sorted(set(denied))}
 method_bad={name:envelope(n)for name,n in fields if n!=48}
 method_bad.update({'wrong_route':envelope(48,72),'missing_route':envelope(48,0),'response_route':envelope(48,0,71),'both_route':envelope(48,71,71),'wrong_payload':envelope(48,71,0,b'\x08\x01'),'unknown_field':proof+b'\xc0\x0c\x01','extra_byte':proof+b'\x00','duplicate_method':proof+proof,'reversed_equal_wire':proof[3:]+proof[:3],'noncanonical_varint':bytes([0x82,0x83,0x00])+proof[2:],'empty':b'','grpc_prefix':b'\0\0\0\0'+bytes([len(proof)])+proof})
 prefix=lambda n,a:'priv fn '+n+'()->Vec<u8>{'+str(list(a))+'}\n'
 text='// Independent Python struct + pinned protobuf compiler fixtures. No DNS/transport.\nnamespace kaspa.public_policy_regression\n'
 for key,v in [('allow_valid',ok),('allow_alt',alt),('allow_max16',max16),('proof_request',proof)]:
  text+=prefix(key,v)
  if key.startswith('allow_'): text+=prefix(key+'_pin',sha(v))
 text+='priv fn allow_bad()->Vec<Vec<u8>>{['+','.join(str(list(a))for a in allow_bad.values())+']}\n'
 text+='priv fn denied_ip_entries()->Vec<Vec<u8>>{['+','.join(str(list(a))for a in deny_ips.values())+']}\n'
 text+='priv fn denied_ip_names()->Vec<str>{['+','.join(json.dumps(s)for s in deny_ips)+']}\n'
 text+='priv fn wrong_requests()->Vec<Vec<u8>>{['+','.join(str(list(a))for a in method_bad.values())+']}\n'
 rec={'pinned_upstream':'2607c4629fe3eddad4e957247c6955358fc96e04','messages_proto_sha256':sha(b).hex(),'params_sha256':sha(params).hex(),'network_sha256':sha(network).hex(),'tn10_seeds':re.findall(r'"([^"]+)"',tn10),'tn10_p2p_port':16211,'canonical_request':proof.hex(),'allowlist_format':'KBTPAL01 u16le count, IPv4 4 bytes, u16le port','allowlist_positive':{'allow_valid':sha(ok).hex(),'allow_alt':sha(alt).hex(),'allow_max16':sha(max16).hex()},'allowlist_bad':{n:sha(a).hex()for n,a in allow_bad.items()},'denied_endpoint_prefix_edges':list(deny_ips),'method_denials':{n:a.hex()for n,a in method_bad.items()},'network_contacted':False}
 fn=H/'fixture_tests.blood';rf=H/'fixture-receipt.json';js=json.dumps(rec,indent=2,sort_keys=True)+'\n'
 if fn.exists() and not write:assert fn.read_text()==text and rf.read_text()==js
 else:fn.write_text(text);rf.write_text(js)
 print('pinned protobuf oracle:',proof.hex(),';',len(allow_bad),'malformed allowlists,',len(deny_ips),'denied prefix endpoints,',len(method_bad),'request denials')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('--protoc',required=True);p.add_argument('--write',action='store_true');x=p.parse_args();main(x.source,x.protoc,x.write)
