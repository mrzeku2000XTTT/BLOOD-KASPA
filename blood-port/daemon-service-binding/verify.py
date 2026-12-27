#!/usr/bin/env python3
"""Native/VM verification of the Blood service planner with exact source pins.
No actual original node, sockets, network, or database. Python oracle translates
pinned Rust normalization/registration expressions; it is not an executed Rust
binary. The private staging workspace preserves the prior frozen config source.
"""
from pathlib import Path
from ipaddress import ip_address, IPv6Address
import argparse, hashlib, json, os, re, shutil, subprocess, sys
H=Path(__file__).resolve().parent; P=H.parent
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
def source_pins(reference):
    pins={}
    for line in (H/'SOURCE-SHA256.txt').read_text().splitlines():
        digest,name=line.split('  ',1)
        p=reference/name.removeprefix('rust/') if name.startswith('rust/') else H/name
        assert sha(p)==digest, name
        pins[name]=digest
    return pins

def stage(root):
    root.mkdir(); (root/'config').mkdir(); (root/'binding').mkdir()
    for name in ['config.blood','tests.blood']:
        shutil.copyfile(P/'daemon-config-inspect'/name, root/'config'/name)
    (root/'config/package.blood').write_text('Package {name:"kaspa_daemon_config_inspect",src:".",caps:[],deps:[]}\n')
    for name in ['package.blood','binding.blood','entry.blood','tests.blood']:
        shutil.copyfile(H/name,root/'binding'/name)
    (root/'workspace.blood').write_text('Workspace { members: ["config", "binding"], toolchain: "0.0.22" }\n')

def address(s,default):
    if s.startswith('['):
        m=re.fullmatch(r'\[([^\]]+)\]:(\d+)',s); assert m; ip=ip_address(m[1]); port=int(m[2]); assert ip.version==6
    elif s.count(':')==1:
        a,b=s.rsplit(':',1);ip=ip_address(a);port=int(b);assert ip.version==4
    else: ip=ip_address(s);port=default
    assert 0<=port<=65535
    t=str(ip)
    if isinstance(ip,IPv6Address) and ip.ipv4_mapped: t='::ffff:'+str(ip.ipv4_mapped)
    return f'[{t}]:{port}' if ip.version==6 else f'{t}:{port}'

def oracle(reference):
    n=(reference/'consensus/core/src/network.rs').read_text()
    d=(reference/'kaspad/src/daemon.rs').read_text()
    a=(reference/'rpc/wrpc/server/src/address.rs').read_text()
    p=(reference/'consensus/core/src/config/params.rs').read_text()
    ports={}
    for meth in ('default_rpc_port','default_borsh_rpc_port','default_json_rpc_port'):
        section=n.split('pub fn '+meth+'(&self) -> u16 {',1)[1].split('\n    }',1)[0]
        ports[meth]={k:int(v) for k,v in re.findall(r'NetworkType::(\w+) => (\d+)',section)}
    p2p={'Mainnet':16111,'Testnet':16211,'Simnet':16511,'Devnet':16611}
    for k,v in p2p.items(): assert str(v) in n
    for s in ('args.listen.unwrap_or(ContextualNetAddress::unspecified()).normalize(config.default_p2p_port())', 'args.rpclisten.unwrap_or(ContextualNetAddress::loopback()).normalize(config.default_rpc_port())','if connect_peers.is_empty() { args.outbound_target } else { 0 }','if connect_peers.is_empty() { args.inbound_limit } else { 0 }','if connect_peers.is_empty() && !args.disable_dns_seeding { config.dns_seeders } else { &[] }','if !args.disable_grpc','let grpc_service_broadcasters: usize = 3','let wrpc_service_tasks: usize = 2'):
        assert s in d,s
    assert '"default" => Ok(WrpcNetAddress::Default)' in a and '"public" => Ok(WrpcNetAddress::Public)' in a and 'address.with_port(port)' in a
    counts={}
    for name in p2p:
        block=p.split('pub const '+name.upper()+'_PARAMS: Params = Params {',1)[1].split('dns_seeders: &[',1)[1].split(']',1)[0]
        counts[name]=len(re.findall(r'"[^"\n]+"',re.sub(r'//[^\n]*','',block)))
    def expected(network,opts):
        n_id='testnet-10' if network=='Testnet' else network.lower(); pp=p2p[network]; gp=ports['default_rpc_port'][network]; bp=ports['default_borsh_rpc_port'][network]; jp=ports['default_json_rpc_port'][network]
        con=[address(x,pp) for x in opts.get('connect',[])]; add=[address(x,pp) for x in opts.get('addpeer',[])]; allow=not con and not opts.get('nodnsseed',False)
        def wrpc(v,port): return None if v is None else address({'default':'127.0.0.1','public':'0.0.0.0'}.get(v,v),port)
        return dict(network_id=n_id,p2p_listener=address(opts.get('listen','0.0.0.0'),pp),grpc_listener=None if opts.get('nogrpc') else address(opts.get('rpclisten','127.0.0.1'),gp),wrpc_borsh_listener=wrpc(opts.get('rpclisten-borsh'),bp),wrpc_json_listener=wrpc(opts.get('rpclisten-json'),jp),connect_peers=con,add_peers=add,outbound_target=0 if con else opts.get('outpeers',8),inbound_limit=0 if con else opts.get('maxinpeers',128),dns_seeder_policy_allows=bool(allow),dns_seeder_count=counts[network] if allow else 0,rpc_max_clients=opts.get('rpcmaxclients',128),grpc_broadcasters=3,wrpc_service_tasks=2,requested_unsafe_rpc=opts.get('unsaferpc',False),service_plan_only=True,listeners_opened=False,peers_dialed=False,state_written=False)
    return expected

def cases(reference):
    expected=oracle(reference); data=[]
    def positive(name,net,opts):
        args=[] if net=='Mainnet' else ['--'+net.lower()]
        for k,v in opts.items():
            if isinstance(v,bool):
                if v: args.append('--'+k)
            elif isinstance(v,list): args += ['--'+k+'='+x for x in v]
            elif v=='__bare__':args.append('--'+k)
            else: args.append('--'+k+'='+str(v))
        effective={k:('default' if k!='rpclisten' else '127.0.0.1') if v=='__bare__' else v for k,v in opts.items()}
        data.append((name,args,expected(net,effective),None))
    for net in ['Mainnet','Testnet','Devnet','Simnet']:
        for name,opts in [('default',{}),('disabled',{'nogrpc':True}),('bare-optional',{'rpclisten':'__bare__','rpclisten-borsh':'__bare__','rpclisten-json':'__bare__'}),('public-plan',{'rpclisten-borsh':'public','rpclisten-json':'public'}),('fixed-peers',{'connect':['127.0.0.1','[::1]:0','127.0.0.1:65535'],'outpeers':13,'maxinpeers':19}),('added-peers',{'addpeer':['127.0.0.1','::1'],'nodnsseed':True,'outpeers':5,'maxinpeers':20}),('explicit',{'listen':'::1','rpclisten':'[::1]:0','rpclisten-borsh':'127.0.0.2:7','rpclisten-json':'::1','rpcmaxclients':17,'unsaferpc':True}),('mapped-ipv6',{'listen':'::ffff:192.0.2.1','rpclisten':'[::ffff:192.0.2.1]:65535'}),('nodnsseed',{'nodnsseed':True}),('zero-targets',{'outpeers':0,'maxinpeers':0,'rpcmaxclients':0})]: positive(net.lower()+'-'+name,net,opts)
    for name,args,error in [
      ('dup-rpc',['--rpclisten','--rpclisten=127.0.0.1'],'DuplicateRpc'),('dup-borsh',['--rpclisten-borsh','--rpclisten-borsh=default'],'DuplicateBorsh'),('dup-json',['--rpclisten-json','--rpclisten-json=default'],'DuplicateJson'),('dns-host',['--rpclisten=localhost'],'BindingRefused'),('bad-port',['--rpclisten-json=127.0.0.1:65536'],'BindingRefused'),('upper-mode',['--rpclisten-borsh=Default'],'BindingRefused'),('empty-mode',['--rpclisten-json='],'BindingRefused'),('invalid-disabled-grpc',['--nogrpc','--rpclisten=bad'],'BindingRefused'),('separate-value',['--rpclisten','127.0.0.1'],'ConfigRefused'),('config-file',['--configfile=/does-not-exist'],'ConfigfileNotSupported'),('config-short',['-C/does-not-exist'],'ConfigfileNotSupported'),('mixed-peers',['--connect=127.0.0.1','--addpeer=127.0.0.1'],'ConfigRefused'),('suffix12',['--testnet','--netsuffix=12'],'ConfigRefused'),('bad-listen',['--listen=localhost'],'ConfigRefused'),('mixed-net',['--devnet','--testnet'],'ConfigRefused'),('fd-budget',['--outpeers=8192'],'ConfigRefused'),('roster-limit',['--connect=127.0.0.1']*65,'ConfigRefused'),('argument-limit',['--connect=127.0.0.1']*129,'Bounds')]:
        data.append((name,args,None,error))
    return data

def native(exe,reference,outer,receipt):
    assert os.getpid()==1 and os.readlink('/proc/self/ns/net')!=outer
    def unchanged():
        assert {l.split(':',1)[0].strip() for l in Path('/proc/net/dev').read_text().splitlines()[2:]}=={'lo'}
        for row in Path('/proc/net/route').read_text().splitlines():
            fields=row.split()
            if not fields or fields[0]=='Iface':continue
            assert fields[0]=='lo' and fields[1]!='00000000'
        assert all(l.split()[-1]=='lo' for l in Path('/proc/net/ipv6_route').read_text().splitlines() if l.strip())
    unchanged(); results=[]
    for name,args,want,error in cases(reference):
        q=subprocess.run([str(exe),'bind-plan','--cpus=4','--fd-limit=8192','--explicit-args-only','--',*args],env={'PATH':'/usr/bin:/bin','KASPAD_TESTNET':'true'},capture_output=True,text=True,timeout=15)
        got=json.loads(q.stdout); assert not q.stderr,(name,q.stderr)
        for k in ['listeners_opened','peers_dialed','state_written']: assert got[k] is False
        if want is not None: assert q.returncode==0 and got==want,(name,got,want)
        else: assert q.returncode==2 and got['error']==error,(name,got,error)
        unchanged();results.append(dict(name=name,rc=q.returncode,result=got))
    receipt.write_text(json.dumps(dict(native_cli_cases=len(results),positive=sum(r['rc']==0 for r in results),negative=sum(r['rc']==2 for r in results),scope='isolated no networking, typed address/registration plan; independent Python translation of pinned Rust, not Rust native execution',results=results),indent=2)+'\n')
    print(f'PASS {len(results)} isolated native CLI cases',flush=True)

def main():
    a=argparse.ArgumentParser();a.add_argument('--blood',type=Path);a.add_argument('--reference',type=Path,required=True);a.add_argument('--scratch',type=Path);a.add_argument('--receipt',type=Path,required=True);a.add_argument('--native',type=Path);a.add_argument('--outer');o=a.parse_args()
    o.reference=o.reference.resolve(strict=True);o.receipt=o.receipt.resolve()
    if o.native: native(o.native.resolve(strict=True),o.reference,o.outer,o.receipt);return
    pins=source_pins(o.reference);s=o.scratch.resolve();s.mkdir();stage(s/'workspace');blood=o.blood.resolve(strict=True)
    os.environ.update(BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1');checks=[]
    for args in [['check'],['lint'],['test','--engine','vm','--timeout','120'],['test','--engine','native','--release','--timeout','180'],['build','kaspa.daemon_service_binding.main','--release','-o',str(s/'reader')]]:
        q=subprocess.run([str(blood),'--db',str(s/'db'),*args],cwd=s/'workspace',capture_output=True,text=True,timeout=180);assert q.returncode==0,q.stdout+q.stderr;check=(q.stdout+q.stderr).replace(str(s),'<scratch>').strip();print(check,flush=True);checks.append(dict(args=[x.replace(str(s),'<scratch>') for x in args],output=check))
    subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(H/'verify.py'),'--reference',str(o.reference),'--native',str(s/'reader'),'--outer',os.readlink('/proc/self/ns/net'),'--receipt',str(o.receipt)],check=True,timeout=180)
    data=json.loads(o.receipt.read_text());data.update(compiler='Blood 0.0.22',compiler_checks=checks,source_pins=pins,source_only=True);o.receipt.write_text(json.dumps(data,indent=2)+'\n')
if __name__=='__main__':main()
