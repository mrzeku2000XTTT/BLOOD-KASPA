#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys,shutil,subprocess
h=Path(__file__).resolve().parent
old,rust,out=map(Path,sys.argv[1:])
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
for n in ('receipt_query.blood','receipt_query_tests.blood'):shutil.copyfile(h/n,w/n)
p=w/'import.blood';s=p.read_text()
s=rep(s,'priv fn verify_export_file(path:str,old:EventSnapshot,now:EventSnapshot,addresses:[str])->Result<str,Error>','priv fn verified_export_file(path:str,old:EventSnapshot,now:EventSnapshot,addresses:[str])->Result<Imported,Error>')
s=rep(s,'    .Ok("{\\"mode\\":\\"historical-notification-export-verification', '''    .Ok(move imported)
}
priv fn verify_export_file(path:str,old:EventSnapshot,now:EventSnapshot,addresses:[str])->Result<str,Error> needs {std.sys.Fs}{
    let imported=verified_export_file(path,old,now,addresses)?
    .Ok("{\\"mode\\":\\"historical-notification-export-verification''')
p.write_text(s)
p=w/'entry.blood';s=p.read_text()
s=rep(s,r'archive-watch-verify-export <before prefix> <4996|5000> <after prefix> <4996|5000> <receipt-file> <devnet-address> [max 14 watches]\nOnly reads',
r'archive-watch-verify-export <before prefix> <4996|5000> <after prefix> <4996|5000> <receipt-file> <devnet-address> [max 14 watches]\narchive-watch-query-export <before prefix> <4996|5000> <after prefix> <4996|5000> <receipt-file> <devnet-address> [max 14 watches]\nOnly reads')
s=rep(s,'(args.len()>=7&&args[0]=="archive-watch-verify-export")', '(args.len()>=7&&(args[0]=="archive-watch-verify-export"||args[0]=="archive-watch-query-export"))')
s=rep(s,'if args[0]=="archive-watch-verify-export"{6}', 'if args[0]=="archive-watch-verify-export"||args[0]=="archive-watch-query-export"{6}')
s=rep(s,'else{verify_export_file(args[5],a,b,addresses)};', 'else if args[0]=="archive-watch-query-export"{query_export_file(args[5],a,b,addresses)}else{verify_export_file(args[5],a,b,addresses)};')
p.write_text(s)
(out/'workspace.blood').write_text('Workspace {members:'+json.dumps(m['members'],separators=(',',':'))+',toolchain:"0.0.22"}\n')
print(len(m['source_hashes']),'prior owner source files and',len(json.loads((h/'original-pins.json').read_text())),'original Rust source pins verified')
