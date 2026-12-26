#!/usr/bin/env python3
"""Add scope5 state and client route to exact frozen prior p602 receiver stage."""
from pathlib import Path
import hashlib,sys,runpy,shutil,argparse
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def repl(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def stage(root,net,smt,p602,record=False):
 prior=P/'archive-p602-ordinary-replay';m=exact(prior/'PACKAGE-SHA256.txt','1781e3b3b9e4475c440a6a1b560c68fee32e73980f507dc44d94eb6a1a99a8be')
 for l in m.read_text().splitlines():d,f=l.split('  ');exact(prior/f,d)
 runpy.run_path(str(prior/'stage.py'),run_name='prior_p602_ordinary')['stage'](root,net,smt,p602,False)
 # Preserve all validation; retain opaque actual already verified rows for
 # newly authorized archival persistence. No separate replay or input rows.
 f=exact(root/'p602-ordinary/state.blood','f0e31258c8a935b4fe685ffe785bfbe8c1b47f59664b3b2ab36bb110eb7d8576');s=f.read_text();s=repl(s,'pub struct StateProof{priv report:StateReport}','pub struct StateProof{priv report:StateReport,priv point_rows:Vec<kaspa.utxostate.Record>,priv high_rows:Vec<kaspa.utxostate.Record>}');s=repl(s,'.Ok(StateProof{report:StateReport{','.Ok(StateProof{point_rows:kaspa.archive_advance.snapshot_rows(s),high_rows:hrows.clone(),report:StateReport{');s+='\n// Read-only verified original archive state; no live admission capability.\npub fn archived_point_rows(p:StateProof)->Vec<kaspa.utxostate.Record>{p.point_rows.clone()}\npub fn archived_high_rows(p:StateProof)->Vec<kaspa.utxostate.Record>{p.high_rows.clone()}\n';f.write_text(s)
 f=exact(root/'shards/shards.blood','794037f1c0aca889fb5825eddfcd35aa19efab94f43a3f9db22bd8551460b341');s=f.read_text();s=repl(s,'(scope!=1&&scope!=2&&scope!=3)||(scope==3&&row!=206&&row!=320)','(scope!=1&&scope!=2&&scope!=3&&scope!=5)||(scope==3&&row!=206&&row!=320)||(scope==5&&!(((rev==0||rev==2)&&row==602)||(rev==1&&row==657)))');s=repl(s,'        if !check_delta(w,next){return .Err(.Root)}','        if w.scope==5&&!((m.revision==0&&w.row==602&&next.row==657)||(m.revision==1&&w.row==657&&next.row==602)){return .Err(.Authority)}\n        if !check_delta(w,next){return .Err(.Root)}');s=repl(s,'    let objects:Vec<Vec<u8>>=[];let images:Vec<Vec<u8>>=[];let entries:Vec<Entry>=[]','    if next.scope==5&&!(((rev==0||rev==2)&&next.row==602)||(rev==1&&next.row==657)){return .Err(.Authority)}\n    let objects:Vec<Vec<u8>>=[];let images:Vec<Vec<u8>>=[];let entries:Vec<Entry>=[]');f.write_text(s)
 f=exact(root/'shards/package.blood','fed6912ee41dda2fe50c652381f09a51f2f6d56b56afdfc58dc7222fd8845eaa');s=repl(f.read_text(),'deps:[Dep{name:"kaspa_archive_ibd_proof_backed_replay"}','deps:[Dep{name:"kaspa_archive_p602_ordinary"},Dep{name:"kaspa_archive_ibd_proof_backed_replay"}');f.write_text(s);shutil.copyfile(H/'checkpoint.blood',root/'shards/p602_checkpoint.blood');shutil.copyfile(H/'controls.blood',root/'shards/p602_tests.blood')
 f=exact(root/'p602-client/package.blood','a20d1353c6c92dba6caa1e76ac7a5c4b9eb3f1de390d277d2dd06c39679cfb78');f.write_text(repl(f.read_text(),'Dep{name:"kaspa_archive_p602_ordinary"}','Dep{name:"kaspa_archive_p602_ordinary"},Dep{name:"kaspa_archive_sharded_state",caps:[.Fs]}'))
 f=exact(root/'p602-client/client.blood','825de35b6584cb6886e8a53499f4ca6594744113f7792f7583dce17b53f37c63');s=f.read_text();s=s.replace('mode:str,local:[u8])->bool needs {std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Stdio}','mode:str,local:[u8],prefix:str)->bool needs {std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Stdio,std.sys.Fs}');s=repl(s,'if mode!="full"{return false}','if mode!="run"&&mode!="seed-stage"&&mode!="status"&&mode!="reverse"{return false}');s=repl(s,'    true\n}\npriv fn exchange','    durable(proof,mode,prefix)?\n}\npriv fn exchange');s=repl(s,'mode:str,plan:kaspa.archive_p602_complete.Prepared,local:[u8])->bool needs {std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Stdio}','mode:str,plan:kaspa.archive_p602_complete.Prepared,local:[u8],prefix:str)->bool needs {std.sys.Net,std.sys.Poll,std.sys.Clock,std.sys.Stdio,std.sys.Fs}');s=repl(s,'transcript(mut ch,tx,rx,plan,p,mode,local)?','transcript(mut ch,tx,rx,plan,p,mode,local,prefix)?');s=repl(s,'headers:str,meta:str,local:str}','headers:str,meta:str,local:str,prefix:str}');s=repl(s,'exchange(mut ch,p,mode,plan,l)?','exchange(mut ch,p,mode,plan,l,files.prefix)?');s=repl(s,'    if std.sys.Env.arg(8).is_some()||(mode!="full"&&mode!="early"){return 3};','    let .Some(prefix)=std.sys.Env.arg(8) else{return 3};\n    if std.sys.Env.arg(9)!=.Some("--archive-skip-pow-only")||std.sys.Env.arg(10).is_some()||prefix.len()==0||prefix.len()>2048||(mode!="run"&&mode!="seed-stage"&&mode!="status"&&mode!="reverse"&&mode!="early"){return 3};');s=repl(s,'headers:h,meta:m,local:l}','headers:h,meta:m,local:l,prefix:prefix}');f.write_text(s);shutil.copyfile(H/'route.blood',root/'p602-client/route.blood')
 ledger=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*'))if x.is_file());p=H/'STAGED-SHA256.txt'
 if record:p.write_text(ledger)
 else:assert p.read_text()==ledger,'staged mismatch'
 print('Exact staged p602 durable source files',len(ledger.splitlines()))
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('stage','network-stage','smt-stage','p602-stage'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--record',action='store_true');o=a.parse_args()
 for d in (o.stage,o.network_stage,o.smt_stage,o.p602_stage):d.mkdir()
 stage(o.stage,o.network_stage,o.smt_stage,o.p602_stage,o.record)
