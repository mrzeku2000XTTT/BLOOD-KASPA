#!/usr/bin/env python3
"""Pinned public exact RPC vectors, differential envelope mutants and
fixed read-only methods. No wallet address request or network writes."""
from pathlib import Path
import json,hashlib,sys,re
P=Path(__file__).resolve().parent;B=P.parent;ROOT=B.parent
def sha(b):return hashlib.sha256(b).hexdigest()
def save(name,text):
    p=P/name
    if '--check' in sys.argv:assert p.read_text()==text,name
    else:p.write_text(text)
def he(s):return bytes.fromhex(s)
def arr(b):return '['+','.join(map(str,b))+']'
def var(n):
    b=[]
    while n>=128:b.append(n&127|128);n>>=7
    b.append(n);return bytes(b)
def read(b,p):
    n=0
    for i in range(10):
        x=b[p];p+=1;n|=(x&127)<<(i*7)
        if x<128:return n,p
    raise ValueError()
def env(id,f,b):return var(101*8)+var(id)+var(f*8+2)+var(len(b))+b
def nested(w):
    k,p=read(w,0);assert k==808
    n,p=read(w,p);f,p=read(w,p);length,p=read(w,p);assert f&7==2 and len(w)-p==length
    return n,f>>3,w[p:]
path=B/'node-genesis-dual-service/FIXTURES.json';source=path.read_bytes();m=json.loads(source)
map_names=['network','info','server_info','sync_status','count','sink','dag_info'];kinds=['Network','Info','ServerInfo','Sync','Count','Sink','Dag','Peers']
d={x['name']:x for x in m['rpc']}
req=[he(d[n]['request'])for n in map_names]+[he(m['peer_query'])]
res=[he(d[n]['response'])for n in map_names]+[he(m['peer_empty'])]
active=he(m['peer_unit'])
for i,(q,r)in enumerate(zip(req,res)):
    a,b,c=nested(q);x,y,z=nested(r);assert a==x and b+1==y and c==b''
assert nested(active)[:2]==nested(res[-1])[:2]
tests=['namespace kaspa.wallet_rpc']
tests.append('priv fn original()->Vec<Vec<u8>>{['+','.join(arr(x)for x in res)+']}')
tests.append('test "all eight exact pinned read-only request byte vectors" {\n    '+'\n    '.join(f'assert request(.{k})=={arr(v)}'for k,v in zip(kinds,req))+'\n}')
tests.append(f'''test "exact prior inactive and active peer unit observations, always no balance" {{
    let r=original();let .Ok(s)=observe(r) else{{assert false;return}}
    assert observed_peers(s)==0 && observed_daa(s)==0 && !has_current_balance(s)
    r[7]={arr(active)}
    let .Ok(a)=observe(r) else{{assert false;return}}
    assert observed_peers(a)==1 && !has_current_balance(a)
    assert valid_watch("kaspatest:qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqhqrxplya")
    assert !valid_watch("kaspa:qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqkx9awp4e")
    assert status_json(a,.Some("invalid")) is .Err(.InvalidAddress)
}}''')
bad=[]
def mut(i,b,e):bad.append((i,b,e))
mut(0,env(9,1002,nested(res[0])[2]),'WrongId')
mut(0,env(1,1004,b''),'WrongKind')
mut(0,res[0]+res[0],'Encoding');mut(0,res[0][:-1],'Encoding')
mut(0,env(1,1002,b'\xc2\x3e\x00'),'RpcError')
mut(0,env(1,1002,b'\x0a\x07mainnet'),'Inconsistent')
mut(1,env(2,1064,nested(res[1])[2]+b'\x20\x01'),'Inconsistent') # indexed true
mut(2,env(3,1093,nested(res[2])[2]+b'\x30\x01'),'Inconsistent') # synced true
mut(2,env(3,1093,nested(res[2])[2]+b'\x08\x01'),'UnsupportedServer')
mut(3,env(4,1095,b'\x08\x01'),'Inconsistent')
mut(3,env(4,1095,b'\x08\x02'),'Encoding')
mut(4,env(5,1034,b'\x08\x01'),'Inconsistent')
mut(5,env(6,1013,b'\x0a\x40'+b'0'*64),'Inconsistent')
mut(6,env(11,1036,nested(res[6])[2]+b'\x48\x01'),'Inconsistent')
mut(7,env(99,1017,b'\x0a\x00'),'Inconsistent')
mut(7,env(99,1017,nested(active)[2]*2),'Bounds')
mut(7,env(99,1017,nested(active)[2][:-1]),'Encoding')
tests.append('test "malformed response and fabricated sync/index or count refused" {\n    let r=original()\n'+'\n'.join(f'    r[{i}]={arr(b)};assert observe(r) is .Err(.{e});r[{i}]=original()[{i}].clone()'for i,b,e in bad)+'\n}')
tests.append('test "numeric only loopback ports, bounded response, exact address status" {\n    assert local_port("127.0.0.1").is_none() && local_port("80").is_none() && local_port("65536").is_none()\n    assert local_port("1024")==.Some(1024) && local_port("65535")==.Some(65535)\n    let r=original();r[0]=Vec.filled(4097,0u8);assert observe(r) is .Err(.Bounds)\n}')
refs={x:sha((ROOT/x).read_bytes())for x in ['rpc/grpc/core/proto/messages.proto','rpc/grpc/core/proto/rpc.proto','rpc/grpc/core/src/convert/message.rs','rpc/service/src/service.rs']}
save('fixtures.blood','\n\n'.join(tests)+'\n')
save('fixture-manifest.json',json.dumps(dict(reference_sha256=refs,prior_dual_fixture_sha256=sha(source),requests=[dict(kind=k,id=nested(q)[0],request=q.hex(),response=r.hex())for k,q,r in zip(kinds,req,res)],public_active_unit=active.hex(),malformed=[dict(index=i,response=b.hex(),reason=e)for i,b,e in bad]),indent=2)+'\n')
print('Exact eight public read-only request and response fixtures plus seventeen malformed controls verified')
