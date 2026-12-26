#!/usr/bin/env python3
"""Exact previous live SMT + read-only state reader; additive staged handoff."""
from pathlib import Path
import argparse,hashlib,json,sys,shutil,runpy
D=Path(__file__).resolve().parent;P=D.parent;L=P/'archive-live-smt-ibd-state-loopback';R=P/'archive-live-state-reader';U=P.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
def sources(write=False):
 for line in (L/'PACKAGE-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ');assert sha((L/n).read_bytes())==h,n
 # Reader package uses all source paths relative blood-port; check both ledgers.
 for line in (R/'PACKAGE-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ');assert sha((R/n).read_bytes())==h,n
 for line in (R/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ');assert sha((P/n).read_bytes())==h,n
 fs=[L/n for n in ['PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','ACTUAL-LIVE-SMT-STATE-IBD.json','VERIFICATION.json','stage.py','client/client.blood','client/package.blood','app/smt_state_handoff.blood','generate.py']]+[R/n for n in ['PACKAGE-SHA256.txt','SOURCE-SHA256.txt','STAGED-SHA256.txt','storage_reader.blood','reader_gate.blood','app/query.blood','app/package.blood','verify_reader.py','VERIFICATION.json']]+[P/'archive-live-ibd-state-loopback/app/state_handoff.blood',P/'archive-one-stream-checkpoint-recovery/oracle.py',P/'archive-one-stream-checkpoint-recovery/oracle.json',P/'historical-transaction-replay-later/source-receipt.json']
 text=''.join(f'{sha(f.read_bytes())}  {f.relative_to(U)}\n'for f in sorted(set(fs)));out=D/'SOURCE-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact previous live+reader source pins',flush=True)
def replace_once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(L/'stage.py'),run_name='previous_smt');m['sources'](False);m['stage'](root,net,smt,False)
 # Keep the exact original body of both previously verified gates. Only
 # adapt their successful return to hold an additional sealed read-only
 # value; unchanged original public APIs delegate to the same helper.
 complete=root/'complete';f=complete/'state_handoff.blood';s=f.read_text()
 sig='pub fn apply_live(r:kaspa.archive_complete_ibd.Review,raw:[u8],source:[u8],plan:[u8],local:[u8],paths:LivePaths)->Result<str,Error> needs {std.sys.Fs}'
 s=replace_once(s,sig,sig.replace('pub fn apply_live','priv fn apply_live_checked').replace('Result<str,Error>','Result<AppliedLive,Error>'))
 s=replace_once(s,'.Ok(json_state(c,state_json(d),"none"))','let j=json_state(c,state_json(d),"none")\n .Ok(AppliedLive{complete:move c,anchor:anchor,state:move d,text:j})')
 s+='\n'+sig+'{let a=apply_live_checked(r,raw,source,plan,local,paths)?;.Ok(a.text)}\n';f.write_text(s)
 f=complete/'smt_state_handoff.blood';s=f.read_text()
 sig='pub fn apply_live_smt(r:kaspa.archive_smt_complete.Review,raw:[u8],source:[u8],plan:[u8],local:[u8],paths:LivePaths)->Result<str,Error> needs {std.sys.Fs}'
 s=replace_once(s,sig,sig.replace('pub fn apply_live_smt','priv fn apply_live_smt_checked').replace('Result<str,Error>','Result<AppliedLive,Error>'))
 s=replace_once(s,'apply_live(kaspa.archive_smt_complete.prior_review(r),proj,source,plan,local,paths)','apply_live_checked(kaspa.archive_smt_complete.prior_review(r),proj,source,plan,local,paths)')
 s+='\n'+sig+'{let a=apply_live_smt_checked(r,raw,source,plan,local,paths)?;.Ok(a.text)}\n';f.write_text(s)
 shutil.copyfile(R/'storage_reader.blood',root/'shards/archive_reader.blood');shutil.copyfile(R/'reader_gate.blood',complete/'archive_reader.blood');shutil.copyfile(D/'app/reader_handoff.blood',complete/'reader_handoff.blood')
 dest=root/'reader-cli';dest.mkdir();shutil.copyfile(R/'app/query.blood',dest/'query.blood');shutil.copyfile(R/'app/package.blood',dest/'package.blood');shutil.copyfile(D/'app/query_dispatch.blood',dest/'query_dispatch.blood');shutil.copyfile(R/'app/tests.blood',dest/'tests.blood')
 c=root/'smt-live-client';f=c/'package.blood';s=f.read_text().strip();assert s.endswith(']}');f.write_text(s[:-2]+',Dep{name:"kaspa_archive_live_state_reader",caps:[.Fs,.Env,.Stdio]}]}\n')
 f=c/'client.blood';s=f.read_text();s=replace_once(s,'let x=kaspa.archive_complete.apply_live_smt(r.review,r.raw,a,b,local,','let x=kaspa.archive_complete.apply_live_smt_reader(r.review,r.raw,a,b,local,')
 s=replace_once(s,'let .Ok(j)=x else{std.sys.Stdio.eprintln("native live archive state handoff refused");return 2}\n    mark("LIVE STATE ${j}\\n")?\n    mark("LIVE STATE COMMITTED SAME PID ${std.sys.Process.pid()}\\n")?;0','let .Ok(service)=x else{std.sys.Stdio.eprintln("native live archive state handoff refused");return 2}\n    mark("LIVE STATE ${kaspa.archive_complete.archive_service_text(service)}\\n")?\n    mark("LIVE STATE COMMITTED SAME PID ${std.sys.Process.pid()}\\n")?;serve_archive_state(service)?')
 f.write_text(s);shutil.copyfile(D/'app/rpc_service.blood',c/'rpc_service.blood')
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);members.append('reader-cli');w.write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 text=''.join(f'{sha(f.read_bytes())}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());ledger=D/'STAGED-SHA256.txt'
 if write:ledger.write_text(text)
 else:assert text==ledger.read_text()
 print(len(text.splitlines()),'exact merged staged live+SMT read-only RPC source files',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
