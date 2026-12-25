#!/usr/bin/env python3
"""Source-only disposable workspace overlay, exact pre-existing archive disk source."""
from pathlib import Path
import argparse,hashlib
p=argparse.ArgumentParser();p.add_argument('stage',type=Path);a=p.parse_args();d=a.stage/'archive-disk';here=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
pins={'index.blood':'03bd886fa98b73596cbf5b398593c277228a54179edbec5829adca436298ca38','disk.blood':'3a9974b639977a30863d433c01934f600f0084881aed866242aeda3d4704ff60','package.blood':'7dbdbba6f73f6cb57d3d6895728176ae0aec3beb26b25fe66f03b89a8fc40f2b'}
for n,h in pins.items():assert sha((d/n).read_bytes())==h,n
ix=d/'index.blood';s=ix.read_text();old='||(w.row==5000&&next.row==4996)){return .Err(.Authority)}';new='||(w.row==5000&&next.row==4996)||(w.row==688&&next.row==691)){return .Err(.Authority)}'
assert s.count(old)==1;(d/'index.blood').write_text(s.replace(old,new))
pkg=d/'package.blood';s=pkg.read_text();old='Dep{name:"kaspa_storage_journal",caps:[.Fs]}]}';new='Dep{name:"kaspa_storage_journal",caps:[.Fs]},Dep{name:"kaspa_next_tn10_historical_block_admission"},Dep{name:"kaspa_historical_consensus_qualification"}]}'
assert s.count(old)==1;pkg.write_text(s.replace(old,new))
dst=d/'custom.blood';assert not dst.exists();dst.write_bytes((here/'custom.blood').read_bytes())
for f in sorted(d.glob('*.blood')):print(f.name,sha(f.read_bytes()))
