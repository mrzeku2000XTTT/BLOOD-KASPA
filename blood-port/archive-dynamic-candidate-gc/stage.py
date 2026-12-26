#!/usr/bin/env python3
"""Freeze prior candidate replay and remove its writer entry; GC only."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;C=P/'archive-dynamic-candidate-journal';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,net,smt,record=False):
 for l in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=l.split('  ');assert sha(P/n)==d,n
 runpy.run_path(str(C/'stage.py'),run_name='prior_candidate_stage')['stage'](root,net,smt,False)
 r=root/'dynamic-receiver';f=r/'entry.blood';s=f.read_text()
 a=s.index('priv fn c_hex');b=s.index('priv fn c_report_json',a);c=s.index('priv fn c_label',b);d=s.index('priv fn c_emit',c)
 (r/'gc_cli_helpers.blood').write_text('namespace kaspa.archive_dynamic\n'+s[a:b]+s[c:d])
 shutil.copyfile(H/'entry.blood',f);shutil.copyfile(H/'gc.blood',r/'gc.blood')
 f=r/'disk.blood';s=f.read_text();a=s.index('priv fn c_stable');b=s.index('priv fn c_active',a);s=s[:a]+s[b:];s=s[:s.index('pub fn candidate_plan_digest')];f.write_text(s)
 txt=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt'
 if record:p.write_text(txt)
 else:assert p.read_text()==txt
 print('Exact private candidate GC staged sources',len(txt.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('stage','net','smt'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--record',action='store_true');o=a.parse_args()
 for p in (o.stage,o.net,o.smt):p.mkdir()
 stage(o.stage,o.net,o.smt,o.record)
