#!/usr/bin/env python3
"""Exact source-only patch to shared native25 archive-disk package."""
from pathlib import Path
import argparse,hashlib
p=argparse.ArgumentParser();p.add_argument('stage',type=Path);a=p.parse_args();d=a.stage/'archive-disk';here=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
pins={'index.blood':'0aaebdb117047e260ada3cbe7f28bc623193e825ea2cc13e3073e948414f0f41','disk.blood':'3a9974b639977a30863d433c01934f600f0084881aed866242aeda3d4704ff60','package.blood':'e8e5b8fc2da95d674ffe1eaae5420a5874d694e0d85d65e5efb8f8c45b6413ed','custom.blood':'faec1cd04d389850c0cc38d98e9b548e538822bca13f4ab92250e05edb3e69ac'}
for n,h in pins.items():assert sha((d/n).read_bytes())==h,n
ix=d/'index.blood';s=ix.read_text();old='||(w.row==688&&next.row==691)){return .Err(.Authority)}';new='||(w.row==688&&next.row==691)||(w.row==692&&next.row==691)){return .Err(.Authority)}'
assert s.count(old)==1;ix.write_text(s.replace(old,new))
pkg=d/'package.blood';s=pkg.read_text();old='Dep{name:"kaspa_historical_consensus_qualification"}]}';new='Dep{name:"kaspa_historical_consensus_qualification"},Dep{name:"kaspa_virtual_reorg_archive"}]}'
assert s.count(old)==1;pkg.write_text(s.replace(old,new))
dst=d/'reorg_disk.blood';assert not dst.exists();dst.write_bytes((here/'reorg_disk.blood').read_bytes())
for f in sorted(d.glob('*.blood')):print(f.name,sha(f.read_bytes()))
