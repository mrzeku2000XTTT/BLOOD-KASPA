#!/usr/bin/env python3
"""Isolated 26 overlay: retain already checked private 25 receipts, add no new fixture or writes."""
import argparse,hashlib,re,shutil
from pathlib import Path
H=Path(__file__).resolve().parent
Q='ed515fc3b6d60249315744d758cb469c58a79367bf848b5969f03173e9b0dc95'
def overlay(w):
 dirs=[]
 for p in w.glob('*/package.blood'):
  if (p.parent/'qualification.blood').is_file() and re.search(r'Package\s*\{\s*name\s*:\s*"kaspa_historical_consensus_qualification"',p.read_text()):dirs.append(p.parent)
 assert len(dirs)==1,dirs
 d=dirs[0];f=d/'qualification.blood';original=f.read_bytes();assert hashlib.sha256(original).hexdigest()==Q,'requires frozen 25 source'
 s=original.decode();old='pub struct Qualification{priv r:Report}'
 new='pub struct Qualification{priv r:Report,priv accepted:kaspa.virtualacceptance.ArchiveReceipt,priv diff:kaspa.virtualdiff.ArchiveReceipt,priv journal:kaspa.virtualreorg.JournalPlan,priv seq:kaspa.virtualseq.Receipt,priv lane:kaspa.virtual_lanestore.Receipt,priv branch:kaspa.smtbranch.ArchiveReceipt,priv old_path:Vec<Vec<u8>>,priv new_path:Vec<Vec<u8>>,priv archival_rows:Vec<kaspa.utxostate.Record>,priv sibling:kaspa.historical_indexed.ArchiveBlock}'
 assert s.count(old)==1;s=s.replace(old,new)
 old='accepted_receipt:prior.digest.clone()}})'
 new='accepted_receipt:prior.digest.clone()},accepted:move accepted,diff:move diff,journal:move journal,seq:move seq,lane:move lane,branch:move branch,old_path:move op,new_path:move np,archival_rows:kaspa.tn10_archive_admission.archive_rows(admission),sibling:move old})'
 assert s.count(old)==1;s=s.replace(old,new)
 f.write_text(s)
 pkg=d/'package.blood';ps=pkg.read_text();assert 'Dep{name:"kaspa_body"}' not in ps and 'Dep{name:"kaspa_txcodec"}' not in ps
 assert ps.endswith(']}');pkg.write_text(ps[:-2]+',Dep{name:"kaspa_body"},Dep{name:"kaspa_txcodec"}]}')
 assert not (d/'reorg.blood').exists();shutil.copyfile(H/'reorg.blood',d/'reorg.blood')
 print('isolated retained 25 opaque private receipts',hashlib.sha256(f.read_bytes()).hexdigest(),'reorg',hashlib.sha256((d/'reorg.blood').read_bytes()).hexdigest())
 return d
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('workspace',type=Path);a=p.parse_args();overlay(a.workspace)
