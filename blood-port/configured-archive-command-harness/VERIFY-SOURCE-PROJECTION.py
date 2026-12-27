#!/usr/bin/env python3
"""Read-only verify original 475-source stage plus exact 210-file/65-package projection. Never creates a stage or compiles."""
import argparse,hashlib,json,pathlib as P,ast
sha=lambda b:hashlib.sha256(b).hexdigest()
PINS={'manifest':'2b6501d23f4540f5f3ed2e6e47d2515734879ec900943fe275e174f2add857ab','plan':'324896879e762c5d93a9ce1274944b94743f26d7fa54bd627f27bf9b5af92fc5'}
def verify(stage,manifest,footprint):
 raw=manifest.read_bytes();assert sha(raw)==PINS['manifest'];base={n:h for h,n in (l.split('  ',1)for l in raw.decode().splitlines())};assert len(base)==475
 found={};size=0
 for f in stage.rglob('*'):
  if '.blood' in f.relative_to(stage).parts:continue
  if not f.is_file() or not(f.suffix=='.blood' or f.name=='LICENSE'):continue
  assert not f.is_symlink();b=f.read_bytes();size+=len(b);found[str(f.relative_to(stage))]=sha(b)
 assert found==base and size==9170596
 planraw=(footprint/'proposal/SEGMENTATION.json').read_bytes();assert sha(planraw)==PINS['plan'];j=json.loads(planraw);want=j['archive_driver_src_hashes'];assert len(want)==210 and len(j['archive_driver_packages'])==65
 repl={'workspace.blood':footprint/'proposal/archive-driver-workspace.blood.proposal','archive-fixture-front/driver_test_entry.blood':footprint/'proposal/archive-driver-entry.blood.proposal'}
 size=0
 for n,h in want.items():
  f=repl.get(n,stage/n);assert f.is_file() and not f.is_symlink();b=f.read_bytes();assert sha(b)==h,n;size+=len(b)
 assert size==1828764
 assert want['archive-fixture-front/command.blood']=='1b06fc7e59901ffe1e8f61a1ce6e56d42e2da2fc2730e1c8592c90c09689ee84'
 assert want['rpc-parity/scoped_dispatch.blood']=='feac874f69f81f27b1d89e7d6f7691651edd563ec48dd4a11a3428bd7fbefe4d'
 ast.parse((P.Path(__file__).parent/'verify_archive_driver.py').read_text())
 print('PASS 475 exact original sources, 210 exact projected files, 65 packages, 1828764 bytes; harness Python AST parses; no materialization/compilation/runtime')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=P.Path,required=True);p.add_argument('--manifest',type=P.Path,required=True);p.add_argument('--footprint',type=P.Path,required=True);a=p.parse_args();verify(a.stage,a.manifest,a.footprint)
