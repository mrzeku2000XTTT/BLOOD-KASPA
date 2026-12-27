#!/usr/bin/env python3
from pathlib import Path
import subprocess,hashlib,shutil,sys
repo,ref,out=map(Path,sys.argv[1:]);h=Path(__file__).resolve().parent
node='e92799b88f240d2413a6d310ac3ae37d7d09b0a5'
rust='2607c4629fe3eddad4e957247c6955358fc96e04'
def checked(root,commit,f,want):
 b=subprocess.check_output(['git','-C',str(root),'show',commit+':'+f])
 assert hashlib.sha256(b).hexdigest()==want,f
 print(want,f,flush=True);return b
for f,want in {'processor.rs':'235c9e2b816ef8402d33b289b8c8eb31f0632ef8ac79f1ee111de77805ecf266',
 'context.rs':'a94c0033881e3c254163a385a94cfd50c4389c680b2c5b5fd58bab0821c9efd9',
 'settings.rs':'df1d6fde5f9073702099594135a9824b1e4c6386ea6c4071cffa6f94cc380836','reference.rs':'ad09bccb2f173a53b770a401b68f53814853f1a2136aeefd0e8bf8a758bd71f0'}.items():
 checked(ref,rust,'wallet/core/src/utxo/'+f,want)
out.mkdir(parents=True,exist_ok=False)
u=out/'utxo';u.mkdir()
for f,want in [('state.blood','fd84db389df2f6af643c9ac4ad1d2b9618d5ddfe9dc3bfd2287b4d858b6edf58'),('package.blood','c89a9b2ff5d36f1a37ab04cfcca9f97983d2176008403a88e09c38ce1a406a62')]:
 (u/f).write_bytes(checked(repo,node,'blood-port/utxo-state/'+f,want))
s=checked(repo,node,'blood-port/wallet-readonly-context/wallet.blood','f2604c08f35e3a8ea6f64ed925864bccad5010cdc08f77b0043667cc29e5944e').decode()
# Exact pure maturity slice (unrelated address/archival package dependencies excluded).
m=out/'maturity';m.mkdir()
(m/'package.blood').write_text('Package{name:"kaspa_wallet_maturity_core",src:".",caps:[]}\n')
(m/'maturity.blood').write_text(s[:s.index('pub fn prefix(')]+s[s.index('// Compare age rather than adding'):s.index('pub struct WatchScript')])
shutil.copytree(h/'reducer',out/'reducer')
(out/'workspace.blood').write_text('Workspace{members:["utxo","maturity","reducer"],toolchain:"0.0.22"}\n')
