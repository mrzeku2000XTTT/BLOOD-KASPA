#!/usr/bin/env python3
import sys,subprocess,hashlib
if len(sys.argv)!=3:raise SystemExit("usage: check-reference.py NODE_CHECKOUT RUST_CHECKOUT")
nodes={'blood-port/wallet-readonly-cli/entry.blood': '09068f8dba248d41f455b671b8ea022d5b53fc1c927e464bbb0c67b43f5ad716', 'blood-port/wallet-readonly-cli/wallet_cli.blood': '8cd0e7ce21846b3af53e509bc5e6293313b6753832e48e8582935f9ecbad8f43', 'blood-port/wallet-readonly-cli/test.sh': 'b4009741e2565117842e5481915d30b0667014cc9a1d5ee4186aaa73ce099645', 'blood-port/wallet-readonly-cli/fixture-manifest.json': '935566eaf4f34b56b3e017b1e16253bab4defc95c60a992843288141b236a625', 'blood-port/wallet-readonly-context/wallet.blood': 'f2604c08f35e3a8ea6f64ed925864bccad5010cdc08f77b0043667cc29e5944e', 'blood-port/utxo-availability-evidence/availability.blood': 'a2dadb9d23b5cb2ff008e9e87c683c4341915c6a38414af76f40a42d9f99d89e'}
rust={'wallet/core/src/utxo/processor.rs': '235c9e2b816ef8402d33b289b8c8eb31f0632ef8ac79f1ee111de77805ecf266', 'wallet/core/src/utxo/context.rs': 'a94c0033881e3c254163a385a94cfd50c4389c680b2c5b5fd58bab0821c9efd9', 'wallet/core/src/utxo/settings.rs': 'df1d6fde5f9073702099594135a9824b1e4c6386ea6c4071cffa6f94cc380836', 'wallet/core/src/utxo/reference.rs': 'ad09bccb2f173a53b770a401b68f53814853f1a2136aeefd0e8bf8a758bd71f0'}
for repo,rev,pins in [(sys.argv[1],'e92799b88f240d2413a6d310ac3ae37d7d09b0a5',nodes),(sys.argv[2],'2607c4629fe3eddad4e957247c6955358fc96e04',rust)]:
 for path,want in pins.items():
  b=subprocess.check_output(['git','-C',repo,'show',rev+':'+path])
  assert hashlib.sha256(b).hexdigest()==want,path
  print(want,path)
