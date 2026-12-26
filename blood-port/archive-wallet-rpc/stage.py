#!/usr/bin/env python3
"""Reuse exact authenticated archival wallet/index and official native
transport packages. New private custom protobuf envelopes only."""
from pathlib import Path
import hashlib,importlib.util,json,sys,shutil
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-wallet-index-rpc';G=P/'peer-grpc-transport'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
 spec=importlib.util.spec_from_file_location('archive_wallet_verified_grpc',p);m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m);return m
def ledger(root):
 f=sorted(x for x in root.rglob('*')if x.is_file()and '.blood' not in x.relative_to(root).parts and(x.suffix=='.blood'or x.name=='LICENSE'))
 return ''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in f)
def main():
 root=Path(sys.argv[1])
 assert sha(U/'SOURCE-SHA256.txt')=='ee72b25a488b5c520eeaa6ba4b84661a7a6f52be365d42a9cb7a69840e33714a'
 assert sha(U/'ARCHIVE-STAGED-SHA256.txt')=='3d846de3db5406e77eb79bba30759f66041f1defd278b835fdeb606c777bab01'
 for line in (U/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=line.split('  ',1);assert sha(U/n)==d,n
 assert ledger(root)==(U/'ARCHIVE-STAGED-SHA256.txt').read_text()
 load(G/'verify_grpc.py').file_manifest()
 shutil.copytree(G/'pkg',root/'pkg',ignore=shutil.ignore_patterns('.blood','__pycache__'));shutil.copyfile(G/'LICENSE',root/'LICENSE')
 x=root/'archive-index';pkg=x/'package.blood';s=pkg.read_text()
 assert s.count('entry:"kaspa.archive_address_index.main"')==1
 s=s.replace('caps:[.Fs,.Env,.Stdio],test_caps:[]','caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Env,.Stdio],test_caps:[]')
 s=s.replace('deps:[','deps:[Dep{name:"grpc",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},',1);pkg.write_text(s)
 # Server entry excludes old CLI commands, preserving only prior decimal parser.
 entry=x/'entry.blood';e=entry.read_text();assert e.count('priv fn emit(')==1;entry.write_text(e.split('priv fn emit(',1)[0])
 # Reuse the tested strict canonical field parser/encoder implementation
 # from the earlier current-node wallet refusal. Only namespace/error and
 # bounds constant change; no current handler or gate imported.
 p=U/'app/index_rpc.blood';assert sha(p)=='8c122d77608a64853c679b4d50a337274e218008a91bf995413963fa3136f50b'
 s=p.read_text()
 st=s.index('@derive(Copy)\npriv struct Var');end=s.index('pub fn method',st);defs=s[st:end]
 start=s.index('priv fn v(');end=s.index('priv fn address(',start);parser=s[start:end]
 start=s.index('priv fn put(');end=s.index('priv fn error_wire(',start);enc=s[start:end]
 prior=(defs+parser+enc).replace('MAX_PAYLOAD','MAX_ARCHIVE_REQUEST').replace(',Error>',',WireError>')
 (x/'wire_helpers.blood').write_text('namespace kaspa.archive_address_index\n@derive(Copy,Eq)\npriv enum WireError{Malformed}\n'+prior)
 for n in ('wire.blood','server.blood','rpc_tests.blood'):shutil.copyfile(H/n,x/n)
 w=root/'workspace.blood';s=w.read_text();members=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0]);assert not any(n.startswith('pkg/')for n in members)
 members+=['pkg/grpc','pkg/http','pkg/proto','pkg/schedule','pkg/tls','pkg/tls/io','pkg/verify']
 w.write_text('Workspace { members: '+json.dumps(members)+', toolchain: "0.0.22" }\n')
 result=ledger(root)
 if (H/'STAGED-SHA256.txt').exists():assert result==(H/'STAGED-SHA256.txt').read_text()
 if '--write-pins'in sys.argv:(H/'STAGED-SHA256.txt').write_text(result)
 print('Exact original archival index + official verified native transport staged',len(result.splitlines()),flush=True)
if __name__=='__main__':main()
