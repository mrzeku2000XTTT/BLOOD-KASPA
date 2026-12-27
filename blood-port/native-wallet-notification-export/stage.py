#!/usr/bin/env python3
from pathlib import Path
import subprocess,hashlib,json,sys,shutil
h=Path(__file__).resolve().parent
old,node,rust,out=map(Path,sys.argv[1:])
m=json.loads((h/'stage-pins.json').read_text())
def pin(b,w,n):
 assert hashlib.sha256(b).hexdigest()==w,n;return b
def rep(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
for n,w in {
'rpc/grpc/core/proto/rpc.proto':'0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06',
'rpc/grpc/core/src/convert/tx.rs':'8894e6ba0615eb1ef0ef3e775fe21cecc126cea9b501afde2a65b8035e4cddc8',
'rpc/grpc/core/src/convert/notification.rs':'a7c69794bff8e53034035f6e1cb6c6788de5877fbbcd75b34ab7e32acb071019',
'rpc/core/src/model/address.rs':'3eb59abd9d7f784ea63db1ca73cf18a870bbfe94278095236ca2216fe9dd5a05',
'rpc/core/src/model/tx.rs':'43e9e228d498f8bc97580c15bc95df63ca57f4fe8d778cd318bb5bd630c80963',
'rpc/core/src/model/message.rs':'c4cb97cabbcbe9aae906cdc20c19899f172f7b8601aafc20e82a2edb2d54953f'}.items():
 v=pin(subprocess.check_output(['git','-C',str(rust),'show','2607c4629fe3eddad4e957247c6955358fc96e04:'+n]),w,n);print(w,n,flush=True)
out.mkdir(parents=True,exist_ok=False)
for n,w in m['source_hashes'].items():
 p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(pin((old/n).read_bytes(),w,n))
w=out/'wallet-cli'
# Exact already-tested canonical protobuf put/message primitives: only
# namespace/function name adaptation, no competing codec implementation.
n='blood-port/tn10-wallet-index-rpc/app/index_rpc.blood'
s=pin(subprocess.check_output(['git','-C',str(node),'show','e92799b88f240d2413a6d310ac3ae37d7d09b0a5:'+n]),'8c122d77608a64853c679b4d50a337274e218008a91bf995413963fa3136f50b',n).decode()
frag=s[s.index('priv fn put('):s.index('priv fn error_wire(')]
frag=frag.replace('fn put(','fn notify_put(').replace('fn message(','fn notify_msg(').replace('put(mut','notify_put(mut')
# The first replacement introduced "notify_put(mut" in declaration; avoid
# accidentally replacing its substring twice.
frag=frag.replace('notify_notify_put','notify_put')
(w/'notify_wire_helpers.blood').write_text('namespace kaspa.wallet_cli\n'+frag)
for name in ('export.blood','export_tests.blood'):shutil.copyfile(h/name,w/name)
p=w/'entry.blood';s=p.read_text()
s=rep(s,'args[0]=="archive-watch-events"||args[0]=="archive-watch-reconcile"','args[0]=="archive-watch-events"||args[0]=="archive-watch-reconcile"||args[0]=="archive-watch-export"')
s=rep(s,'{projection(a,b,addresses)}else{reconcile_projection(a,b,addresses)}','{projection(a,b,addresses)}else if args[0]=="archive-watch-reconcile"{reconcile_projection(a,b,addresses)}else{export_projection(a,b,addresses)}')
s=rep(s,r'archive-watch-reconcile <before prefix> <4996|5000> <after prefix> <4996|5000> <devnet-address> [more, max 15]\nOnly reads',r'archive-watch-reconcile <before prefix> <4996|5000> <after prefix> <4996|5000> <devnet-address> [more, max 15]\narchive-watch-export <before prefix> <4996|5000> <after prefix> <4996|5000> <devnet-address> [more, max 15]\nOnly reads')
p.write_text(s)
(out/'workspace.blood').write_text('Workspace {members:'+json.dumps(m['members'],separators=(',',':'))+',toolchain:"0.0.22"}\n')
print(len(m['source_hashes']),'exact owner sources; six original RPC model/schema pins and existing protobuf encoder slice checked')
