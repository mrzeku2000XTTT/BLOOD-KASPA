#!/usr/bin/env python3
"""Deterministically derive larger capacity on the exact previously tested depth algorithm."""
import argparse,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN='c9d30008bafb7d9956a8d49216c8d208b955718681a9a4563ace8c5d4ae2d90c'
COLOR='935754914b47713b25c3bcc37b37d3bb7cab563e50a2e59db4b161d8bc2304b8'
def source(repo):
 p=repo/'next-tn10-block-depth-admission-gate/depth.blood';b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==PIN
 q=repo/'scalable-pruning-proof-context/coloring.blood';assert hashlib.sha256(q.read_bytes()).hexdigest()==COLOR
 # Keep entire exact function bodies; only namespace/type, documented
 # capacity and two declaration types unrelated to this new replay change.
 s=b.decode().split('priv fn archive_pin()',1)[0];s=s.replace('namespace kaspa.tn10_depth_gate','namespace kaspa.header_first_depth',1).replace('kaspa.ghostdag_archive','kaspa.fullarchive_ghostdag').replace('n>512','n>693',1)
 s='\n'.join(l for l in s.split('\n')if not l.startswith(('pub struct ArchiveReview{','pub struct ArchiveReceipt{','pub struct CurrentWait{')))
 return s.encode()
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--check',action='store_true');a=p.parse_args();v=source(a.repo);q=HERE/'depth_core.blood'
 if a.check:assert q.read_bytes()==v
 else:
  if q.exists():assert q.read_bytes()==v,'refuse overwrite different source'
  else:q.write_bytes(v)
 print('unchanged depth algorithm with exact scalable GHOSTDAG and capacity693',hashlib.sha256(v).hexdigest())
if __name__=='__main__':main()
