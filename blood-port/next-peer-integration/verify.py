"""Run the offline session/route integration using the existing peer components."""
import argparse, hashlib, os, shutil, subprocess, tempfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--upstream',type=Path,required=True,help='local pinned Rusty Kaspa v2.3.0 checkout')
p.add_argument('--blood',default='blood')
p.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'))
p.add_argument('--native',action='store_true')
a=p.parse_args()
home=Path(__file__).resolve().parent
sources=a.upstream.resolve()
pins={
'protocol/flows/src/v10/address.rs':'fe984c91312bdb99b9b590bbb552e8fe71d901291143418206d108f73cbec1e1',
'protocol/flows/src/v10/mod.rs':'ca52443ba063816e967015b4d4ff74faa51bcb7ad4041b9a1785846706dbd403',
'protocol/p2p/proto/messages.proto':'d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3',
'protocol/p2p/proto/p2p.proto':'6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4',
}
for rel,sha in pins.items():
    if hashlib.sha256((sources/rel).read_bytes()).hexdigest()!=sha:
        raise SystemExit(f'upstream pin mismatch: {rel}')
if not a.protoc: raise SystemExit('requires local protoc')
def frame(proto):
    blob=subprocess.check_output([a.protoc,'--encode=protowire.KaspadMessage','messages.proto'],input=proto.encode(),cwd=sources/'protocol/p2p/proto')
    return bytes([0])+len(blob).to_bytes(4,'big')+blob
def addr(ip,port):
    octets=''.join('\\%03o'%b for b in ip)
    return f'addressList {{ ip:"{octets}" port:{port} }}'
v4=addr([192,0,2,19],16211)
v6=addr(bytes.fromhex('20010db8000000000000000000000002'),1)
pair='addresses {'+v4+v6+'}'
vectors=dict(PAIR=pair,REQUEST='requestAddresses {}',EMPTY='addresses {}',PING='ping {nonce:42}',OTHER=pair+' response_id:42',BADIP='addresses {'+v4+addr([1,2,3],10)+'}',BADID='addresses {} request_id:8',REJECT='reject {}')
with tempfile.TemporaryDirectory(prefix='blood-peer-discovery-') as d:
    td=Path(d)
    base=home.parent/'peer-message-stream'
    for f in base.rglob('*.blood'):
        if not f.name.endswith('_tests.blood'):
            dst=td/f.relative_to(base);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,dst)
    ads=td/'addresses';ads.mkdir()
    for n in ['package.blood','addresses.blood']:shutil.copyfile(home.parent/'p2p-codec-lab'/n,ads/n)
    dst=td/'discovery';dst.mkdir()
    for n in ['package.blood','receiver.blood']:shutil.copyfile(home/n,dst/n)
    w=td/'workspace.blood';w.write_text(w.read_text().replace('members: [','members: ["discovery","addresses",'))
    tests=(home/'tests.blood.in').read_text()
    for k,v in vectors.items():
        data=frame(v);tests=tests.replace('@'+k+'@',str(list(data)))
        print(f'{k}: {len(data)} bytes',flush=True)
    (dst/'integration_tests.blood').write_text(tests)
    cmds=[['check','.'],['test','.','--engine','vm']]
    if a.native:cmds.append(['test','.','--engine','native'])
    for cmd in cmds:
        subprocess.run([a.blood,'--db',str(td/'db')]+cmd,cwd=td,env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1'),check=True)
