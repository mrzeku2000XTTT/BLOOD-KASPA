#!/usr/bin/env python3
"""Confirm the exact Rust/Blood inputs used for the port. Does not run the Rust wallet."""
from pathlib import Path
from hashlib import sha256
from subprocess import check_output
import sys
if len(sys.argv)!=3: raise SystemExit("usage: check-reference.py NODE_CHECKOUT RUST_CHECKOUT")
node,rust=map(Path,sys.argv[1:])
nr='22b2906cf8908b280af64f38af77d9c31dcde30d'
rr='2607c4629fe3eddad4e957247c6955358fc96e04'
refs={'wallet/core/src/tx/mass.rs':'c7e839b2d8f72ce32f9bd07d878a21f50859e87527c9a6d9aa12c2f7466b3008','wallet/core/src/utxo/iterator.rs':'3e262e534db01dae22816f84617a281cdd3ab45a2278532765da58cfa9dae12d',
'wallet/core/src/tx/generator/generator.rs':'7bc4bbb39e3beea49da70c54f0c978161c32c46fc9423d1caedcbea6ba038bbf',
'consensus/client/src/utxo.rs':'5f4d3610e50d64944be1a2cbc9f637e40217f5fae9e0bbe07621b17658731aa4',
'wallet/core/src/utxo/context.rs':'a94c0033881e3c254163a385a94cfd50c4389c680b2c5b5fd58bab0821c9efd9',
'wallet/core/src/tx/generator/settings.rs':'a5a9bc17e78fd3c13b860cad310441c13890720d14027f966bae0fa2c3b6eea5'}
nodes={'blood-port/wallet-versioned-mass-estimate/estimate.blood':'ee3ece2c3ccf3984e9ec2f32cb14ee473dd6b80223462b5466d07ca9bf49c72c','blood-port/wallet-versioned-mass-estimate/package.blood':'722f59dc0326c93fc338bb34ca86062e934e398b3520e6544e05c123a64b4a7e','blood-port/wallet-watch-unsigned/entry.blood':'6074221f964813755df0852d2491b3c19577975800a662932be8420c6fac7897','blood-port/wallet-watch-unsigned/package.blood':'a3861b65fbdc860595ab29c323c0da9d35766170c7dad365bfce80b505b15910',
'blood-port/wallet-watch-unsigned/selection.blood':'82d3afe1f20db9872005c53751d22fcc9ae7c4f60bc9797cce1b9dea4e07b931',
'blood-port/wallet-watch-unsigned/tests.blood':'e0e9bec43bceebecba99eee8c69070f17c60685b0dd8eef00447c6f486bc9d79',
'blood-port/wallet-watch-unsigned/fixture-manifest.json':'e4b6942636a1b97c7dd27a3ade8f81e7d386e49de6e961fc3887f07a098ab7bf',
'blood-port/wallet-watch-unsigned/smoke.py':'b170c3fabbf65729490f2c0f51bce559bd73e5dc2adc80e9d17a0c865d8b70b2'}
for root,rev,spec in [(node,nr,nodes),(rust,rr,refs)]:
    for f,h in spec.items():
        content=check_output(['git','-C',str(root),'show',f'{rev}:{f}'])
        assert sha256(content).hexdigest()==h,(f,h)
        print(h,f)
