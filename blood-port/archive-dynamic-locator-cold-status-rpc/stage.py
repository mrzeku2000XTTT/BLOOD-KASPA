"""Pinned original cold reader with only a new local read-only status entry."""
from pathlib import Path
import argparse,hashlib,shutil
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--cold-stage',type=Path,required=True);p.add_argument('--joint-package',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();M=a.repo.resolve()/'blood-port';C=a.cold_stage.resolve();J=(a.joint_package or M/'archive-dynamic-locator-joint').resolve();W=a.out.resolve();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(r):return ''.join(f'{sha(f)}  {f.relative_to(r)}\n'for f in sorted(r.rglob('*'))if f.is_file())
assert sha(J/'COLD-STAGED-SHA256.txt')=='f8c1f5a6748a994542766b5e0f25fce10b73dcaf4dadcb4a54c8b4ad77a9b5bd';assert ledger(C)==(J/'COLD-STAGED-SHA256.txt').read_text();shutil.copytree(C,W);z=W/'dynamic-receiver'
# Preserve actual existing cold query tape parser, no general command or write.
f=z/'entry.blood';s=f.read_text();cut=s.index('priv fn qhex(');f.write_text(s[:cut].replace('qnum(', 'cqnum('))
q=M/'archive-dynamic-joint-rpc/query.blood';assert sha(q)=='31678e1e93f175250c60e1fecd4205bb047441ae0e5abfe88c0b31755aeed991';s=q.read_text();start=s.index('priv struct QView');end=s.index('@derive(Copy,Eq)',start);s=s[:start]+s[end:];s=s[:s.index('priv fn qdigit(')]+s[s.index('priv fn qwrap('):s.index('// Upstream ToRpcHex')];s=s.replace('priv struct QOp{hash:Vec<u8>,large:bool,confirmation:bool}\n','');(z/'rpc_wire.blood').write_text(s)
q=M/'archive-dynamic-joint-rpc-stats/stats.blood';assert sha(q)=='76dcf861f66c466d7c9ce44c504e392eda72eef8cf8f8b0a792040ffce21261a';s=q.read_text();parse=s[s.index('priv fn qstats_parse('):s.index('// Pinned estimate_block_count')];q=M/'archive-dynamic-joint-rpc/service.blood';assert sha(q)=='d2c1f27183f6d7191b19a2ed22ecb230afef38384a581bc350369f0a2ef01aad';s=q.read_text();wait=s[s.index('priv fn qwait('):s.index('priv fn qview(')];(z/'rpc_helpers.blood').write_text('namespace kaspa.archive_dynamic\n'+parse+wait)
shutil.copyfile(H/'status.blood',z/'status.blood');f=z/'package.blood';s=f.read_text();old='caps:[.Fs,.Stdio,.Env],deps:[';assert s.count(old)==1;s=s.replace(old,'caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio,.Env],deps:[Dep{name:"grpc",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},');f.write_text(s)
for f in z.glob('*.blood'):
 s=f.read_text();assert 'joint_commit(' not in s and 'joint_stage(' not in s and 'grpc.Channel' not in s and 'write_durable(' not in s,f
text=ledger(W)
assert text==(H/'STAGED-SHA256.txt').read_text()
print('Exact 456 prior cold sources, private status entry and official wire helpers; total',len(text.splitlines()),'staged files')
