#!/usr/bin/env python3
"""Exact native loopback dual-role genesis service and independent peer queries."""
import argparse,hashlib,importlib.util,json,os,re,selectors,shutil,struct,subprocess,sys,tempfile,time,uuid
from pathlib import Path
D=Path(__file__).resolve().parent
P=D.parent;ROOT=P.parent;PRE=P/'node-p2p-rpc-checkpoint-loopback';SERVER=P/'node-p2p-genesis-server';PARITY=P/'node-rpc-genesis-parity';REF=P/'peer-rust-reference-loopback'
sys.dont_write_bytecode=True
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def provenance(write):
    files=[PRE/'verify_combined.py',PRE/'FIXTURES.json',PRE/'VERIFICATION.json',PRE/'PACKAGE-SHA256.txt',SERVER/'verify_server.py',SERVER/'app/protocol.blood',SERVER/'app/entry.blood',SERVER/'FIXTURES.json',SERVER/'VERIFICATION.json',SERVER/'PACKAGE-SHA256.txt',PARITY/'app/parity.blood',PARITY/'FIXTURES.json',PARITY/'PACKAGE-SHA256.txt',ROOT/'rpc/grpc/core/proto/rpc.proto',ROOT/'rpc/grpc/core/proto/messages.proto',ROOT/'rpc/service/src/converter/protocol.rs',ROOT/'rpc/service/src/service.rs',ROOT/'utils/src/networking.rs',ROOT/'protocol/p2p/src/core/peer.rs',ROOT/'protocol/flows/src/flow_context.rs',ROOT/'protocol/flows/src/v10/ping.rs',ROOT/'protocol/flows/src/v10/address.rs',ROOT/'core/src/time.rs',P/'peer-sync-checkpoint/session/session.blood',P/'peer-sync-checkpoint/session/disk.blood',P/'peer-grpc-transport/pkg/grpc/server.blood']
    txt=''.join(f'{sha(p)}  {os.path.relpath(p,D)}\n' for p in sorted(files));f=D/'SOURCE-SHA256.txt'
    if write:f.write_text(txt)
    else:assert f.read_text()==txt
    for loc in (PRE,SERVER,PARITY):
        for row in (loc/'PACKAGE-SHA256.txt').read_text().splitlines():
            digest,rel=row.split('  ');assert sha(loc/rel)==digest,(loc,rel)
    c=load('old_combined',PRE/'verify_combined.py');q,r,l,dv,cp,b,o=c.provenance()
    ps=load('old_p2p_server',SERVER/'verify_server.py');cp2,b2,o2=ps.source_verify()
    return c,q,r,l,dv,cp,b,o,ps,cp2,o2
def pack(protoc,typ,txt):
    return subprocess.check_output([protoc,f'-I{ROOT}/rpc/grpc/core/proto',f'--encode=protowire.{typ}','messages.proto'],input=txt.encode())
def vectors(sources,protoc):
    c,q,r,l,dv,cp,b,o,ps,cp2,o2=sources
    prev=c.fixtures(q,r,l,dv,cp,o,protoc);assert prev[2]==(PRE/'FIXTURES.json').read_text()
    pv,pm=ps.fixtures(cp2,o2,protoc);assert pm==(SERVER/'FIXTURES.json').read_text()
    m=json.loads(prev[2]);p=json.loads(pm)
    existing=[x for x in m['rpc'] if x['name']!='unadmitted_archived_block']
    query=pack(protoc,'KaspadRequest','id:99 getConnectedPeerInfoRequest {}');empty=pack(protoc,'KaspadResponse','id:99 getConnectedPeerInfoResponse {}')
    peer=pack(protoc,'KaspadResponse','id:99 getConnectedPeerInfoResponse {infos {id:"0b0b0b0b-0b0b-0b0b-0b0b-0b0b0b0b0b0b" address:"127.0.0.1:12345" lastPingDuration:3 timeOffset:10 userAgent:"/unit/" advertisedProtocolVersion:11 timeConnected:8}}')
    ls=['// Independent protoc fixtures; no runtime use of captured bytes by server.','namespace kaspa.dual_node','struct Pair {request:Vec<u8>,response:Vec<u8>}']
    def f(name,val):ls.append(f'priv fn {name}()->Vec<u8> {{ {list(val)} }}')
    def pairs(name,items):ls.append('priv fn '+name+'()->Vec<Pair> { ['+', '.join('Pair {request:'+str(list(bytes.fromhex(x['request'])))+',response:'+str(list(bytes.fromhex(x['response'])))+'}' for x in items)+'] }')
    pairs('p2p_pairs',p['pairs']);pairs('rpc_pairs',existing)
    for name,raw in [('peer_request',query),('peer_empty',empty),('peer_active',peer),('genesis_id',bytes.fromhex(m['genesis'])),('rpc_denied',bytes.fromhex(m['denied'])),('peer_forbidden',bytes.fromhex(p['forbidden']))]:f(name,raw)
    out=dict(scope='new dual service genesis-derived shared authority, live peer roster exact proto field1016/1017',genesis=m['genesis'],p2p=p['pairs'],rpc=existing,peer_query=query.hex(),peer_empty=empty.hex(),peer_unit=peer.hex(),rpc_denied=m['denied'],peer_forbidden=p['forbidden'])
    return '\n'.join(ls)+'\n',json.dumps(out,indent=2)+'\n'
def stage(root,sources):
    c,q,r,l,dv,cp,b,o,*_=sources
    c.stage(root,q,l,dv,cp,b)
    target=root/'pkg/grpc/server.blood';assert target.read_bytes()==(P/'peer-grpc-transport/pkg/grpc/server.blood').read_bytes()
    target.write_bytes(target.read_bytes()+b'\n'+(D/'grpc-handler-accessors.blood').read_bytes())
    shutil.rmtree(root/'combined')
    p=root/'peer_server';p.mkdir();shutil.copyfile(SERVER/'app/protocol.blood',p/'protocol.blood')
    (p/'package.blood').write_text('''Package { name:"kaspa_node_p2p_genesis_server", src:".", caps:[], deps:[Dep {name:"kaspa_peer_handshake"},Dep {name:"kaspa_p2p_keepalive"},Dep {name:"kaspa_peer_message_stream"},Dep {name:"kaspa_peer_sync_messages"},Dep {name:"kaspa_peer_header_transport"},Dep {name:"kaspa_peer_block_body_transport"},Dep {name:"kaspa_genesis_bootstrap"},Dep {name:"kaspa_header_parser"},Dep {name:"kaspa_coinbase_reward"}] }\n''')
    ws=root/'workspace.blood';members=json.loads(ws.read_text().split('members: ',1)[1].split(', toolchain:',1)[0]);members.remove('combined')
    # Dependency can already be staged by parity path; verify exact source.
    if 'peersync' not in members:
        k=root/'peersync';k.mkdir();members.append('peersync')
        for n in ('package.blood','payload.blood'):shutil.copyfile(P/'peer-sync-messages'/n,k/n)
    else:assert (root/'peersync/payload.blood').read_bytes()==(P/'peer-sync-messages/payload.blood').read_bytes()
    shutil.copytree(D/'app',root/'dual',ignore=shutil.ignore_patterns('.blood','__pycache__'))
    ws.write_text('Workspace { members: '+json.dumps(sorted(set(members+['peer_server','dual'])))+', toolchain: "0.0.22" }\n')
def negative_audit(root,cmd,env):
    # Independently compiled external package, never executes. Each attempted
    # access must fail for explicitly private authority field/helper, not
    # merely general type/capability errors.
    folder=root/'external_audit';folder.mkdir()
    (folder/'package.blood').write_text('Package { name:"kaspa_external_authority_audit", src:".", caps:[], deps:[Dep {name:"kaspa_peer_sync_checkpoint"},Dep {name:"kaspa_node_p2p_genesis_server"},Dep {name:"kaspa_node_rpc_genesis_parity"},Dep {name:"kaspa_node_grpc_readonly_loopback"},Dep {name:"kaspa_header_parser"}] }\n')
    ws=root/'workspace.blood';original=ws.read_text();members=json.loads(original.split('members: ',1)[1].split(', toolchain:',1)[0]);ws.write_text('Workspace { members: '+json.dumps(members+['external_audit'])+', toolchain: "0.0.22" }\n')
    attempts=[('checkpoint_private_field','pub fn attempt(s:kaspa.checkpoint.Session)->Vec<u8> {s.capture.locator.clone()}','capture'),
              ('checkpoint_private_extract','pub fn attempt()->Option<Vec<u8>> {kaspa.checkpoint.raw_genesis_header([])}','raw_genesis_header'),
              ('p2p_private_projection','pub fn attempt(h:kaspa.header.Header)->Option<Vec<u8>> {kaspa.peer_server.header_wire(h)}','header_wire'),
              ('rpc_private_wrap','pub fn attempt()->kaspa.rpc_lab.Reply {kaspa.rpc_parity.wrap(1,1034,[])}','wrap'),
              ('rpc_private_field','pub fn attempt(a:kaspa.rpc_parity.Adapter)->u64 {kaspa.rpc_lab.evidence_count(a.lab)}','lab')]
    rows=[]
    try:
        for name,code,symbol in attempts:
            (folder/'attack.blood').write_text('namespace kaspa.audit_external\n'+code+'\n')
            proc=subprocess.run(cmd+['check','external_audit'],cwd=root,env=env,capture_output=True,text=True,timeout=120)
            result=proc.stdout+proc.stderr
            assert proc.returncode!=0 and symbol in result and ('private' in result.lower() or 'not visible' in result.lower() or 'not exported' in result.lower() or 'sealed_field_read' in result.lower() or 'rejected unbound_name:' in result.lower()),(name,proc.returncode,result)
            rows.append(dict(name=name,returncode=proc.returncode,diagnostic=result.strip()[:2000],executed=False))
    finally:
        ws.write_text(original);shutil.rmtree(folder)
    return rows

def main():
    a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'));a.add_argument('--write-fixtures',action='store_true');a.add_argument('--check-only',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--reference-zip',type=Path);a.add_argument('--receipt',type=Path);x=a.parse_args()
    if x.native and not x.receipt:a.error('--native requires --receipt')
    s=provenance(x.write_fixtures);v=vectors(s,x.protoc)
    for n,y in zip(('app/vectors.blood','FIXTURES.json'),v):
        f=D/n
        if x.write_fixtures:f.write_text(y)
        else:assert f.read_text()==y
    print('Prior actual genesis/protoc independent exact P2P + RPC fixtures verified; peer roster independent schema',flush=True)
    env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(prefix='dual-verified-') as tmp:
        scratch=Path(tmp);root=scratch/'ws';root.mkdir();stage(root,s)
        cmd=[str(x.blood.resolve(strict=True)),'--db',str(scratch/'db')]
        tasks=[['check','dual'],['lint','dual']]
        if not x.check_only:tasks.append(['test','dual','--engine','vm'])
        if x.native:tasks.append(['test','dual','--engine','native'])
        results=[]
        for t in tasks:
            done=subprocess.run(cmd+t,cwd=root,env=env,check=False,timeout=480,capture_output=True,text=True)
            print(done.stdout+done.stderr,flush=True,end='');done.check_returncode();results.append(dict(command=t,rc=done.returncode,output=(done.stdout+done.stderr).strip()))
        if not x.native:return
        audit=negative_audit(root,cmd,env);print('Authority audit: external package denied all five bypass attempts',flush=True)
        # Build with prior captured fixture arrays only for the test client.
        # Server creation always derives responses from configured genesis.
        binary=scratch/'native-dual'
        subprocess.run(cmd+['build','kaspa.dual_node.main','-o',str(binary)],cwd=root,env=env,check=True,timeout=480)
        daemon='-'
        if x.reference_zip:
            load('isolation',REF/'isolation.py');ref=load('pinned_ref',REF/'verify_mixed.py');daemon=str(scratch/'kaspad');ref.extract(x.reference_zip,Path(daemon))
        rec=scratch/'live.json';outer=os.readlink('/proc/self/ns/net')
        subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),str(binary),daemon,str(Path(x.protoc).resolve()),outer,str(rec)],env=env,check=True,timeout=150)
        data=json.loads(rec.read_text());data['compiler']=subprocess.check_output([cmd[0],'--version'],env=env,text=True).strip();data['unit_check_lint']=results;data['authority_negative_audit']=audit
        data['official_grpc_server_source_sha256']=sha(P/'peer-grpc-transport/pkg/grpc/server.blood');data['staged_accessor_patch_sha256']=sha(D/'grpc-handler-accessors.blood');data['staged_grpc_server_sha256']=sha(root/'pkg/grpc/server.blood')
        x.receipt.write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
