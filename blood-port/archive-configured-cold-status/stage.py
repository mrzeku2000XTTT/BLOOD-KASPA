"""Exact previous cold native RPC stage + pure prior service-binding and dedicated status-only dual entry."""
from pathlib import Path
import argparse,hashlib,shutil,json,re
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--rpc-stage',type=Path,required=True);p.add_argument('--rpc-package',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();M=a.repo.resolve()/'blood-port';C=a.rpc_stage.resolve();Q=(a.rpc_package or M/'archive-dynamic-locator-cold-status-rpc').resolve();W=a.out.resolve();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(r):return ''.join(f'{sha(f)}  {f.relative_to(r)}\n'for f in sorted(r.rglob('*'))if f.is_file())
def rep(s,x,y):assert s.count(x)==1,x;return s.replace(x,y)
assert sha(Q/'STAGED-SHA256.txt')=='c8d20a46384dc27aeb31cf32d89477497eabe0b647a9d9c8ed98254745511e02' and ledger(C)==(Q/'STAGED-SHA256.txt').read_text();shutil.copytree(C,W);z=W/'dynamic-receiver'
# Original pure daemon parser and planner completely unchanged. No daemon's
# current network/DB startup or dynamic environment/config files.
for folder,name,src,pin,dep in [('daemon-config-pure','kaspa_daemon_config_inspect','daemon-config-inspect/config.blood','6185d87560096c54880ee2b7e52bca22c65dbf8b98f4bf5a17da77b2c6b2d26d',''),('service-binding-pure','kaspa_daemon_service_binding','daemon-service-binding/binding.blood','5b93326a43a40eccb060e898b40a08c24ce67e4849b223e787d93fa70bd5e0cb','Dep{name:"kaspa_daemon_config_inspect"}')]:
 dst=W/folder;dst.mkdir();q=M/src;assert sha(q)==pin;shutil.copyfile(q,dst/q.name);(dst/'package.blood').write_text('Package{name:"'+name+'",src:".",caps:[],deps:['+dep+']}\n')
# Reuse exact local binding parser then adapt only explicit archival devnet
# profile and keep LocalBinding private to this archive status service.
f=M/'tn10-configured-loopback-node/app/configured_binding.blood';assert sha(f)=='aab681daa1c722bd3bd3b4a5e6c2eb6ad4a190ea34f9bdc6e8811eb12a3147a2';s=f.read_text().split('pub fn serve_configured_authenticated')[0];s=rep(s,'namespace kaspa.dual_node','namespace kaspa.archive_dynamic');s=rep(s,'pub struct LocalBinding','priv struct LocalBinding');s=rep(s,'pub fn configured_binding','priv fn configured_binding');s=rep(s,'["--testnet","--netsuffix=10",','["--devnet","--archival",');s=rep(s,'if plan.network_id!="testnet-10"','if !c.archival||plan.requested_unsafe_rpc||plan.network_id!="devnet"');(z/'configured_binding.blood').write_text(s)
# Extract the exact previous verified per-connection cold RPC work without
# changing its handler, revalidation, bounds or error responses.
f=z/'status.blood';s=f.read_text();a0=s.index('  let .Some(v)=cold_status_open(a)');b0=s.index('  mark("COLD SCOPE6 RPC CONNECTION',a0);block=s[a0:b0];signature='priv fn rpc_one(a:ColdArgs,initial:ColdStatusView,move fd:std.os.Fd,method:str,status:str)->u8 needs {std.sys.Fs,std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Stdio} fails {std.sys.IoError}{\n';s=s[:a0]+'  if rpc_one(a,initial,move fd,method,status)?!=0{return 2}\n'+s[b0:];s=rep(s,'pub fn main()->u8{provide{std.sys.Host}{run()}}','pub fn main()->u8{provide{std.sys.Host}{run_configured()}}');f.write_text(s);(z/'rpc_single.blood').write_text('namespace kaspa.archive_dynamic\n'+signature+block+' 0\n}\n');shutil.copyfile(H/'configured.blood',z/'configured.blood')
f=z/'package.blood';s=f.read_text();s=rep(s,'deps:[','deps:[Dep{name:"kaspa_daemon_config_inspect"},Dep{name:"kaspa_daemon_service_binding"},Dep{name:"kaspa_peer_handshake"},');f.write_text(s)
w=W/'workspace.blood';members=json.loads(re.search(r'members:\s*(\[.*?\])',w.read_text(),re.S).group(1));members+=['daemon-config-pure','service-binding-pure'];w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
for f in z.glob('*.blood'):
 s=f.read_text();assert all(x not in s for x in ('joint_commit(','joint_stage(','grpc.Channel','write_durable(')),f
text=ledger(W)
assert text==(H/'STAGED-SHA256.txt').read_text()
print('Exact prior cold RPC + configured archive scope planner,',len(text.splitlines()),'staged sources')
