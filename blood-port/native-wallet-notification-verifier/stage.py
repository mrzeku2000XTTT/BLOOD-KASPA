#!/usr/bin/env python3
from pathlib import Path
import subprocess,hashlib,json,re,sys,shutil
h=Path(__file__).resolve().parent
old,node,out=map(Path,sys.argv[1:])
m=json.loads((h/'stage-pins.json').read_text())
def pin(b,w,n):
 assert hashlib.sha256(b).hexdigest()==w,n;return b
def rep(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
out.mkdir(parents=True,exist_ok=False)
for n,w in m['source_hashes'].items():
 p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(pin((old/n).read_bytes(),w,n))
w=out/'wallet-cli'
# Existing exact canonical varint/field parser and shape checks from pinned
# wallet-index RPC package; only private symbol renaming and 64KiB bound.
n='blood-port/tn10-wallet-index-rpc/app/index_rpc.blood'
s=pin(subprocess.check_output(['git','-C',str(node),'show','e92799b88f240d2413a6d310ac3ae37d7d09b0a5:'+n]),'8c122d77608a64853c679b4d50a337274e218008a91bf995413963fa3136f50b',n).decode()
frag=s[s.index('@derive(Copy)\npriv struct Var'):s.index('pub fn method(')]+s[s.index('priv fn v('):s.index('priv fn address(')]
names=dict(Var='ImportVar',Field='ImportField',Rule='ImportRule',Error='ImportParseError',MAX_PAYLOAD='IMPORT_PAYLOAD_MAX',v='import_varint',fields='import_fields',r='import_r',shape='import_shape',field='import_field',scalar='import_scalar',uint_or='import_uint_or',str_value='import_str_value')
frag=re.sub(r'\b('+'|'.join(names)+r')\b',lambda m:names[m[0]],frag)
(w/'import_parser.blood').write_text('namespace kaspa.wallet_cli\npriv const IMPORT_PAYLOAD_MAX:u64=65536\n@derive(Copy,Eq)\npriv enum ImportParseError{Malformed}\n'+frag)
for n in ('import.blood','verify_tests.blood'):shutil.copyfile(h/n,w/n)
p=w/'wallet_cli.blood';s=p.read_text();s=rep(s,'UnavailableArchive,WrongArchiveRow,Watch}', 'UnavailableArchive,WrongArchiveRow,Watch,NotificationMalformed,NotificationScope,NotificationProvenance}');p.write_text(s)
p=w/'entry.blood';s=p.read_text()
s=rep(s,'.Watch=>"Invalid or duplicate watch address"', '''.Watch=>"Invalid or duplicate watch address",
      .NotificationMalformed=>"Malformed, noncanonical, or corrupt notification export",
      .NotificationScope=>"Unsupported or live notification export scope",
      .NotificationProvenance=>"Historical receipt does not match exact sealed archive provenance"''')
s=rep(s,'if args.len()>=6&&(args[0]=="archive-watch-events"||args[0]=="archive-watch-reconcile"||args[0]=="archive-watch-export"){',
'''if (args.len()>=6&&(args[0]=="archive-watch-events"||args[0]=="archive-watch-reconcile"||args[0]=="archive-watch-export"))||
       (args.len()>=7&&args[0]=="archive-watch-verify-export"){''')
s=rep(s,'let addresses=args[5..args.len()]','let start:u64=if args[0]=="archive-watch-verify-export"{6}else{5}\n        let addresses=args[start..args.len()]')
s=rep(s,'{reconcile_projection(a,b,addresses)}else{export_projection(a,b,addresses)}','{reconcile_projection(a,b,addresses)}else if args[0]=="archive-watch-export"{export_projection(a,b,addresses)}else{verify_export_file(args[5],a,b,addresses)}')
s=rep(s,r'archive-watch-export <before prefix> <4996|5000> <after prefix> <4996|5000> <devnet-address> [more, max 15]\nOnly reads',
r'archive-watch-export <before prefix> <4996|5000> <after prefix> <4996|5000> <devnet-address> [more, max 15]\narchive-watch-verify-export <before prefix> <4996|5000> <after prefix> <4996|5000> <receipt-file> <devnet-address> [max 14 watches]\nOnly reads')
p.write_text(s)
(out/'workspace.blood').write_text('Workspace {members:'+json.dumps(m['members'],separators=(',',':'))+',toolchain:"0.0.22"}\n')
print(len(m['source_hashes']),'prior owner source files verified and existing canonical parser pinned')
