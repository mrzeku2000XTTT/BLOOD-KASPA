#!/usr/bin/env python3
"""Compose existing exact unified stage and pure config, narrow listener overlay only."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-native-node';B=P/'daemon-service-binding';C=P/'daemon-config-inspect'
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def replace_once(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new,1)
def ledger(path):
    for line in path.read_text().splitlines():
        h,n=line.split('  ',1);assert sha(path.parent/n)==h,n
def stage(root):
    ledger(U/'SOURCE-SHA256.txt');ledger(B/'PACKAGE-SHA256.txt')
    if (H/'SOURCE-SHA256.txt').exists():ledger(H/'SOURCE-SHA256.txt')
    s=importlib.util.spec_from_file_location('verified_unified',U/'stage.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);root.mkdir(parents=True,exist_ok=True);m.stage(root)
    # Prior full stage matched all frozen source hashes before any overlay.
    for folder,name,source in [('daemon-config-pure','kaspa_daemon_config_inspect',C/'config.blood'),('service-binding-pure','kaspa_daemon_service_binding',B/'binding.blood')]:
        d=root/folder;d.mkdir();shutil.copyfile(source,d/source.name)
        if folder=='daemon-config-pure':
            pin=next(h for h,n in (l.split('  ',1) for l in (B/'SOURCE-SHA256.txt').read_text().splitlines()) if n=='../daemon-config-inspect/config.blood');assert sha(source)==pin
        deps='[]' if folder=='daemon-config-pure' else '[Dep{name:"kaspa_daemon_config_inspect"}]'
        (d/'package.blood').write_text('Package{name:"'+name+'",src:".",caps:[],deps:'+deps+'}\n')
    d=root/'dual';p=d/'package.blood';p.write_text(replace_once(p.read_text(),'deps:[','deps:[Dep{name:"kaspa_daemon_config_inspect"},Dep{name:"kaspa_daemon_service_binding"},'))
    shutil.copyfile(H/'app/configured_binding.blood',d/'configured_binding.blood');shutil.copyfile(H/'app/configured_tests.blood',d/'configured_tests.blood')
    p=d/'entry.blood';v=p.read_text();signature='priv fn serve_bound(p:u32,a:Anchor)->u8 needs {std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Process,std.sys.Stdio} fails {std.sys.IoError} {'
    wrapper=signature+'\n    serve_at(p,a,0,0)?\n}\n'
    v=replace_once(v,signature,wrapper+signature.replace('serve_bound(p:u32,a:Anchor)','serve_at(p:u32,a:Anchor,p2p_port:u16,rpc_port:u16)'))
    v=replace_once(v,'let lp=std.sys.Net.listen(std.sys.SocketAddr.localhost(0),','let lp=std.sys.Net.listen(std.sys.SocketAddr.localhost(p2p_port),')
    v=replace_once(v,'let lr=std.sys.Net.listen(std.sys.SocketAddr.localhost(0),','let lr=std.sys.Net.listen(std.sys.SocketAddr.localhost(rpc_port),')
    v=replace_once(v,'if pp==rp || pp<1024 || rp<1024{return 1}','if pp==rp || pp<1024 || rp<1024 || (p2p_port!=0&&pp!=p2p_port) || (rpc_port!=0&&rp!=rpc_port){return 1}')
    p.write_text(v)
    # A real configured v10 server exposed the legacy fixture client's
    # hard-coded v11 advertisement check. Accept exact v10 or v11 with the
    # existing same-network/identity/peer gate; no other version relaxed.
    p=d/'client.blood';v=p.read_text()
    v=replace_once(v,'o.protocol_version!=11 ||\n                !(kaspa.peerhandshake.gate(o,peer,[127,0,0,1],[]) is .Accepted(11))','(o.protocol_version!=10 && o.protocol_version!=11)')
    v=replace_once(v,'got_v=true;grpc.Channel.send(mut c,tx,kaspa.peerhandshake.encode_verack())?', 'let .Accepted(remote)=kaspa.peerhandshake.gate(o,peer,[127,0,0,1],[]) else{return false}\n            if remote!=o.protocol_version{return false}\n            got_v=true;grpc.Channel.send(mut c,tx,kaspa.peerhandshake.encode_verack())?')
    p.write_text(v)
    p=root/'native-node/unified_entry.blood';v=p.read_text()
    v=replace_once(v,'let recover=cmd=="serve-recover"','let recover=cmd=="serve-recover"||cmd=="serve-configured-recover"\n let configured=cmd=="serve-configured"||cmd=="serve-configured-recover"')
    v=replace_once(v,'if cmd!="serve"&&!recover','if cmd!="serve"&&!recover&&!configured')
    old='if recover{if std.sys.Env.arg(6)!=.Some("--prior-process-stopped")||std.sys.Env.arg(7).is_some(){return err("Explicit --prior-process-stopped authorization required")}}\n else if std.sys.Env.arg(6).is_some(){return err("Unexpected service arguments")}'
    new='''let b:Option<kaspa.dual_node.LocalBinding>=.None
 if configured{
   let .Some(pp)=std.sys.Env.arg(6)else{return err("Explicit --listen=127.0.0.1:PORT required")}
   let .Some(rp)=std.sys.Env.arg(7)else{return err("Explicit --rpclisten=127.0.0.1:PORT required")}
   let .Ok(pa)=try std.text.strip_prefix(pp,"--listen=")else{return err("Invalid P2P listener option")}
   let .Ok(ra)=try std.text.strip_prefix(rp,"--rpclisten=")else{return err("Invalid RPC listener option")}
   let .Some(bound)=kaspa.dual_node.configured_binding(pa,ra)else{return err("Only distinct nonprivileged or ephemeral IPv4 loopback ports allowed")}
   b=.Some(bound)
   if recover{if std.sys.Env.arg(8)!=.Some("--prior-process-stopped")||std.sys.Env.arg(9).is_some(){return err("Explicit --prior-process-stopped authorization required")}}
   else if std.sys.Env.arg(8).is_some(){return err("Unexpected configured service arguments")}
 }else{
   if recover{if std.sys.Env.arg(6)!=.Some("--prior-process-stopped")||std.sys.Env.arg(7).is_some(){return err("Explicit --prior-process-stopped authorization required")}}
   else if std.sys.Env.arg(6).is_some(){return err("Unexpected service arguments")}
 }'''
    v=replace_once(v,old,new)
    v=replace_once(v,'kaspa.dual_node.serve_authenticated(h,p,c,ss,protocol)?','if b is .Some(bound){kaspa.dual_node.serve_configured_authenticated(h,p,c,ss,protocol,bound)?}else{kaspa.dual_node.serve_authenticated(h,p,c,ss,protocol)?}')
    v=replace_once(v,'if cmd==.Some("serve")||cmd==.Some("serve-recover")','if cmd==.Some("serve")||cmd==.Some("serve-recover")||cmd==.Some("serve-configured")||cmd==.Some("serve-configured-recover")')
    v=replace_once(v,'--loopback-node serve|recover','--offline-acquire <prefix> <roster-file> <roster-sha256> serve-configured <10|11> --listen=127.0.0.1:PORT --rpclisten=127.0.0.1:PORT\\n--offline-acquire <prefix> <roster-file> <roster-sha256> serve-configured-recover <10|11> --listen=127.0.0.1:PORT --rpclisten=127.0.0.1:PORT --prior-process-stopped\\n--loopback-node serve|recover')
    p.write_text(v)
    w=root/'workspace.blood';old=w.read_text();members=json.loads(old.split('members: ',1)[1].split(', toolchain:',1)[0]);w.write_text('Workspace { members: '+json.dumps(sorted(members+['daemon-config-pure','service-binding-pure']))+', toolchain: "0.0.22" }\n')
    files=sorted(x for x in root.rglob('*')if x.is_file()and '.blood' not in x.relative_to(root).parts and (x.suffix=='.blood' or x.name=='LICENSE'))
    text=''.join(f'{sha(x)}  {x.relative_to(root)}\n' for x in files)
    if (H/'STAGED-SHA256.txt').exists():assert text==(H/'STAGED-SHA256.txt').read_text()
    return text
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--manifest',type=Path);x=a.parse_args();text=stage(x.stage)
    if x.manifest:x.manifest.write_text(text)
