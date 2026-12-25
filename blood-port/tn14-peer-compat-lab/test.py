#!/usr/bin/env python3
"""Compare the Blood wire gate with pinned protoc frames and the actual Rust
network/version branch bodies. No live peers or network access are used."""
import argparse,hashlib,json,os,pathlib,re,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
PIN='e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff'
SOURCES={'protocol/flows/src/flow_context.rs':'0f67fff7693e64b1543ed49a71c4dc0a19423a7be0613d0d5402017143c9cc8b','protocol/p2p/proto/p2p.proto':'eacba20db133db5fa9aabb2037d604b54c874fa68c210c8b8868dd3e69eae2fb','protocol/p2p/proto/messages.proto':'22b10b6ff053115227c074e54b6252206d1f14b2d588e80fdeaa17d2099adf5c','consensus/core/src/network.rs':'15b73f66d3c0eb29b0a7eb94839cf9179b159c71a7ad767cffa6b635cb88612e'}
p=argparse.ArgumentParser();p.add_argument('upstream',type=Path);a=p.parse_args()
blood=os.environ.get('BLOOD','blood');rustc=os.environ.get('RUSTC','rustc')
protoc=os.environ.get('PROTOC') or shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13')
if not protoc or not __debug__:raise SystemExit('protoc and Python assertions required')
up=a.upstream.resolve()
for rel,want in SOURCES.items():
    if hashlib.sha256((up/rel).read_bytes()).hexdigest()!=want: raise SystemExit(f'upstream source hash mismatch: {rel}')
print(f'Four official sources verified at {PIN}',flush=True)
version=subprocess.check_output([blood,'--version'],text=True).strip()
assert re.search(r'\b0\.0\.22\b',version),version
def exact(src,pattern):
    matched=re.findall(pattern,src,re.S)
    assert len(matched)==1,(pattern,len(matched))
    return matched[0]
src=(up/'protocol/flows/src/flow_context.rs').read_text()
constant=exact(src,r'(const PROTOCOL_VERSION: u32 = [0-9]+;)')
gate=exact(src,r'(if peer_version\.network != network_name \{.*?\n        \})')
versions=exact(src,r'(let \(flows, applied_protocol_version\) = match peer_protocol_version \{.*?\n        \};)')
with tempfile.TemporaryDirectory(prefix='blood-tn14-peer-') as name:
    d=Path(name)
    # Rust test doubles stand in only for flow-registration side effects. The
    # upstream rejection expression, threshold and match arms compile verbatim.
    pre='''#![allow(dead_code)]
use std::io::{self,BufRead};
#[derive(Clone)] struct Ctx;
#[derive(Debug)] enum ProtocolError{WrongNetwork(String,String),VersionMismatch(u32,u32)}
struct Peer{network:String,protocol_version:u32}
'''
    regs='\n'.join(f'mod v{v}'+'{pub fn register(_:super::Ctx,_:u8){}}' for v in [10,11,12])
    func='impl Ctx { fn review(&self,peer_version:Peer,network_name:String,router:u8)->Result<u32,ProtocolError>{\n'
    body=gate+'\nlet peer_protocol_version=peer_version.protocol_version;\n'+versions+'\nlet _=flows;Ok(applied_protocol_version) }}'
    entry='''
fn main(){
 for line in io::stdin().lock().lines(){let s=line.unwrap(); let (name,ver)=s.split_once(' ').unwrap();
 match Ctx.review(Peer{network:name.into(),protocol_version:ver.parse().unwrap()},"kaspa-testnet-14".into(),0){
 Ok(v)=>println!("VersionSelected({v})"),Err(ProtocolError::WrongNetwork(_, _))=>println!("WrongNetwork"),
 Err(ProtocolError::VersionMismatch(_, _))=>println!("UnsupportedVersion")}}
}'''
    (d/'oracle.rs').write_text('\n'.join([pre,constant,regs,func,body,entry]))
    subprocess.run([rustc,'--edition=2021',d/'oracle.rs','-o',d/'oracle'],check=True)
    networks=['kaspa-testnet-14','kaspa-testnet-10','testnet-14','kaspa-testnet-014','KASPA-testnet-14','kaspa-mainnet']
    offers=[0,1,9,10,11,12,13,255,65535,4294967295]
    cases=[(n,v) for n in networks for v in offers]
    out=subprocess.check_output([d/'oracle'],input=''.join(f'{n} {v}\n'for n,v in cases),text=True).splitlines()
    schema=up/'protocol/p2p/proto';enc=[protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto']
    def packet(s):return list(subprocess.check_output(enc,input=s.encode('ascii')))
    def pkt(n,v,uid="abcdefghijklmnop"):return packet(f'version {{ network:"{n}" protocolVersion:{v} id:"{uid}" }}')
    (d/'app').mkdir();(d/'peer-handshake').mkdir()
    for f in ['package.blood','wire.blood','policy.blood','exchange.blood']:
        shutil.copyfile(H.parent/'peer-handshake'/f,d/'peer-handshake'/f)
    for f in ['package.blood','version_gate.blood']:shutil.copyfile(H/f,d/'app'/f)
    (d/'workspace.blood').write_text('Workspace{members:["peer-handshake","app"]}\n')
    code=['namespace kaspa.tn14_peer_compat','priv fn local_id()->Vec<u8>{[49,50,51,52,53,54,55,56,57,48,65,66,67,68,69,70]}']
    for i,((n,v),r) in enumerate(zip(cases,out,strict=True)):
        frame=pkt(n,v)
        code.extend([f'test "upstream network-version decision {i} {n} {v}" {{',f' let wire:Vec<u8>={frame}',
          f' assert review_tn14(wire,local_id(),[127,0,0,1],[],true) is .{r}',
          ' let .Some(.Version(ver))=kaspa.peerhandshake.decode_message(wire) else{assert false;return}',
          ' let .Some(back)=kaspa.peerhandshake.encode_version(ver) else{assert false;return}',
          ' assert back==wire','}'])
    # Compare both independent profiles on identical Version bytes. Version
    # offer is not a network selector; Testnet 10 does not silently gain v12.
    for i,(n,v,result) in enumerate([('kaspa-testnet-10',12,'.Accepted(11)'),('kaspa-testnet-14',12,'.WrongNetwork')]):
        code.extend([f'test "existing stable TN10 policy on version bytes {i}" {{',
          f' let .Some(.Version(ver))=kaspa.peerhandshake.decode_message({pkt(n,v)}) else{{assert false;return}}',
          f' assert kaspa.peerhandshake.gate(ver,local_id(),[127,0,0,1],[]) is {result}','}'])
    valid=pkt(networks[0],12);wrong=pkt(networks[1],9);ident=list(b'abcdefghijklmnop')
    key=f'kaspa.peerhandshake.PeerKey{{identity:{ident},connection_ip:[127,0,0,1]}}'
    tests=[
       (f'{wrong},{ident},[127,0,0,1],[{key}],false','.DuplicatePeer'),
       (f'{wrong},{ident},[127,0,0,1],[],false','.SelfConnection'),
       (f'{wrong},local_id(),[127,0,0,1],[],false','.WrongNetwork'),
       (f'{pkt(networks[0],9)},local_id(),[127,0,0,1],[],false','.UserAgentRefused'),
       (f'{valid},local_id(),[127,0,0,1],[],false','.UserAgentRefused'),
       (f'{valid},local_id(),[127,0,0,2],[{key}],true','.VersionSelected(12)'),
       (f'{valid},[],[127,0,0,1],[],true','.BadLocalContext'),
       (f'{valid},local_id(),[],[],true','.BadLocalContext'),
       (f'{packet("ready {}")},local_id(),[127,0,0,1],[],true','.NotVersion'),
       (f'{packet("verack {}")},local_id(),[127,0,0,1],[],true','.NotVersion'),
       ('[],local_id(),[127,0,0,1],[],true','.InvalidEnvelope')]
    for i,(params,result) in enumerate(tests):
        code.extend([f'test "policy ordering or envelope boundary {i}" {{',f'assert review_tn14({params}) is {result}','}'])
    (d/'app/generated_tests.blood').write_text('\n'.join(code)+'\n')
    env={**os.environ,'BLOOD_OFFLINE':'1','BLOOD_PKG_CACHE':str(d/'cache'),'BLOOD_TOOLCHAIN_AUTO':'0','BLOOD_NO_VERDICT_CACHE':'1'}
    for argv in [['check','app'],['lint','app'],['test','app','--engine','vm'],['test','app','--engine','native','--release']]:
        subprocess.run([blood,*argv],cwd=d,env=env,check=True)
    print(json.dumps(dict(reference=PIN,sourceSha256=SOURCES,upstreamDecisionComparisons=len(cases),
        localBoundaryCases=len(tests)+2,casesPerEngine=len(cases)+len(tests)+2,publicPeerContact=False),indent=2))
