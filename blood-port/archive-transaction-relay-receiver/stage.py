#!/usr/bin/env python3
"""Add independent recipient-side archive validation to exact prior relay stage."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-transaction-relay-loopback';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def stage(root):
 assert sha(OLD/'SOURCE-SHA256.txt')=='bbc74c615ec946d380a8eb824f2548140b3df65a7c8089b3ac02dab73294f002'
 assert sha(OLD/'STAGED-SHA256.txt')=='1d1a345f070598e0143c40eca4b7221c725e0aebe5a795e5c07e84f89749404c'
 for l in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage.py'),run_name='receiver_prior')['stage'](root)==(OLD/'STAGED-SHA256.txt').read_text()
 for n in ('receiver.blood','receiver_fixture.blood','receiver_entry.blood','receiver_tests.blood'):shutil.copyfile(H/n,root/'mempool'/n)
 m=root/'mempool/main.blood';x=m.read_text()
 def update(a,b):
  nonlocal x
  assert x.count(a)==1,a
  x=x.replace(a,b)
 # Transport unchanged except fixture-mode batch size/selection at the
 # application layer. Normal modes use exact same ready-set server.
 update('plan:ArchiveRelay,p:u32,stage:u8','plan:ArchiveRelay,mode:str,p:u32,stage:u8')
 update('h.stage!=7||h.sent!=5','h.stage!=7||h.sent!=receiver_fixture_ids(h.mode).len()')
 update('call.send_message(w)?;h.stage=6;return','if h.mode=="nonready"{call.send_message(receiver_fixture_inventory(h.mode))?}else{call.send_message(w)?};h.stage=6;return')
 update('if res.len()!=5{fail grpc.Status.invalid_argument("only five-ID fixture request supported")}','if raw!=receiver_fixture_request(h.mode)||res.len()!=receiver_fixture_ids(h.mode).len(){fail grpc.Status.invalid_argument("exact recipient fixture request required")}\n  if h.mode=="nonready"{res[0]=relay_fixture_txs()[3].clone()}')
 update('RelayHandler{plan:move plan,p:p}','RelayHandler{plan:move plan,mode:mode.clone(),p:p}')
 update('if mode=="duplicate"{if !end.rejected||end.sent!=0||end.request!=relay_fixture_bad_request(){return 1}}\n else{if end.rejected||end.sent!=5||end.stage!=8||end.request!=relay_fixture_request(){return 1}}','if end.rejected||end.sent!=receiver_fixture_ids(mode).len()||end.stage!=8||end.request!=receiver_fixture_request(mode){return 1}')
 update('priv fn relay_exchange(mut ch:grpc.Channel,mode:str,p:u32)->bool needs {std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Stdio}','priv fn relay_exchange(mut ch:grpc.Channel,mode:str,p:u32,local:ArchiveMemSession,path:str)->bool needs {std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Stdio,std.sys.Fs}')
 # Reuse actual handshake/Pong, replace only prior fixture read-only receive
 # with the independent recipient pipeline after the handshake.
 i=x.index(' let after=mode!="before"',x.index('priv fn relay_exchange('));end=x.index('\npriv fn relay_port',i)
 x=x[:i]+' receiver_transcript(mut ch,tx,rx,mode,local,path)?\n}\n'+x[end:]
 update('priv fn relay_client(port:u16,mode:str,p:u32)->u8 needs {std.sys.Net','priv fn relay_client(port:u16,mode:str,p:u32,path:str)->u8 needs {std.sys.Fs,std.sys.Net')
 update(' let ch:grpc.Channel=try{let cfg=grpc.ChannelConfig',' let .Some(local)=receiver_boot(path,mode) else{std.sys.Stdio.eprintln("recipient archive state refused");return 1}\n let ch:grpc.Channel=try{let cfg=grpc.ChannelConfig')
 update('relay_exchange(mut ch,mode,p)?','relay_exchange(mut ch,mode,p,local,path)?')
 update('if std.sys.Env.arg(3).is_some()||(mode!="before"&&mode!="after"&&mode!="duplicate"){return 3}','if mode!="before"&&mode!="after"&&mode!="nonready"{return 3}\n if op=="server"&&std.sys.Env.arg(3).is_some(){return 3}\n if op=="client"&&(std.sys.Env.arg(3).is_none()||std.sys.Env.arg(4).is_some()){return 3}')
 update('relay_client(port,mode,p)?','let .Some(path)=std.sys.Env.arg(3) else{return 3};relay_client(port,mode,p,path)?')
 m.write_text(x)
 return ''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged source',len(v.splitlines()),flush=True)
