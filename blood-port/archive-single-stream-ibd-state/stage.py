#!/usr/bin/env python3
"""Add exact retained GHOSTDAG and single actual-stream native splitter to
prior verified archive end-to-end consumer. No prior source edits."""
from pathlib import Path
import sys,hashlib,importlib.util,json,shutil,argparse
H=Path(__file__).resolve().parent;P=H.parent;U=P/'archive-pruning-ibd-end-to-end'
sys.dont_write_bytecode=True
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def exact(p,d):assert sha(p)==d,(p,sha(p));return p
def replace(s,a,b):assert s.count(a)==1,a;return s.replace(a,b)
def stage(root):
 exact(U/'SOURCE-SHA256.txt','5d2ccc0c46447c9e80115a288ed39443f957129eac4f2c6919ee09fa5fc24c01')
 for line in (U/'SOURCE-SHA256.txt').read_text().splitlines():
  d,n=line.split('  ');exact(U/n,d)
 sys.path.insert(0,str(U))
 spec=importlib.util.spec_from_file_location('archive_prior_end_stage',U/'stage.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old);old.stage(root)
 G=P/'archive-retained-ghostdag-context'
 exact(G/'source-receipt.json','23127fcdbdd3f764592d3ae72e4386e831045181131630cc649e897da736f4d2')
 shutil.copyfile(exact(G/'ghostdag.blood','6603cc06f575c42f9f672f863029860271d8b8a68b7d2cb3038b430ce133410d'),root/'scaled/ghostdag.blood')
 g=root/'complete';shutil.copyfile(H/'app/whole.blood',g/'whole.blood')
 # Previous pure joined binder remains exactly its prior logic, but new
 # signature only accepts sealed whole observation. Add actual sparse
 # retained GHOSTDAG verification, new domain-separated identity and report.
 p=exact(g/'complete.blood','fdfaa0eb9ec47ea6ff746679b1a9057a2e7fcadac2517d0335ce275ac37a6168');s=p.read_text()
 s=replace(s,' pub identity:Vec<u8>,pub proof_generation:Vec<u8>,pub proof_revision:u64,',' pub identity:Vec<u8>,pub prior_identity:Vec<u8>,pub whole_pin:Vec<u8>,pub whole_events:u64,pub whole_raw_bytes:u64,pub gd:kaspa.scalable_proof.GdReport,\n pub proof_generation:Vec<u8>,pub proof_revision:u64,')
 s=replace(s,'pub fn bind(source:[u8],view:kaspa.archive_bundle_durable.View,local:[u8],local_pin:[u8],wire:[u8],wire_pin:[u8])->Result<Complete,Error>{','''pub fn bind_whole(source:[u8],view:kaspa.archive_bundle_durable.View,local:[u8],whole:Whole)->Result<Complete,Error>{
 if !match_whole(view,whole){return .Err(.Binding)}
 let local_pin=required(b"2b5816b78cf59d318aefc18ecdc9e1e9e7ac23b0dc3570afd5a351d164f0b9c4")
 let wire_pin=required(b"bd151aa50759b29af5e7bc612bcc86d8e58b7b0a775d2a133758edad5ba761fa")
 let wire=whole.ordinary.clone()''')
 needle=' // Distinct true prior native ordinary IBD application transcript, all'
 s=replace(s,needle,''' // Reconstruct selected-parent/GHOSTDAG, higher parents, DAA and PMT
 // from actual five field41 response envelopes. Minimal proof alone
 // reaches the high conditionally but fails every new PMT; explicit
 // genuine original archived supplement enables all109 numeric contexts.
 let .Ok(gd)=kaspa.scalable_proof.review_actual_retained_ghostdag(source,br.source,obs,frames,whole.headers,required(b"e37d77c565d3e041e2a4e0a0adb57d38ac526c9639385b7ef6f2de069daa8279")) else{return .Err(.Metadata)}
 let gdreport=kaspa.scalable_proof.gd_report(gd)
 if gdreport.source!=br.source||!exact_gd(gdreport,o)||!(kaspa.scalable_proof.current_from_gd(gd) is .Err(.CurrentUnavailable)){return .Err(.Metadata)}
 // Ordinary IBD suffix belongs to the same verified whole observed stream, all''')
 s=replace(s,' .Ok(Complete{range:move range,report:Report{identity:sha(seal),proof_generation:d.digest.clone(),proof_revision:d.revision,',''' let prior=sha(seal)
 let joined=cp(b"KBAWHOJ1");joined.push_bytes(prior);joined.push_bytes(whole.pin);joined.push_bytes(gdreport.ibd_headers);joined.push_bytes(gdreport.baseline.digest);joined.push_bytes(gdreport.supplemented.digest)
 .Ok(Complete{range:move range,report:Report{identity:sha(joined),prior_identity:move prior,whole_pin:whole.pin.clone(),whole_events:whole.count,whole_raw_bytes:whole.raw_bytes,gd:gdreport.clone(),proof_generation:d.digest.clone(),proof_revision:d.revision,''')
 p.write_text(s)
 # Keep prior exact state JSON and proof-install / state-run helpers. Replace
 # CLI entry only, with whole sealed raw input and controlled lab barriers.
 p=exact(g/'cli.blood','8f0ea964be6e0e9e2973f49711b8e3c7fac61193d9e764ce77e28c0889171d48');s=p.read_text()
 s=s[:s.index('priv fn cli()->u8')]
 s=replace(s,'priv fn json(c:Complete,s:kaspa.archive_shards.IbdStatus)->str{\n let r=report(c);let sj=state_json(s)','priv fn json_state(c:Complete,sj:str,barrier:str)->str{\n let r=report(c);let gd=r.gd;let a=gd.baseline;let b=gd.supplemented;let block=a.first_numeric_blocker ?? 0')
 fields=[
  ('priorJoinedIdentity','q(r.prior_identity)'),('wholePin','q(r.whole_pin)'),('wholeEvents','r.whole_events'),('wholeRawBytes','r.whole_raw_bytes'),
  ('gdHeaderPin','q(gd.ibd_headers)'),('gdBaselineDigest','q(a.digest)'),('gdSupplementedDigest','q(b.digest)'),('gdBaselineSeed','q(a.seed_digest)'),('gdSupplementedSeed','q(b.seed_digest)'),
  ('gdBaselineRows','a.gd_rows'),('gdBaselineDaa','a.daa_rows'),('gdBaselinePmt','a.pmt_rows'),('gdBaselineHigher','a.higher_parent_rows'),
  ('gdSupplementedRows','b.gd_rows'),('gdSupplementedDaa','b.daa_rows'),('gdSupplementedPmt','b.pmt_rows'),('gdSupplementedHigher','b.higher_parent_rows'),
  ('gdBaselineBlock','block'),('gdSupplementComplete','gd.complete_reference_header_context'),('gdConsensusStatusIssued','gd.consensus_status_issued')]
 extra=''.join('\\"'+k+'\\":${'+v+'},'for k,v in fields)+'\\"barrier\\":\\"${barrier}\\",'
 s=replace(s,'\\"identity\\":${q(r.identity)},','\\"identity\\":${q(r.identity)},'+extra)
 front=(H/'app/front.blood').read_text();assert front.startswith('namespace kaspa.archive_complete\n')
 p.write_text(s+'\n'+front.split('\n',1)[1])
 # Existing tests retained; add one small whole parser negative.
 shutil.copyfile(H/'app/tests.blood',g/'whole_tests.blood')
 # All source files exact; no fixture/actual transport bytes copied.
 w=root/'workspace.blood';assert (g/'package.blood').exists()
 text=''.join(f'{sha(x)}  {x.relative_to(root)}\n'for x in sorted(root.rglob('*.blood')) if '.blood' not in x.relative_to(root).parts)
 if (H/'STAGED-SHA256.txt').exists():assert text==(H/'STAGED-SHA256.txt').read_text()
 return text
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--record',action='store_true');a=p.parse_args();a.stage.mkdir(parents=True,exist_ok=True);s=stage(a.stage)
 if a.record:(H/'STAGED-SHA256.txt').write_text(s)
 print('Single actual raw stream, previous archive journal and retained GHOSTDAG; exact',len(s.splitlines()),'staged source files.')
