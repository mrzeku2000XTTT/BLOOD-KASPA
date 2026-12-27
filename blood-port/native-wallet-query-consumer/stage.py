#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys,shutil,subprocess
h=Path(__file__).resolve().parent;old,rust,out=map(Path,sys.argv[1:])
m=json.loads((h/'stage-pins.json').read_text())
def pin(b,w,n):
 assert hashlib.sha256(b).hexdigest()==w,n;return b
def rep(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
assert subprocess.check_output(['git','-C',str(rust),'rev-parse','HEAD']).decode().strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
for n,w in json.loads((h/'original-pins.json').read_text()).items():pin((rust/n).read_bytes(),w,n)
out.mkdir(parents=True,exist_ok=False)
for n,w in m['source_hashes'].items():
 p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(pin((old/n).read_bytes(),w,n))
w=out/'wallet-cli'
for n in ('query_consume.blood','query_consume_tests.blood'):shutil.copyfile(h/n,w/n)
p=w/'entry.blood';s=p.read_text()
s=rep(s,r'archive-watch-query-export <before prefix> <4996|5000> <after prefix> <4996|5000> <receipt-file> <devnet-address> [max 14 watches]\nOnly reads',
r'archive-watch-query-export <before prefix> <4996|5000> <after prefix> <4996|5000> <receipt-file> <devnet-address> [max 14 watches]\narchive-watch-verify-query <before prefix> <4996|5000> <after prefix> <4996|5000> <receipt-file> <query-file> <devnet-address> [max 13 watches]\nOnly reads')
s=rep(s,'(args.len()>=7&&(args[0]=="archive-watch-verify-export"||args[0]=="archive-watch-query-export")){',
'(args.len()>=7&&(args[0]=="archive-watch-verify-export"||args[0]=="archive-watch-query-export"))||\n       (args.len()>=8&&args[0]=="archive-watch-verify-query"){')
s=rep(s,'let start:u64=if args[0]=="archive-watch-verify-export"||args[0]=="archive-watch-query-export"{6}else{5}',
'let start:u64=if args[0]=="archive-watch-verify-query"{7}else if args[0]=="archive-watch-verify-export"||args[0]=="archive-watch-query-export"{6}else{5}')
s=rep(s,'else{verify_export_file(args[5],a,b,addresses)};','else if args[0]=="archive-watch-verify-query"{verify_query_file(args[5],args[6],a,b,addresses)}else{verify_export_file(args[5],a,b,addresses)};')
p.write_text(s)
(out/'workspace.blood').write_text('Workspace {members:'+json.dumps(m['members'],separators=(',',':'))+',toolchain:"0.0.22"}\n')
print(len(m['source_hashes']),'prior owner source files and 7 original Rust source pins verified')
