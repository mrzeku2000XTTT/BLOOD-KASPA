#!/usr/bin/env python3
"""Exact frozen native archive graphs; additive distinct p602 ordinary flow."""
from pathlib import Path
import sys,hashlib,shutil,argparse,runpy,re,json
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
B=P/'archive-live-smt-depth-virtual';L=P/'archive-p602-proof-state-loopback';ADV=P/'archive-continuous-pruning-advance'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def manifest(p,h):
 exact(p,h)
 for l in p.read_text().splitlines():
  d,n=l.split('  ');exact(p.parent/n,d)
def replace(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def packages(root):return {re.search(r'name\s*:\s*"([^"]+)"',p.read_text())[1]:p.parent for p in root.rglob('package.blood')}
def prod(d):return {p.name:p for p in d.glob('*.blood')if p.name!='package.blood'and 'test'not in p.name}
def stage(root,net,smt,p602,write=False):
 manifest(B/'SOURCE-SHA256.txt','91e3c87dc39e057099a998ce5a8736c9eee4e038ce5ecaa83ea9f7caff591467')
 manifest(L/'PACKAGE-SHA256.txt','a062912293e8ac8b3638166601dea995b83ce1525011270527d9511ee75578ab')
 v=runpy.run_path(str(B/'stage.py'),run_name='prior_state_runtime');v['stage'](root,net,smt,False)
 v=runpy.run_path(str(L/'stage.py'),run_name='prior_p602_runtime');v['stage'](p602,False)
 a,b=packages(root),packages(p602)
 for k in sorted(set(a)&set(b)):
  aa,bb=prod(a[k]),prod(b[k])
  for f in aa.keys()&bb.keys():assert aa[f].read_bytes()==bb[f].read_bytes(),(k,f)
  extra=bb.keys()-aa.keys()
  assert extra==({'stream.blood'}if k=='kaspa_peer_message_stream'else {'windows.blood','full_projection.blood'}if k=='kaspa_scalable_pruning_proof_context'else set()),(k,extra)
  if k=='kaspa_scalable_pruning_proof_context':
   assert bb['windows.blood'].read_bytes()==(a['kaspa_archive_context_windows']/'windows.blood').read_bytes()
   shutil.copyfile(bb['full_projection.blood'],a[k]/'full_projection.blood')
 assert set(b)-set(a)=={'blood_kaspa_tx_hash_lab','kaspa_archive_p602_bundle','kaspa_archive_p602_client','kaspa_archive_p602_server','kaspa_archive_smt_multi'}
 aa,bb=prod(a['kaspa_txcodec']),prod(b['blood_kaspa_tx_hash_lab']);assert aa.keys()==bb.keys()and all(aa[f].read_bytes()==bb[f].read_bytes()for f in aa)
 # The complete earlier archive state dependency graph is already staged.
 # Add exact bounded native advance replay source only, no duplicate full fixture.
 d=root/'advance657';d.mkdir()
 for n in ('package','continuous','context','windows','coloring','indexed','transactions','archive_roster','archive_ids'):shutil.copyfile(ADV/(n+'.blood'),d/(n+'.blood'))
 for k,n in [('kaspa_archive_p602_bundle','p602-bundle'),('kaspa_archive_smt_multi','p602-multi'),('kaspa_archive_p602_client','p602-client'),('kaspa_archive_p602_server','p602-server')]:shutil.copytree(b[k],root/n)
 shutil.copytree(H/'common',root/'p602-ordinary');v=runpy.run_path(str(H/'ordinary_overlay.py'));(root/'p602-ordinary/wire.blood').write_text(v['build']())
 shutil.copytree(H/'join',root/'p602-join')
 # Staged p602 roles preserve exact previous h2 handshake/draining, only
 # add complete ordinary continuation and independent original supplement.
 p=root/'p602-client/package.blood';s=p.read_text();s=replace(s,'Dep{name:"kaspa_archive_p602_bundle"}','Dep{name:"kaspa_archive_p602_complete"},Dep{name:"kaspa_archive_p602_ordinary"}');p.write_text(s)
 p=exact(root/'p602-client/client.blood','cc2e750ea55c40b9dde14b9f0385b054365a11d56af2058ee7c131a61ea5a0bf');s=p.read_text().replace('kaspa.archive_p602_bundle','kaspa.archive_p602_complete')
 s=replace(s,'p:u32,mode:str)->bool','p:u32,mode:str,local:[u8])->bool')
 old=s[s.index('        // Valid exact point UTXO request'):s.index('        let e:Option<grpc.Status>')]
 s=replace(s,old,'        // Ordinary data cannot precede independently verified p602 snapshot.\n        send(mut ch,tx,kaspa.archive_p602_complete.premature_locator())?\n')
 s=replace(s,'P602 EARLY UTXO REFUSED review=false','P602 EARLY ORDINARY REFUSED review=false')
 old=s[s.index('            if mode=="tamper"'):s.index('            std.sys.Stdio.eprintln("p602 bundle wire refused')]
 s=replace(s,old,'')
 s=replace(s,'for i in 0..260','for i in 0..330')
 old=s[s.index('    if x.proof_frames!=256'):s.index('\n}',s.index('    if x.proof_frames!=256'))]
 new='''    if x.events!=333||x.ordinary_headers!=55||x.ordinary_bodies!=55||x.current_admission||!x.starts_after_snapshot||x.full_state_before_local_supplement{return false}
    grpc.Channel.half_close(mut ch,tx)?;let done=grpc.Channel.recv(mut ch,rx)?;grpc.Channel.release(mut ch,rx);if done.is_some(){return false}
    mark("P602 ORDINARY WIRE COMPLETE transcript=${hex(x.transcript)} point=${hex(x.snapshot.point)} root=${hex(x.snapshot.root)} smt=${hex(x.snapshot.smt_root)} proofs=256 utxo=987 lanes=2 headers=55 bodies=55 events=333 current=false\\n")?
    let result=kaspa.archive_p602_complete.archived_admission(plan,r,local);if result is .Err(e){let label=kaspa.archive_p602_complete.error_label(e);std.sys.Stdio.eprintln("original post-p602 archive context refused: $label");return false};let .Ok(proof)=result else{return false}
    let z=kaspa.archive_p602_ordinary.state_report(proof)
    if !z.complete_archival_gate||z.current_admission_allowed||z.live_state_write_allowed||!z.trusted_missing||!z.independent_original_supplement{return false}
    mark("P602 ARCHIVE STATE identity=${hex(z.identity)} local=${hex(z.local_pin)} low=${hex(z.point_root)} high=${hex(z.high_root)} sequence=${hex(z.high_sequence)} state=${hex(z.high_state)} suffix=${hex(z.suffix_digest)} contexts=${hex(z.context_digest)} count=${z.high_count} localBodies=602 bodies=55 accepted=${z.accepted} own=${z.own} fees=${z.fees} storage=${z.masses[0]} compute=${z.masses[1]} transient=${z.masses[2]} archive=true trustedMissing=true current=false\\n")?
    true'''
 s=replace(s,old,new)
 s=replace(s,'mode:str,plan:kaspa.archive_p602_complete.Prepared)->bool','mode:str,plan:kaspa.archive_p602_complete.Prepared,local:[u8])->bool')
 s=replace(s,'transcript(mut ch,tx,rx,plan,p,mode)?','transcript(mut ch,tx,rx,plan,p,mode,local)?')
 s=replace(s,'mode:str,headers:str,meta:str)->u8','mode:str,source:str,ctx:str,headers:str,meta:str,local:str)->u8')
 old='    let .Some(a)=read(headers) else{return 1};let .Some(b)=read(meta) else{return 1};let .Ok(plan)=kaspa.archive_p602_complete.prepare(a,b) else{std.sys.Stdio.eprintln("independent archive authority refused");return 1}'
 new='    let .Some(a)=read(source) else{return 1};let .Some(b)=read(ctx) else{return 1};let .Some(h)=read(headers) else{return 1};let .Some(m)=read(meta) else{return 1};let .Some(l)=read(local) else{return 1};let .Ok(plan)=kaspa.archive_p602_complete.prepare(a,b,h,m) else{std.sys.Stdio.eprintln("independent archive authority refused");return 1}'
 s=replace(s,old,new)
 s=replace(s,'exchange(mut ch,p,mode,plan)?','exchange(mut ch,p,mode,plan,l)?')
 old='    let .Some(port)=std.sys.Env.arg(0) else{return 3};let .Some(s)=std.sys.Env.arg(1) else{return 3};let .Some(mode)=std.sys.Env.arg(2) else{return 3};let .Some(h)=std.sys.Env.arg(3) else{return 3};let .Some(m)=std.sys.Env.arg(4) else{return 3}'
 new='    let .Some(port)=std.sys.Env.arg(0) else{return 3};let .Some(s)=std.sys.Env.arg(1) else{return 3};let .Some(mode)=std.sys.Env.arg(2) else{return 3};let .Some(a)=std.sys.Env.arg(3) else{return 3};let .Some(b)=std.sys.Env.arg(4) else{return 3};let .Some(h)=std.sys.Env.arg(5) else{return 3};let .Some(m)=std.sys.Env.arg(6) else{return 3};let .Some(l)=std.sys.Env.arg(7) else{return 3}'
 s=replace(s,old,new)
 s=replace(s,'std.sys.Env.arg(5).is_some()||(mode!="full"&&mode!="early"&&mode!="tamper")','std.sys.Env.arg(8).is_some()||(mode!="full"&&mode!="early")')
 s=replace(s,'run(v,p,mode,h,m)?','run(v,p,mode,SourceFiles{source:a,context:b,headers:h,meta:m,local:l})?')
 s=replace(s,'priv fn run(port:u16,p:u32,mode:str,source:str,ctx:str,headers:str,meta:str,local:str)','priv struct SourceFiles{source:str,context:str,headers:str,meta:str,local:str}\npriv fn run(port:u16,p:u32,mode:str,files:SourceFiles)')
 for a,b in [('read(source)','read(files.source)'),('read(ctx)','read(files.context)'),('read(headers)','read(files.headers)'),('read(meta)','read(files.meta)'),('read(local)','read(files.local)')]:s=replace(s,a,b)
 p.write_text(s)
 p=root/'p602-server/package.blood';s=p.read_text();s=replace(s,'Dep{name:"kaspa_archive_p602_bundle"}','Dep{name:"kaspa_archive_p602_complete"}');p.write_text(s)
 p=exact(root/'p602-server/server.blood','ef114bcf61e6a6f02a3a6db001d1cf78f0238de80be67d857350f346e6477687');s=p.read_text().replace('kaspa.archive_p602_bundle','kaspa.archive_p602_complete')
 s=replace(s,'priv struct SourceFiles{source:str,context:str,producer:str}','priv struct SourceFiles{source:str,context:str,producer:str,headers:str,meta:str,bodies:str}')
 s=replace(s,'let .Ok(plan)=kaspa.archive_p602_complete.prepare(a,b)','let .Some(h)=read(files.headers) else{return 1};let .Some(m)=read(files.meta) else{return 1};let .Some(d)=read(files.bodies) else{return 1}\n    let .Ok(plan)=kaspa.archive_p602_complete.prepare(a,b,h,m)')
 s=replace(s,'kaspa.archive_p602_complete.producer(plan,c,mode=="tamper")','kaspa.archive_p602_complete.producer(plan,c,d,false)')
 s=replace(s,'r.requests.len()!=3||drains.len()!=7','r.requests.len()!=11||drains.len()!=8')
 old='    let .Some(s)=std.sys.Env.arg(0) else{return 3};let .Some(mode)=std.sys.Env.arg(1) else{return 3};let .Some(a)=std.sys.Env.arg(2) else{return 3};let .Some(b)=std.sys.Env.arg(3) else{return 3};let .Some(c)=std.sys.Env.arg(4) else{return 3}'
 new='    let .Some(s)=std.sys.Env.arg(0) else{return 3};let .Some(mode)=std.sys.Env.arg(1) else{return 3};let .Some(a)=std.sys.Env.arg(2) else{return 3};let .Some(b)=std.sys.Env.arg(3) else{return 3};let .Some(c)=std.sys.Env.arg(4) else{return 3};let .Some(h)=std.sys.Env.arg(5) else{return 3};let .Some(m)=std.sys.Env.arg(6) else{return 3};let .Some(d)=std.sys.Env.arg(7) else{return 3}'
 s=replace(s,old,new)
 s=replace(s,'std.sys.Env.arg(5).is_some()||s!="11"||(mode!="full"&&mode!="early"&&mode!="tamper")','std.sys.Env.arg(8).is_some()||s!="11"||(mode!="full"&&mode!="early")')
 s=replace(s,'SourceFiles{source:a,context:b,producer:c}','SourceFiles{source:a,context:b,producer:c,headers:h,meta:m,bodies:d}')
 p.write_text(s)
 w=root/'workspace.blood';members=json.loads(w.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
 members+=['advance657','p602-bundle','p602-multi','p602-client','p602-server','p602-ordinary','p602-join'];w.write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
 text=''.join(f'{sha(p)}  {p.relative_to(root)}\n'for p in sorted(root.rglob('*'))if p.is_file());ledger=H/'STAGED-SHA256.txt'
 if write:ledger.write_text(text)
 else:assert ledger.read_text()==text,'staged mismatch'
if __name__=='__main__':
 a=argparse.ArgumentParser()
 for n in ('stage','network-stage','smt-stage','p602-stage'):a.add_argument('--'+n,type=Path,required=True)
 a.add_argument('--record',action='store_true');o=a.parse_args()
 for d in (o.stage,o.network_stage,o.smt_stage,o.p602_stage):d.mkdir()
 stage(o.stage,o.network_stage,o.smt_stage,o.p602_stage,o.record)
