#!/usr/bin/env python3
"""Compose actual prior recipient and structural RPC without prior edits."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,sys
H=Path(__file__).resolve().parent;P=H.parent;OLD=P/'archive-transaction-relay-receiver';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
CAP='.Clock,.Env,.Fs,.Net,.Process,.Random,.Scheduler,.Stdio'
def stage(root):
 assert sha(OLD/'SOURCE-SHA256.txt')=='f507b8400d32b2bc763ff85f901b5627ed116d958527a68216f081dc37aabd89'
 assert sha(OLD/'STAGED-SHA256.txt')=='3ed259947c99326254b1f90834693147cfc3589135ba04707036d907f904e646'
 for line in (OLD/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=line.split('  ');assert sha(OLD/n)==h,n
 assert runpy.run_path(str(OLD/'stage.py'),run_name='rpc_prior_receiver')['stage'](root)==(OLD/'STAGED-SHA256.txt').read_text()
 sources={
 P/'tn10-wallet-index-rpc/app/index_rpc.blood':'8c122d77608a64853c679b4d50a337274e218008a91bf995413963fa3136f50b',
 P/'tn10-mempool-readonly-rpc/app/mempool_queries.blood':'3ac0b68d6e7d8b5a5131b8d1900c45dfbe6e0c5c34772741f91b33f343000d3e',
 P/'tn10-mempool-readonly-rpc/archive-fixture/fixture_pool_view.blood':'c9cf1b1d6ba7e017bd14fac423265441d10c10a1d2f1ccbd1745b5bbc0452374',
 P/'tn10-mempool-readonly-rpc/archive-fixture/fixture_entry_wire.blood':'ecb032b711cffff4426a5e17e07aee21eb5bca2a5bc03a3f48f2328a5593e632',
 P/'rpc-transaction-admission/package.blood':'817d449a081ef25f523214ae795d96eba97f66f0416b1444eb3687a6ccf6cab1',
 P/'rpc-transaction-admission/rpc.blood':'c22d32154fe42f6f52af6963ad1e7424ee0450831952d6c6a3f673e9c20c4806'}
 for p,h in sources.items():assert sha(p)==h,p
 mem=root/'mempool'
 shutil.copyfile(H/'snapshot.blood',mem/'snapshot.blood')
 shutil.copyfile(P/'tn10-mempool-readonly-rpc/archive-fixture/fixture_pool_view.blood',mem/'fixture_pool_view.blood')
 # Same verified handshake + incoming transcript/restore. Expose the already
 # returned sealed Session, rather than discarding it as previous driver did.
 # The prior branch transition test is not replayed here: root remains fixed
 # for the live read-only query. No altered transaction validation.
 e=mem/'receiver_entry.blood';x=e.read_text()
 i=x.index('// Actual locally received');j=x.index('priv fn receiver_transcript',i)
 x=x[:i]+x[j:]
 i=x.index('priv fn receiver_transcript');a=x[:i];b=x[i:]
 assert b.count(')->bool')==1
 b=b.replace(')->bool',')->Option<ArchiveMemSession>',1).replace('return false','return .None')
 old=' if mode=="before"{return receiver_recheck_received(cold,path,received)?}\n true'
 assert b.count(old)==1
 b=b.replace(old,' .Some(move cold)')
 e.write_text(a+b)
 m=mem/'main.blood';x=m.read_text();old='priv fn relay_exchange(mut ch:grpc.Channel,mode:str,p:u32,local:ArchiveMemSession,path:str)->bool'
 assert x.count(old)==1
 i=x.index(old);j=x.index('priv fn relay_port',i)
 x=x[:i]+x[i:j].replace(old,old.replace('->bool','->Option<ArchiveMemSession>')).replace('return false','return .None')
 x+='''
pub fn archive_rpc_producer(path:str,mode:str)->u8 needs {std.sys.Fs,std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Process,std.sys.Stdio} fails {std.sys.IoError}{
 if mode!="before"&&mode!="after"&&mode!="nonready"{return 3}
 let p:u32=if mode=="before"{10}else{11};relay_serve(path,mode,p)?
}
pub fn archive_rpc_ingress(port:u16,mode:str,path:str)->Option<ArchiveMemSession> needs {std.sys.Fs,std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Random,http.HostLookup,std.sys.Stdio,std.sys.Process}{
 if mode!="before"&&mode!="after"&&mode!="nonready"{return .None}
 let p:u32=if mode=="before"{10}else{11}
 let .Some(local)=receiver_boot(path,mode) else{std.sys.Stdio.eprintln("recipient archive state refused");return .None}
 let ch:grpc.Channel=try{let cfg=grpc.ChannelConfig.cleartext("127.0.0.1",port)?.with_private_ips().with_connect_timeout_ms(2000).with_default_timeout_ms(30000).with_envelope_limits(relay_limits()).with_queue_limits(16,65536);grpc.Channel.open(move cfg)?}catch{e=>{std.sys.Stdio.eprintln("archive relay transport: $e");return .None}}
 let outcome=try{relay_exchange(mut ch,mode,p,local,path)?}catch{grpc.Status{message,..}=>{std.sys.Stdio.eprintln("archive relay exchange: ${message}");.None},e=>{std.sys.Stdio.eprintln("archive relay IO: $e");.None}}
 grpc.Channel.close(move ch);move outcome
}
'''
 m.write_text(x)
 k=mem/'package.blood';x=k.read_text();assert x.count('entry:"kaspa.mempool_validation.main",')==1;k.write_text(x.replace('entry:"kaspa.mempool_validation.main",',''))
 # Reuse byte-exact transaction codec and prior offline structural projection.
 codec=root/'rpc-tx';codec.mkdir()
 shutil.copyfile(P/'rpc-transaction-admission/rpc.blood',codec/'rpc.blood')
 shutil.copyfile(P/'tn10-mempool-readonly-rpc/archive-fixture/fixture_entry_wire.blood',codec/'fixture_entry_wire.blood')
 x=(P/'rpc-transaction-admission/package.blood').read_text()
 x=x.replace('caps:[]','caps:['+CAP+']',1).replace('Dep{name:"kaspa_mempool_validation"}','Dep{name:"kaspa_mempool_validation",caps:['+CAP+']}')
 (codec/'package.blood').write_text(x)
 app=root/'rpc-node';app.mkdir()
 for n in ('queries.blood','service.blood','rpc_tests.blood'):shutil.copyfile(H/n,app/n)
 # Exact already verified parser pieces, only namespace rebinding. No need
 # for unrelated current wallet/mining authority issuer in archival process.
 x=(P/'tn10-wallet-index-rpc/app/index_rpc.blood').read_text()
 y=(P/'tn10-mempool-readonly-rpc/app/mempool_queries.blood').read_text()
 parser='namespace kaspa.archive_mempool_rpc\n'+x[x.index('pub const MAX_PAYLOAD'):x.index('@derive(Copy,Eq)\npub enum Method')]
 parser+=x[x.index('@derive(Copy,Eq)\npub enum Error'):x.index('pub struct Inspection')]
 parser+=x[x.index('@derive(Copy)\npriv struct Var'):x.index('pub fn method(')]
 parser+=x[x.index('priv fn v('):x.index('priv fn address(')]
 parser+=x[x.index('priv fn hex_value('):x.index('priv fn outpoint(')]
 parser+=x[x.index('priv fn put('):x.index('priv fn error_wire(')]
 parser+=y[y.index('@derive(Copy,Eq)\npub enum MempoolMethod'):y.index('pub fn handle_mempool(')]
 (app/'prior_parser.blood').write_text(parser)
 (app/'package.blood').write_text('Package{name:"kaspa_archive_mempool_rpc",src:".",entry:"kaspa.archive_mempool_rpc.main",caps:['+CAP+'],deps:[Dep{name:"kaspa_mempool_validation",caps:['+CAP+']},Dep{name:"kaspa_rpc_transaction_admission",caps:['+CAP+']},Dep{name:"grpc",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]},Dep{name:"http",caps:[.Clock,.Fs,.Net,.Process,.Random,.Scheduler]}]}\n')
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0]);members+=['rpc-tx','rpc-node']
 w.write_text('Workspace {members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 return ''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();o.stage.mkdir(parents=True,exist_ok=True);v=stage(o.stage)
 if o.write_pins:(H/'STAGED-SHA256.txt').write_text(v)
 else:assert v==(H/'STAGED-SHA256.txt').read_text()
 print('exact staged source files',len(v.splitlines()),flush=True)
