#!/usr/bin/env python3
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;R=P/'archive-dynamic-restart-resume';A=P/'peer-discovery-reconnect-loopback';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def replace(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
def sources(write=False):
 fs=[]
 for a,pin in ((R,'ae11e1cf79fd7f75dc16411c5522ef2c700fc04e5e096cc6863f126cb271fb7c'),(A,'5f16d105809c711aa474ae98de8ebdb9703d58363a20a4beffe5da82a6f6bd2c')):
  assert sha(a/'PACKAGE-SHA256.txt')==pin;fs.append(a/'PACKAGE-SHA256.txt')
  for line in (a/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');p=a/n;assert sha(p)==h;fs.append(p)
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact frozen address discovery and durable restart source/receipt pins',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(R/'stage.py'),run_name='frozen_restart_stage');m['sources'](False);m['stage'](root,net,smt,False)
 r=root/'dynamic-receiver'
 for n in ('addresses.blood','discovery_wire.blood','discovery_server.blood','discovery_client.blood','address_tests.blood'):shutil.copyfile(A/'app'/n,r/n)
 shutil.copyfile(D/'app/discovered_restart.blood',r/'discovered_restart.blood')
 f=r/'discovery_client.blood';s=f.read_text();s=s[:s.index('priv fn discovery_run(')];f.write_text(s)
 f=r/'discovery_server.blood';s=f.read_text();s=replace(s,'CASES:u64=13','CASES:u64=17');s=replace(s,'if k<4{return wire_addresses([a])}','if k<8{return wire_addresses([a])}\n let mode=k-4')
 a=s.index(' let mode=k-4');b=s.index('\n .None\n}',a);s=s[:a]+s[a:b].replace('k==','mode==')+s[b:];f.write_text(s)
 f=r/'restart.blood';s=f.read_text()
 s=replace(s,'priv fn seed_run(p:u16,l:Local,prefix:str,hold:bool)','priv fn seed_run(seed:u16,protocol:u32,l:Local,prefix:str,hold:bool)')
 s=replace(s,' let ch=open_channel(p)?;let r=try{seed_transport',' let .Ok(manager)=discover(seed,protocol) else{return 2};let .Some(p)=learned(mut manager,"seed")? else{return 2}\n let ch=open_channel(p)?;let r=try{seed_transport')
 s=replace(s,' let .Ok(s)=r else{return 2};let b=anchor',' let .Ok(s)=r else{return 2};if !metadata_result(mut manager,p,.Unavailable,"seed")?{return 2};let b=anchor')
 s=replace(s,'priv fn resume_run(p:u16,l:Local,prefix:str,pin:[u8],anchor_pin:[u8],mode:str)','priv fn resume_run(seed:u16,protocol:u32,l:Local,prefix:str,pin:[u8],anchor_pin:[u8],mode:str)')
 s=replace(s,' let ch=open_channel(p)?;let r=try{reconnect_exchange',''' let d=discover(seed,protocol)
 if d is .Err(e){if !policy_expected(mode,e){return 2};mark("RESTART DISCOVERY POLICY REFUSED mode=${mode} error=${label(e)} archiveDial=false candidateAuthority=false PID ${std.sys.Process.pid()}\\n")?;if candidate_reopen(prefix,l,pin).is_err(){return 2};return 0}
 let .Ok(manager)=d else{return 2};if is_policy_mode(mode){return 1};let .Some(p)=learned(mut manager,"resume")? else{return 2}
 let ch=open_channel(p)?;let r=try{reconnect_exchange''')
 s=replace(s,' if candidate_reopen(prefix,l,pin).is_err(){return 2}\n if r is .Complete{',' if candidate_reopen(prefix,l,pin).is_err(){return 2}\n let out=if r is .Complete{kaspa.peer_addresses.Outcome.Complete}else if r is .Interrupted{kaspa.peer_addresses.Outcome.Unavailable}else{kaspa.peer_addresses.Outcome.Rejected};if !metadata_result(mut manager,p,out,"resume")?{return 2}\n if r is .Complete{')
 # Every CLI gets only the discovery seed port, local protocol and local path.
 a=s.index('priv fn restart_main(');s=s[:a]+'''priv fn restart_main()->u8 needs {std.sys.Env,std.sys.Fs,std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Random,http.HostLookup,std.sys.Stdio,std.sys.Process} fails {grpc.Status,std.sys.IoError}{
 let .Some(action)=std.sys.Env.arg(0) else{return 3};let .Some(port_text)=std.sys.Env.arg(1) else{return 3};let .Some(v)=std.sys.Env.arg(2) else{return 3};let .Some(local)=std.sys.Env.arg(3) else{return 3};let .Some(prefix)=std.sys.Env.arg(4) else{return 3};let .Some(seed)=port(port_text) else{return 3};let protocol:u32=if v=="10"{10}else if v=="11"{11}else{return 3}
 let .Ok(raw)=c_read(local,MAX_SOURCE) else{return 2};let .Ok(l)=open_local(raw) else{return 2}
 if action=="seed"||action=="seed-hold"{if std.sys.Env.arg(5)!=.Some("--archive-candidate-only")||std.sys.Env.arg(6).is_some(){return 3};return seed_run(seed,protocol,l,prefix,action=="seed-hold")?}
 if action!="resume"{return 3}
 let .Some(pin)=std.sys.Env.arg(5) else{return 3};let .Some(a)=std.sys.Env.arg(6) else{return 3};let .Some(mode)=std.sys.Env.arg(7) else{return 3};if std.sys.Env.arg(8)!=.Some("--archive-candidate-only")||std.sys.Env.arg(9).is_some()||(mode!="full"&&mode!="stale-route"&&mode!="duplicate-body"&&mode!="exhausted"&&!is_policy_mode(mode)){return 3}
 let .Some(x)=hex_pin(pin) else{return 3};let .Some(y)=hex_pin(a) else{return 3};resume_run(seed,protocol,l,prefix,x,y,mode)?
}
pub fn main()->u8 needs {std.sys.Env}{provide{http.LiteralLookup,std.sys.Host}{try{restart_main()?}catch{grpc.Status{message,..}=>{std.sys.Stdio.eprintln("restart grpc: ${message}");1},e=>{std.sys.Stdio.eprintln("restart I/O: $e");1}}}}
'''
 f.write_text(s)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact staged discovered durable restart native sources',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
