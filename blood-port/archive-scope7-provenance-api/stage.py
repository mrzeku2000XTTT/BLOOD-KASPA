#!/usr/bin/env python3
"""Small additive no-network/no-writer scope7 coordinator adapter."""
import argparse,hashlib,shutil
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;C=P/'archive-scope7-cold-inverse';Q=P/'archive-scope7-cold-rpc'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(root):return ''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file())
def stage(base,root,write=False):
 assert sha(C/'PACKAGE-SHA256.txt')=='1c66d9bfc3d2802e86f66647b7a426c5c53b941672feee44dd89bf7ada7ab107'
 assert sha(Q/'PACKAGE-SHA256.txt')=='102ad085d25278020481b1a50ef2f916caec7b7ee2ecf24cc5c0355e552e85bf'
 assert sha(C/'COLD-STAGED-SHA256.txt')=='a3e4f6fb9cd6f914e95a9ad01dd760625a133762695b618ac1c2301da1c01325' and ledger(base)==(C/'COLD-STAGED-SHA256.txt').read_text()
 assert sha(Q/'cold_audit.blood')=='5bb8b3d6353bf255d3cef90d6a80f57e86e35c4a792400379c55d04a139102a6'
 shutil.copytree(base,root);r=root/'dynamic-receiver'
 shutil.copyfile(Q/'cold_audit.blood',r/'cold_audit.blood')
 for a,b in [('provenance.blood','provenance.blood'),('provenance_tests.blood','provenance_tests.blood'),('entry.blood','cold_entry.blood')]:shutil.copyfile(D/a,r/b)
 # Remove scope7 historical inverse/writer itself; the coordinator only reads.
 (r/'inverse.blood').unlink()
 f=r/'joint_storage_map.blood';s=f.read_text();a=s.index('priv fn joint_stage(');b=s.index('pub fn joint_archive_view(');f.write_text(s[:a]+s[b:])
 f=r/'joint_storage_disk.blood';s=f.read_text();a=s.index('priv fn immutable(');b=s.index('priv fn load(');f.write_text(s[:a]+s[b:])
 f=r/'disk.blood';s=f.read_text();a=s.index('priv fn c_stable(');b=s.index('priv fn c_pointer(');s=s[:a]+s[b:];s=s[:s.index('priv fn c_plan(')];f.write_text(s)
 for f in r.glob('*.blood'):
  s=f.read_text()
  for bad in ('write_durable(','joint_commit(','grpc.Channel','std.sys.Net','pub struct SparseMixedEvidence','pub struct Acquired','priv fn cold_commit('):assert bad not in s,(f,bad)
 t=ledger(root);o=D/'STAGED-SHA256.txt'
 if write:o.write_text(t)
 else:assert o.read_text()==t
 print(len(t.splitlines()),'exact scope7 staged coordinator files')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--base',type=Path,required=True);a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();stage(o.base,o.stage,o.write_pins)
