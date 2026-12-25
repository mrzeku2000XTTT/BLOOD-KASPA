"""Generate independent fixtures with protoc using a local pinned Rusty Kaspa source tree."""
import argparse, hashlib, os, shutil, subprocess, tempfile
from pathlib import Path
P = argparse.ArgumentParser()
P.add_argument('--rusty-kaspa',type=Path,required=True)
P.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'))
P.add_argument('--blood',default='blood')
P.add_argument('--native',action='store_true')
args=P.parse_args()
root=args.rusty_kaspa.resolve()
pins={'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4','protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3','protocol/p2p/src/convert/net_address.rs':'0768b7f1ee77103b10ff1245cf0443f675fa6347814a41b714f911a58bc0b87c','protocol/p2p/src/convert/messages.rs':'30415f7c2d6fec2a4b50e0edeb9169cd20df80507ed8bae4deaf43467439dec5','protocol/flows/src/v10/address.rs':'fe984c91312bdb99b9b590bbb552e8fe71d901291143418206d108f73cbec1e1'}
for name,digest in pins.items():
    if hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest: raise SystemExit(f'upstream mismatch: {name}')
def protoc(cmd,data):
    return subprocess.run([args.protoc,'--'+cmd+'=protowire.AddressesMessage','p2p.proto'],input=data,cwd=root/'protocol/p2p/proto',capture_output=True)
def wire(rows):
    def addr(ip,port,ts):
        # Octal C escapes for every byte in textproto bytes fields.
        lit=''.join('\\%03o'%n for n in ip)
        return f'addressList {{ timestamp:{ts} ip:"{lit}" port:{port} }}'
    r=protoc('encode','\n'.join(addr(*row) for row in rows).encode()); r.check_returncode();return r.stdout
def arr(b): return '['+','.join(map(str,b))+']'
lines=['namespace kaspa.address_wire\n']
count=0
def case(name,body):
    global count
    lines.append(f'test "{name}" {{\n{body}\n}}\n');count+=1
def accepted(name,rows,data=None):
    buf=wire(rows) if data is None else data
    protoc('decode',buf).check_returncode()
    norm=wire([(ip,p,0) for ip,p,t in rows])
    body=f'    let input: Vec<u8> = {arr(buf)}\n    let .Some(got) = decode_addresses(input) else {{ assert false; return }}\n    assert got.len() == {len(rows)}\n'
    for i,(ip,p,t) in enumerate(rows):
        body+=f'    let ip{i}: Vec<u8> = {arr(ip)}\n    assert got[{i}].ip == ip{i}\n    assert got[{i}].port == {p}\n'
    body+=f'    let .Some(raw) = encode_addresses(got) else {{ assert false; return }}\n    let want: Vec<u8> = {arr(norm)}\n    assert raw == want'
    case(name,body)
v4=bytes.fromhex('6a0a8af0') # exact upstream Rust test fixture
v6=bytes.fromhex('20010db885a3000000008a2e03707334')
accepted('empty_list',[])
accepted('upstream_ipv4_ipv6_duplicate',[(v4,123,0),(v6,456,0),(v4,123,0)])
for i,p in enumerate([0,1,127,128,16383,16384,65535]):
    for j,ip in enumerate([v4,v6]):
        accepted(f'port_width_{i}_{j}',[(ip,p,0)])
for i,t in enumerate([1,127,128,2**63-1,-2**63,-1]):
    accepted(f'legacy_timestamp_{i}',[(v6,65535,t)])
accepted('port_before_ip',[(v4,123,0)],bytes.fromhex('0a08207b1a04')+v4)
accepted('explicit_zero_port',[(v4,0,0)],bytes.fromhex('0a081a04')+v4+bytes.fromhex('2000'))
def reject(name,b):
    case(name,f'    let raw: Vec<u8> = {arr(b)}\n    assert decode_addresses(raw).is_none()')
for n in [0,1,3,5,15,17]:
    b=wire([(bytes(n),42,0)]);protoc('decode',b).check_returncode();reject(f'invalid_domain_ip_{n}',b)
for p in [65536,2**32-1]:
    b=wire([(v4,p,0)]);protoc('decode',b).check_returncode();reject(f'invalid_domain_port_{p}',b)
for i,b in enumerate([bytes.fromhex('0a'),bytes.fromhex('0a031a0455'),bytes.fromhex('0a03208080'),bytes.fromhex('00'),bytes.fromhex('0a021a80')]):
    if protoc('decode',b).returncode==0: raise RuntimeError('expected malformed protobuf')
    reject(f'malformed_wire_{i}',b)
for i,b in enumerate([bytes.fromhex('0a0a1a04')+v4+bytes.fromhex('20012002'),bytes.fromhex('0a091a04')+v4+bytes.fromhex('208100'),bytes.fromhex('0a081a04')+v4+bytes.fromhex('2801')]):
    protoc('decode',b).check_returncode();reject(f'valid_protobuf_outside_profile_{i}',b)
with tempfile.TemporaryDirectory(prefix='blood-peer-addresses-') as name:
    td=Path(name)
    for p in Path(__file__).resolve().parent.glob('*.blood'):shutil.copy(p,td/p.name)
    (td/'oracle_tests.blood').write_text('\n'.join(lines))
    print(f'protoc oracle: {count} generated tests',flush=True)
    for cmd in [['check'],['lint'],['test','--engine','vm']]+([['test','--engine','native']] if args.native else []):
        subprocess.run([args.blood,'--db',str(td/'db')]+cmd,cwd=td,env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1'),check=True)
