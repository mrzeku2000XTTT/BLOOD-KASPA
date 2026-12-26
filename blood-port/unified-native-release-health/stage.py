#!/usr/bin/env python3
"""Add release/version/health *recorded receipt projection* to the exact
prior actual native unified CLI. Preserve existing status entry semantics."""
from pathlib import Path
import argparse,hashlib,shutil
D=Path(__file__).resolve().parent;P=D.parent;S=P/'unified-native-readiness-status'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root,record=False):
 assert sha(S/'PACKAGE-SHA256.txt')=='f4d2fb85401c451fde10f093b95ac04aea33abe65f9e3b13e937936af9bb0c52'
 for l in (S/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=l.split('  ');assert sha(S/n)==h,n
 root.mkdir()
 for n in ('status.blood','package.blood'):shutil.copyfile(S/n,root/n)
 shutil.copyfile(D/'release_health.blood',root/'release_health.blood')
 f=root/'status.blood';s=f.read_text();a='pub fn main()->u8{provide{std.sys.Host}{run()}}';b='pub fn main()->u8{provide{std.sys.Host}{if std.sys.Env.arg(0)==.Some("version"){release_version_command()}else if std.sys.Env.arg(0)==.Some("release-health"){release_health_command()}else{run()}}}'
 assert s.count(a)==1;f.write_text(s.replace(a,b))
 t=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());out=D/'STAGED-SHA256.txt'
 if record:out.write_text(t)
 else:assert out.read_text()==t
 print('Exact existing native status + release interface stage',len(t.splitlines()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--record',action='store_true');o=a.parse_args();stage(o.stage,o.record)
