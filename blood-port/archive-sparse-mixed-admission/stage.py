#!/usr/bin/env python3
"""Add narrow mixed proof and distinct scope7 joint gate to exact sparse native stage.
No old source or authority type modified in place; no withheld captures required."""
from pathlib import Path
import argparse,hashlib,runpy,shutil,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;S=P/'archive-sparse-peer-restart';A=P/'archive-dynamic-admission';J=P/'archive-dynamic-joint-replay';sys.dont_write_bytecode=True
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def exact(p,h):assert sha(p)==h,(p,sha(p));return p
def sources(write=False):
 exact(S/'PACKAGE-SHA256.txt','2237432c90b912927e72f297a76bc6fa1f7e92597ab16e0feacc9a89e6ab81e8');fs=[S/'PACKAGE-SHA256.txt']
 for line in (S/'PACKAGE-SHA256.txt').read_text().splitlines():h,n=line.split('  ');fs.append(exact(S/n,h))
 for p,h in {
 A/'admission.blood':'23679051736ccf90ba90393d35e53253e8feec15482786abd37a648f7a2b0b52',
 A/'generate.py':'1463ceb6467364f192109f3f3f750522fbef6ef48878e6a382d26006e67d54c9',
 A/'FIXTURES.json':'0d51443ba0eaa2a32331ad4dfaccafa26c15dbc2318a16d0c45d2e3a37f43507',
 J/'overlay.py':'1e1cc462d8d99bdba31125becaad98d8755033fe1b993cb3447fcf7c19938758',
 J/'range.blood':'d72b36cf8c1288e0c9dcf14f9724fdbea714a338edd950d375afa89393703af0',
 J/'route.blood':'a96bcf6fb31a275069279513e405cb17d5d97976287c4af337c448fbedaddd5b',
 J/'controls.blood':'64907c62731e7b7ee9075326c33618019e5254c9e1c36ca5335ce33847bc76e5',
 P/'archive-live-intermediate-joint-reorg/joint.blood':'44d3eefa0659ea1c3193b2ddf7112c31a20bbc242bd7a58017c823761aeafd02',
 J/'oracle.py':'dfa273c2c02d41eddb1faad99f8d7a30b6072f9e75e4f2aca635d977ae2238cd',
 J/'verify_physical.py':'af4f0ec58f14c6b22d02f788cd0f36283ef90afe311d14436e444e85dd4c929a',
 }.items():fs.append(exact(p,h))
 text=''.join(f'{sha(p)}  {p.relative_to(U)}\n'for p in sorted(fs));f=D/'SOURCE-SHA256.txt'
 if write:f.write_text(text)
 else:assert f.read_text()==text
 print(len(fs),'exact prior sparse source-only and inspectable archive/joint source pins (not raw captures)',flush=True)
def stage(root,net,smt,write=False):
 m=runpy.run_path(str(S/'stage.py'),run_name='sparse_source_only_stage');m['sources'](False);m['stage'](root,net,smt,False);r=root/'dynamic-receiver'
 for n in ('receipt.blood','handoff.blood'):shutil.copyfile(D/'app'/n,r/n)
 f=r/'mixed.blood';s=f.read_text();s=rep(s,'priv routes:u64,priv peak:u64}','priv routes:u64,priv peak:u64,priv nonces:Vec<u64>,priv route_log:Vec<ClosedTicket>}');s=rep(s,'routes:p.closed.len(),peak:p.peak_active})','routes:p.closed.len(),peak:p.peak_active,nonces:p.nonces.clone(),route_log:p.closed.clone()})');f.write_text(s)
 # Prior native archival validator is reused without a forged Acquired or
 # previous ArchiveProof. Distinct opaque receipt and mixed identity.
 s=(A/'admission.blood').read_text().replace('ArchiveProof','MixedArchiveProof').replace('ArchiveReport','MixedArchiveReport').replace('a:Acquired','a:MixedSourceReceipt').replace('bind_archival','bind_mixed_archival').replace('archive_report(','mixed_archive_report(').replace('archived_history(','mixed_history(').replace('archived_low(','mixed_low(').replace('archived_high(','mixed_high(').replace('request_current(','mixed_request_current(')
 s=rep(s,'pub identity:Vec<u8>,pub local_source:Vec<u8>','pub identity:Vec<u8>,pub original_identity:Vec<u8>,pub source_receipt:Vec<u8>,pub recorded_pin:Vec<u8>,pub route_pin:Vec<u8>,pub recorded_count:u64,pub new_count:u64,pub local_source:Vec<u8>')
 a=s.index(' let r=report(a)');b=s.index(' let slots=arc_local',a)
 s=s[:a]+''' if a.local_source!=l.source||a.point!=l.point||a.graph.low!=l.tip||a.graph.high!=s.ids[320]||a.score_anchor!=l.point||a.zooms!=4||a.score_count!=8||a.graph.received.len()!=112||a.graph.known_echo!=4||a.graph.missing.len()!=108||a.blocks.len()!=108||a.transactions!=216||a.routes!=15||a.recorded!=11||a.new_count!=97||
 a.graph.graph_pin!=arc_hex(b"5601b846d9ddbf2197cd261f6c93575fdca9dc523e5685d6e56b2a09f4902538")||a.body_pin!=arc_hex(b"f23d2edcb302856bfbc42273d73339128aabc01f4852758bfc982662c6f0be9f"){return .Err(.Acquisition)}
'''+s[b:]
 s=rep(s,'let .Some(block)=acquired_block(a,i) else{return .Err(.Acquisition)};','let block=a.blocks[i].clone();')
 s=rep(s,'pub fn bind_mixed_archival','priv fn bind_mixed_archival')
 s=rep(s,'let identity=sha(rec)\n if identity!=arc_hex','let original_identity=sha(rec)\n if original_identity!=arc_hex')
 s=rep(s,'let ordinary:u64=0;','let mix=cp(b"KBDMIX01");for v in [original_identity.clone(),a.receipt_pin.clone(),a.recorded_pin.clone(),a.route_pin.clone()]{mix.push_bytes(v)};let identity=sha(mix)\n let ordinary:u64=0;')
 s=rep(s,'MixedArchiveReport{identity:move identity,local_source:','MixedArchiveReport{identity:move identity,original_identity:move original_identity,source_receipt:a.receipt_pin.clone(),recorded_pin:a.recorded_pin.clone(),route_pin:a.route_pin.clone(),recorded_count:a.recorded,new_count:a.new_count,local_source:')
 (r/'mixed_admission.blood').write_text(s)
 # Reuse exact original scope6 storage core derivation, then change only
 # scope, mixed proof issuer and provenance domains in staged copies.
 f=J/'overlay.py';s=f.read_text();cut=s.index(" f=exact(d/'package.blood'")
 g={'__file__':str(f),'__name__':'prior_exact_joint_core'};exec(compile(s[:cut],str(f),'exec'),g);g['apply'](root)
 for n in ('joint_storage_core.blood','joint_storage_disk.blood','joint_storage_map.blood','joint_range.blood','joint_route.blood','joint_controls.blood'):
  f=r/n;s=f.read_text()
  for old,new in [('scope6','scope7'),('scope!=6','scope!=7'),('scope==6','scope==7'),('scope:6','scope:7'),('m.scope=6','m.scope=7'),('seal(6,','seal(7,'),('KBDJMAP1','KBDMJMP1'),('ArchiveProof','MixedArchiveProof'),('ArchiveReport','MixedArchiveReport'),('archive_report(','mixed_archive_report('),('archived_history(','mixed_history('),('archived_low(','mixed_low('),('archived_high(','mixed_high('),('kaspa.archive_dynamic.request_current(','kaspa.archive_dynamic.mixed_request_current(')]:s=s.replace(old,new)
  if n=='joint_range.blood':
   s=rep(s,'let b=cp(b"KBDJSRC1");for v in [r.local_source.clone(),r.complement.clone(),r.graph.clone(),r.body.clone()]','let b=cp(b"KBDMSRC1");for v in [r.local_source.clone(),r.complement.clone(),r.graph.clone(),r.body.clone(),r.original_identity.clone(),r.identity.clone(),r.source_receipt.clone(),r.recorded_pin.clone(),r.route_pin.clone()]')
   s=rep(s,'z.identity!=dyn_hex(b"fefeac8e31261f343881202a4c9b32727eeae0e5ace363eeab3b6368395a3d04")','z.original_identity!=dyn_hex(b"fefeac8e31261f343881202a4c9b32727eeae0e5ace363eeab3b6368395a3d04")||z.identity==z.original_identity||z.recorded_count!=11||z.new_count!=97||z.source_receipt.len()!=32')
  if n=='joint_route.blood':s=s.replace('archival skip-PoW dynamic joint journal only','archival skip-PoW sparse mixed joint journal only').replace('DYNAMIC JOINT STATE','MIXED JOINT STATE')
  if n=='joint_controls.blood':s=rep(s,'m.scope=4','m.scope=6')
  f.write_text(s)
 f=r/'package.blood';s=f.read_text();s=rep(s,'Dep{name:"kaspa_utxo_state"}','Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_archive_context_windows"},Dep{name:"kaspa_archive_ordinary_replay_later"},Dep{name:"kaspa_archive_history_bridge"},Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_value_codec"},Dep{name:"kaspa_utxo_persistence",caps:[.Fs]},Dep{name:"kaspa_storage_journal",caps:[.Fs]}');f.write_text(s)
 f=r/'sparse_client.blood';s=f.read_text();s=rep(s,'prefix:str,digest:[u8],mode:str)->u8','prefix:str,digest:[u8],mode:str,local:[u8],supplement:str,joint_prefix:str)->u8')
 s=rep(s,'allLive=false currentAdmission=false stateApplied=false PID ${std.sys.Process.pid()}\\n")?;return 0}','allLive=false currentAdmission=false stateApplied=false PID ${std.sys.Process.pid()}\\n")?;return mixed_after(l,old,e,local,supplement,joint_prefix)?}')
 s=rep(s,'if std.sys.Env.arg(7)!=.Some("--archive-candidate-only")||std.sys.Env.arg(8).is_some()','let .Some(supplement)=std.sys.Env.arg(7) else{return 3};let .Some(joint_prefix)=std.sys.Env.arg(8) else{return 3};if std.sys.Env.arg(9)!=.Some("--archive-candidate-only")||std.sys.Env.arg(10).is_some()')
 s=rep(s,'resume_run_sparse(seed,protocol,l,prefix,d,mode)?','resume_run_sparse(seed,protocol,l,prefix,d,mode,raw,supplement,joint_prefix)?');f.write_text(s)
 text=''.join(f'{sha(f)}  {f.relative_to(root)}\n'for f in sorted(root.rglob('*'))if f.is_file());out=D/'STAGED-SHA256.txt'
 if write:out.write_text(text)
 else:assert out.read_text()==text
 print(len(text.splitlines()),'exact sparse mixed original validation and distinct scope7 staged sources',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--net',type=Path,required=True);a.add_argument('--smt',type=Path,required=True);a.add_argument('--write-pins',action='store_true');o=a.parse_args();sources(o.write_pins);[p.mkdir(parents=True)for p in (o.stage,o.net,o.smt)];stage(o.stage,o.net,o.smt,o.write_pins)
