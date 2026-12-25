#!/usr/bin/env python3
"""Native persistent lifecycle + isolated dual-role integrated node verification."""
import argparse,hashlib,importlib.util,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;ROOT=P.parent;N=P/'tn10-native-node';DUAL=P/'node-genesis-dual-service';G=P/'peer-grpc-transport';REF=P/'peer-rust-reference-loopback'
sys.dont_write_bytecode=True
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def check_manifest(p,name):
    for line in (p/name).read_text().splitlines():
        h,x=line.split('  ');assert sha(p/x)==h,(p,x)
def provenance(write=False):
    files=[N/x for x in ('test.sh','entry.blood','node.blood','package.blood','tests.blood','generate.py','fixture-manifest.json','smoke.py','privacy-probe.blood.external-negative','privacy-forge.blood.external-negative','VERIFICATION.md')]
    files += [P/'tn10-node-startup'/x for x in ('startup.blood','package.blood','oracle.json','VERIFICATION.md')]
    files += [P/'tn10-node-checkpoint-query'/x for x in ('query.blood','recovery.blood','generate.py','fixture-manifest.json','PRIVACY-AUDIT.md','VERIFICATION.md')]
    files += [P/'tn10-local-predecessor-authority/source-receipt.json',P/'tn10-sync-progress-store/oracle.json',P/'tn10-window-acquisition/source-receipt.json',P/'tn10-transaction-evidence/checkpoints/manifest.json',P/'tn10-transaction-evidence/materialize.py']
    files += [DUAL/x for x in ('PACKAGE-SHA256.txt','SOURCE-SHA256.txt','VERIFICATION.json','AUTHORITY-REPIN-VERIFICATION.json','FIXTURES.json','verify_dual.py','verify_live.py','grpc-handler-accessors.blood')]
    files += [G/'GIT-BLOBS.txt',G/'SNAPSHOTS.sha256',G/'pkg/grpc/server.blood',P/'node-p2p-genesis-server/PACKAGE-SHA256.txt',P/'node-grpc-readonly-loopback/PACKAGE-SHA256.txt',P/'node-rpc-genesis-parity/PACKAGE-SHA256.txt',P/'peer-block-delivery-driver/PACKAGE-SHA256.txt',REF/'PROVENANCE.json',REF/'isolation.py',REF/'verify_mixed.py']
    lines=''.join(f'{sha(f)}  {os.path.relpath(f,D)}\n' for f in sorted(set(files)))
    dest=D/'SOURCE-SHA256.txt'
    if write:dest.write_text(lines)
    else:assert dest.read_text()==lines
    check_manifest(DUAL,'PACKAGE-SHA256.txt');check_manifest(DUAL,'SOURCE-SHA256.txt')
    prior=load('prior_dual',DUAL/'verify_dual.py');prior.provenance(False)
    print(len(set(files)),'integrated source pins, inherited exact dual and official gRPC source receipts verified',flush=True)

def write_package(path,name,deps,caps=(),entry=None,test_caps=None):
    rows=[f'name:"{name}"','src:"."','caps:['+','.join('.'+x for x in caps)+']']
    if entry:rows.append(f'entry:"{entry}"')
    if test_caps is not None:rows.append('test_caps:['+','.join('.'+x for x in test_caps)+']')
    ds=[]
    for n,cs in deps:
        ds.append('Dep {name:"'+n+'"'+(',caps:['+','.join('.'+x for x in cs)+']' if cs else '')+'}')
    rows.append('deps:['+','.join(ds)+']');path.write_text('Package {\n '+',\n '.join(rows)+'\n}\n')
def stage(root):
    # Exactly prior reviewed staging commands, no prior build/test/publish or
    # crash driver execution. Original package sources are never edited.
    script=(N/'test.sh').read_text();a=script.index('mkdir -p "$scratch/"');b=script.index('export BLOOD_OFFLINE=1',a)
    staged='#!/usr/bin/env bash\nset -euo pipefail\nhere="$1"\nscratch="$2"\n'+script[a:b]
    subprocess.run(['bash','-c',staged,'stage-only',str(N),str(root)],check=True,timeout=180,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
    ws=root/'workspace.blood';members=json.loads(ws.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);
    def folder(n):d=root/n;d.mkdir();members.append(n);return d
    # Previous native query already stages the identical P2P protocol and
    # canonical tx/header/merkle/record namespaces, so do NOT duplicate them.
    assert (root/'genesis-protocol/protocol.blood').read_bytes()==(P/'node-p2p-genesis-server/app/protocol.blood').read_bytes()
    assert (root/'envelope/envelope.blood').read_bytes()==(P/'peer-message-stream/stream/envelope.blood').read_bytes()
    hp=folder('peer-handshake')
    for n in ('package.blood','policy.blood','wire.blood','exchange.blood'):
        original=P/'peer-handshake'/n;local=P/'peer-message-stream/deps/peer-handshake'/n
        assert original.read_bytes()==local.read_bytes(),n;shutil.copyfile(original,hp/n)
    # Pure previous delivery driver used only by read-only RPC genesis library.
    dl=folder('peer-delivery')
    for n in ('package.blood','driver.blood'):shutil.copyfile(P/'peer-block-delivery-driver/driver'/n,dl/n)
    dm=dl/'package.blood';ds=dm.read_text();assert ds.count('caps:[]')==1 and ds.count('Dep {name:"kaspa_peer_sync_checkpoint"}')==1
    dm.write_text(ds.replace('caps:[]','caps:[.Fs]').replace('Dep {name:"kaspa_peer_sync_checkpoint"}','Dep {name:"kaspa_peer_sync_checkpoint",caps:[.Fs]}'))
    rl=folder('rpc-lab');shutil.copyfile(P/'node-grpc-readonly-loopback/app/protocol.blood',rl/'protocol.blood')
    write_package(rl/'package.blood','kaspa_node_grpc_readonly_loopback',[(n,('Fs',) if n in ('kaspa_peer_block_delivery_driver','kaspa_peer_sync_checkpoint') else ()) for n in ('kaspa_peer_block_delivery_driver','kaspa_peer_sync_checkpoint','kaspa_peer_message_stream','kaspa_peer_block_body_transport','kaspa_block_admission_queue','kaspa_genesis_bootstrap','kaspa_header_parser','kaspa_txcodec')],caps=('Fs',))
    rp=folder('rpc-parity');shutil.copyfile(P/'node-rpc-genesis-parity/app/parity.blood',rp/'parity.blood')
    write_package(rp/'package.blood','kaspa_node_rpc_genesis_parity',[(n,('Fs',) if n in ('kaspa_node_grpc_readonly_loopback','kaspa_peer_sync_checkpoint') else ()) for n in ('kaspa_node_grpc_readonly_loopback','kaspa_peer_sync_checkpoint','kaspa_peer_message_stream','kaspa_peer_block_body_transport','kaspa_genesis_bootstrap','kaspa_pow','kaspa_coinbase_reward')],caps=('Fs',))
    # Official runtime verified exact by prior source provenance; append the
    # already tested two handler-only accessors, no changes to HTTP2/grpc.
    shutil.copytree(G/'pkg',root/'pkg',ignore=shutil.ignore_patterns('.blood','__pycache__'))
    shutil.copyfile(G/'LICENSE',root/'LICENSE')
    members+=['pkg/grpc','pkg/http','pkg/proto','pkg/schedule','pkg/tls','pkg/tls/io','pkg/verify']
    runtime=root/'pkg/grpc/server.blood';assert runtime.read_bytes()==(G/'pkg/grpc/server.blood').read_bytes()
    runtime.write_bytes(runtime.read_bytes()+b'\n'+(DUAL/'grpc-handler-accessors.blood').read_bytes())
    # Dual package stage source exactly except replacing standalone entry with
    # private handler that receives the persisted authenticated Anchor. No
    # standalone listener issuer remains in the integrated executable.
    dual=folder('dual')
    for n in ('state.blood','client.blood','state_tests.blood','vectors.blood'):shutil.copyfile(DUAL/'app'/n,dual/n)
    old=(DUAL/'app/entry.blood').read_text();assert old.count('pub fn main()->u8 needs {std.sys.Env}')==1
    old=old.split('pub fn main()->u8 needs {std.sys.Env}',1)[0]
    before='priv fn server(p:u32)->u8 needs {std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Process,std.sys.Stdio} fails {std.sys.IoError} {\n    let .Some(a)=initialize() else{return 1}\n'
    after='priv fn serve_bound(p:u32,a:Anchor)->u8 needs {std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Process,std.sys.Stdio} fails {std.sys.IoError} {\n'
    assert old.count(before)==1;(dual/'entry.blood').write_text(old.replace(before,after))
    shutil.copyfile(D/'app/lifecycle_bind.blood',dual/'lifecycle_bind.blood');shutil.copyfile(D/'app/lifecycle_tests.blood',dual/'lifecycle_tests.blood')
    transport=('Clock','Fs','Net','Process','Random','Scheduler')
    write_package(dual/'package.blood','kaspa_node_genesis_dual_service',[(n,transport) for n in ('grpc','http')]+[(n,('Fs',) if n in ('kaspa_node_rpc_genesis_parity','kaspa_node_grpc_readonly_loopback','kaspa_peer_sync_checkpoint') else ()) for n in ('kaspa_p2p_genesis_protocol','kaspa_node_rpc_genesis_parity','kaspa_node_grpc_readonly_loopback','kaspa_peer_handshake','kaspa_p2p_keepalive','kaspa_peer_message_stream','kaspa_peer_sync_checkpoint')]+[('kaspa_tn10_node_startup',('Fs',)),('kaspa_tn10_sync_progress_store',('Fs',))],caps=transport+('Stdio','Env'))
    # Preserve exact original native query/CLI except removing original main
    # provider. One explicit combined entry is now the package's main.
    native=root/'native-node';f=native/'entry.blood';original=f.read_text();assert original==(N/'entry.blood').read_text()
    main='pub fn main()->u8{provide {std.sys.Host}{run()}}'
    assert original.count(main)==1;f.write_text(original.replace(main,''))
    shutil.copyfile(D/'app/network_entry.blood',native/'network_entry.blood')
    f=native/'package.blood';old=f.read_text();assert old==(N/'package.blood').read_text()
    assert old.count('caps:[.Fs,.Env,.Stdio]')==1 and old.count('deps:[')==1
    f.write_text(old.replace('caps:[.Fs,.Env,.Stdio]','caps:[.Fs,.Env,.Stdio,.Net,.Clock,.Process,.Random,.Scheduler]').replace('deps:[','deps:[Dep{name:"kaspa_node_genesis_dual_service",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env]},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},',1))
    ws.write_text('Workspace { members: '+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')

def stage_manifest(root,write=False):
    files=sorted(x for x in root.rglob('*') if x.is_file() and (x.suffix=='.blood' or x.name=='LICENSE'))
    lines=''.join(f'{sha(x)}  {x.relative_to(root)}\n' for x in files);f=D/'STAGED-SHA256.txt'
    if write:f.write_text(lines)
    else:assert f.read_text()==lines
    print(len(files),'exact combined staged native source files/manifests verified',flush=True)

def external_denials(root,cmd,env):
    # Compiler-only external authority bypass checks. Never execute probes.
    d=root/'probe_integration';d.mkdir();ws=root/'workspace.blood';original=ws.read_text()
    members=json.loads(original.split('members: ',1)[1].split(', toolchain:',1)[0]);ws.write_text('Workspace { members: '+json.dumps(members+['probe_integration'])+', toolchain: "0.0.22" }\n')
    caps=('Clock','Fs','Net','Process','Random','Scheduler','Stdio','Env')
    write_package(d/'package.blood','kaspa_loopback_authority_probe',[('kaspa_node_genesis_dual_service',caps),('kaspa_tn10_node_startup',('Fs',)),('kaspa_tn10_sync_progress_store',('Fs',)),('kaspa_peer_sync_checkpoint',('Fs',))],caps=caps)
    probes=[('private_listener','pub fn attempt(a:kaspa.dual_node.Anchor)->u8 {kaspa.dual_node.serve_bound(11,a)}','unbound_name: kaspa.dual_node.serve_bound'),
            ('private_lifecycle_bind','pub fn attempt(h:kaspa.tn10_node_startup.Running,p:kaspa.tn10_node_startup.Paths,c:kaspa.tn10_node_startup.Config,ss:[kaspa.tn10_sync_progress.Source])->Option<kaspa.dual_node.Anchor> {kaspa.dual_node.bind_lifecycle(h,p,c,ss)}','unbound_name: kaspa.dual_node.bind_lifecycle'),
            ('sealed_persisted_checkpoint','pub fn attempt(a:kaspa.dual_node.Anchor)->Option<Vec<u8>> {kaspa.checkpoint.image(a.checkpoint)}','sealed_field_read: checkpoint')]
    out=[]
    try:
        for name,code,expected in probes:
            (d/'attempt.blood').write_text('namespace kaspa.integration_probe\n'+code+'\n')
            r=subprocess.run(cmd+['check','probe_integration'],cwd=root,env=env,capture_output=True,text=True,timeout=180);text=r.stdout+r.stderr
            assert r.returncode!=0 and expected in text,(name,text)
            out.append(dict(name=name,returncode=r.returncode,diagnostic=text.strip(),executed=False))
    finally:ws.write_text(original);shutil.rmtree(d)
    return out

def main():
    a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'));a.add_argument('--write-pins',action='store_true');a.add_argument('--check-only',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--reference-zip',type=Path);a.add_argument('--receipt',type=Path);x=a.parse_args()
    if x.native and (not x.reference_zip or not x.receipt):a.error('--native requires reference zip and receipt')
    provenance(x.write_pins)
    env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(prefix='tn10-native-loopback-') as tmp:
        b=Path(tmp);root=b/'ws';root.mkdir();stage(root);stage_manifest(root,x.write_pins)
        cmd=[str(x.blood.resolve(strict=True)),'--db',str(b/'db')];steps=[['check','native-node'],['lint','native-node'],['check','dual'],['lint','dual']]
        if not x.check_only:steps += [['test','native-node','--engine','vm','-k','vm '],['test','dual','--engine','vm']]
        if x.native:steps += [['test','native-node','--engine','native','--release','--timeout','600'],['test','dual','--engine','native','--release','--timeout','180']]
        results=[]
        for s in steps:
            r=subprocess.run(cmd+s,cwd=root,env=env,capture_output=True,text=True,timeout=650);print(r.stdout+r.stderr,end='',flush=True);r.check_returncode();results.append(dict(command=s,rc=r.returncode,output=(r.stdout+r.stderr).strip()))
        if not x.native:return
        denials=external_denials(root,cmd,env);print('Three exact external integration bypass compiler denials',flush=True)
        exe=b/'native-node';subprocess.run(cmd+['build','kaspa.tn10_native_node.main','--release','-o',str(exe)],cwd=root,env=env,check=True,timeout=650)
        load('isolation',REF/'isolation.py');r=load('official_reference',REF/'verify_mixed.py');daemon=b/'kaspad';r.extract(x.reference_zip,daemon)
        rec=b/'native-receipt.json';outer=os.readlink('/proc/self/ns/net')
        subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),str(exe),str(daemon),str(Path(x.protoc).resolve()),outer,str(rec)],env=env,check=True,timeout=600)
        data=json.loads(rec.read_text());data['unit_check_lint']=results;data['external_authority_denials']=denials;data['compiler']=subprocess.check_output([cmd[0],'--version'],env=env,text=True).strip();data['staged_source_manifest_sha256']=sha(D/'STAGED-SHA256.txt');data['source_manifest_sha256']=sha(D/'SOURCE-SHA256.txt');x.receipt.write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
