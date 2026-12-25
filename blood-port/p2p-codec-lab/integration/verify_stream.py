"""Check the codec with actual BLOOD-KASPA peer-message-stream on disk, without any transport or live peers."""
from pathlib import Path
import argparse, hashlib, os, shutil, struct, subprocess, tempfile
p=argparse.ArgumentParser()
p.add_argument('--blood-repo',type=Path,required=True)
p.add_argument('--rusty-kaspa',type=Path,required=True)
p.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'))
p.add_argument('--blood',default='blood')
p.add_argument('--native',action='store_true')
args=p.parse_args()
home=Path(__file__).resolve().parent.parent
src=args.blood_repo.resolve()/'blood-port/peer-message-stream'
proto=args.rusty_kaspa.resolve()/'protocol/p2p/proto'
assert hashlib.sha256((proto/'messages.proto').read_bytes()).hexdigest()=='d75d4b0f4b3eb62412cca70aad33226e6d75a3cc5bb501bd3eca303a12a34eb3'
assert hashlib.sha256((proto/'p2p.proto').read_bytes()).hexdigest()=='6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4'
msg='addresses { addressList { ip:"ABCD" port:16384 } } response_id:42'
raw=subprocess.check_output([args.protoc,'--encode=protowire.KaspadMessage','messages.proto'],input=msg.encode(),cwd=proto)
frame=b'\x00'+struct.pack('>I',len(raw))+raw
with tempfile.TemporaryDirectory(prefix='blood-addr-route-') as name:
    td=Path(name)
    for f in src.rglob('*.blood'):
        if not f.name.endswith('_tests.blood'):
            dest=td/f.relative_to(src);dest.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(f,dest)
    ws=td/'workspace.blood'
    ws.write_text(ws.read_text().replace('members: [','members: ["addr",'))
    part=td/'addr';part.mkdir()
    (part/'package.blood').write_text((home/'package.blood').read_text().replace('caps: []','caps: []\n    deps: [Dep {name:"kaspa_peer_message_stream",source:.Path {path:"../stream"}}]'))
    shutil.copyfile(home/'addresses.blood',part/'addresses.blood')
    code = """namespace kaspa.address_wire
test "real upstream frame into existing BLOOD-KASPA stream and new address decoder" {
    let framed: Vec<u8> = FRAME
    let .Some(d) = kaspa.peerstream.new_decoder(512) else { assert false; return }
    let .NeedMore(a,b) = kaspa.peerstream.feed(mut d,framed[0..3]) else { assert false; return }
    assert a==3 && b==5
    let .Event(n,event) = kaspa.peerstream.feed(mut d,framed[3..framed.len()]) else { assert false; return }
    assert n==framed.len()-3
    let .Routed {route:r,envelope:msg} = event else { assert false; return }
    assert r == .ResponseId(42)
    assert msg.payload_field==1 && msg.response_id==42 && msg.request_id==0
    let .Some(peers)=decode_addresses(msg.payload) else {assert false; return}
    assert peers.len()==1
    let ip: Vec<u8>=[65,66,67,68]
    assert peers[0].ip==ip && peers[0].port==16384
    let .Some(inner)=encode_addresses(peers) else {assert false; return}
    assert inner==msg.payload
}"""
    code=code.replace('FRAME',str(list(frame))).replace('assert r == .ResponseId(42)','let .ResponseId(id) = r else { assert false; return }\n    assert id==42')
    (part/'integration_tests.blood').write_text(code)
    tests=[['check','.'],['test','.', '--engine','vm']]
    if args.native:tests+= [['test','.', '--engine','native']]
    for cmd in tests:subprocess.run([args.blood,'--db',str(td/'db')]+cmd,env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1'),cwd=td,check=True)
