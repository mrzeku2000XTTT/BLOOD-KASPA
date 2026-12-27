#!/usr/bin/env python3
"""PROPOSED source-only late overlay. Not compiled/executed against real staged workspace.
Apply to fresh exact archive-live-contextual-depth stage only, never existing owner/source artifacts.
Read-only static in-memory anchor checks are available with --source-check.
"""
from pathlib import Path
import argparse,hashlib,ast
H=Path(__file__).resolve().parent
OLD_GD='6603cc06f575c42f9f672f863029860271d8b8a68b7d2cb3038b430ce133410d'
OLD_COMPLETE='23b5e68635ac678698ba6eb9759e6bb0a2f59067b94eefcb7c2977cee96fea0f'
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def exact(s,pin):assert sha(s)==pin,(sha(s),pin);return s
def rep(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def transform_gd(s):
 exact(s,OLD_GD)
 s=rep(s,'pub struct GdReview{priv report:GdReport}','pub struct GdReview{priv report:GdReport,priv row211:Option<RetainedGdRow211>}')
 s=rep(s,'priv fn process_actual(s:Source,m:[kaspa.archive_windows.Meta],init:Initial,rows:[u64])->Result<GdPass,GdError>{','priv fn process_actual(s:Source,m:[kaspa.archive_windows.Meta],init:Initial,rows:[u64])->Result<GdProcessWithRow,GdError>{\n    let row211:Option<RetainedGdCore211>=.None')
 s=rep(s,'let eligible:u64=0;let threshold=if z.score>64{z.score-64}else{0}','let eligible:u64=0;let non:Vec<u64>=[];let threshold=if z.score>64{z.score-64}else{0}')
 s=rep(s,'if q!=0&&m[q].blue_score>=threshold{eligible+=1}','if q!=0&&m[q].blue_score>=threshold{eligible+=1}else{non.push(q)}')
 needle='        // Conditional GHOSTDAG-only continuation is expressly not status'
 s=rep(s,needle,'''        // Preserve only the exact actual newly received row when numeric
        // AND indirect-parent checks succeeded, never baseline continuation.
        if j==211&&dk&&pk&&eq&&fr{
            let .Some(eb)=bits else{return .Err(.Window)};let .Some(mt)=pm else{return .Err(.Window)}
            row211=.Some(RetainedGdCore211{row:j,gd:gd.clone(),direct:direct.clone(),levels:pp.clone(),daa:score,bits:eb,pmt:mt,non:non.clone(),difficulty:d.clone(),median:p.clone()})
        }
'''+needle)
 s=rep(s,'    .Ok(GdPass{seed_reach:','    .Ok(GdProcessWithRow{row211:row211,report:GdPass{seed_reach:')
 s=rep(s,'all_numeric_context:complete&&block_numeric.is_none()&&block_gd.is_none(),digest:sha(b)})','all_numeric_context:complete&&block_numeric.is_none()&&block_gd.is_none(),digest:sha(b)}})')
 original='''    let a=process_actual(s,m,base,order)?;let b=process_actual(s,m,plus,order)?
    .Ok(GdReview{report:GdReport{source:bytes(pin),trusted_capture:o.capture.clone(),ibd_headers:hpin,retained:rr.report_digest.clone(),descriptor:rr.descriptor.clone(),
        actual_received_headers:order.len(),historical_point:206,high:320,supplement_rows:rr.supplemental_rows.len(),baseline:a.clone(),supplemented:b.clone(),
        complete_reference_header_context:b.all_numeric_context&&b.higher_parent_rows==b.gd_rows,consensus_status_issued:false,current_import_allowed:false}})'''
 replacement='''    let a=process_actual(s,m,base,order)?;let b=process_actual(s,m,plus,order)?
    let report=GdReport{source:bytes(pin),trusted_capture:o.capture.clone(),ibd_headers:hpin,retained:rr.report_digest.clone(),descriptor:rr.descriptor.clone(),
        actual_received_headers:order.len(),historical_point:206,high:320,supplement_rows:rr.supplemental_rows.len(),baseline:a.report.clone(),supplemented:b.report.clone(),
        complete_reference_header_context:b.report.all_numeric_context&&b.report.higher_parent_rows==b.report.gd_rows,consensus_status_issued:false,current_import_allowed:false}
    // Keep previous aggregate semantics, but a baseline/conditional pass can
    // never mint a row projection. Both actual immutable frame pins and
    // supplemented numeric context are prerequisites.
    let row211:Option<RetainedGdRow211>=.None
    if a.row211.is_none()&&report.complete_reference_header_context&&a.report.first_numeric_blocker==.Some(211u64){
       if b.row211 is .Some(q){row211=.Some(seal_retained_gd_row211(s,raw,report,q)?)}
    }
    .Ok(GdReview{report:report,row211:row211})'''
 return rep(s,original,replacement)
def transform_complete(s):
 exact(s,OLD_COMPLETE)
 s=rep(s,'pub struct Complete{priv range:kaspa.archive_shards.IbdRange,priv report:Report}','pub struct Complete{priv range:kaspa.archive_shards.IbdRange,priv report:Report,priv gd_review:kaspa.scalable_proof.GdReview}')
 s=rep(s,' .Ok(Complete{range:move range,report:Report{identity:sha(joined),',' .Ok(Complete{range:move range,gd_review:gd.clone(),report:Report{identity:sha(joined),')
 return rep(s,'pub fn report(c:Complete)->Report{c.report.clone()}','pub fn report(c:Complete)->Report{c.report.clone()}\n// Read-only opaque retained input for the joined archival projection.\npub fn retained_gd_review(c:Complete)->kaspa.scalable_proof.GdReview{c.gd_review.clone()}')
def source_check(port):
 # Reconstruct ONLY the complete.blood text in memory from the exact old
 # source and prior literal stage.py replacement statements. Do not invoke
 # prior stage or copy fixture/archive/compiler data.
 gd=(port/'archive-retained-ghostdag-context/ghostdag.blood').read_text()
 complete=(port/'archive-pruning-ibd-end-to-end/app/complete.blood').read_text();exact(complete,'fdfaa0eb9ec47ea6ff746679b1a9057a2e7fcadac2517d0335ce275ac37a6168')
 syntax=ast.parse((port/'archive-single-stream-ibd-state/stage.py').read_text());stage=next(n for n in syntax.body if isinstance(n,ast.FunctionDef)and n.name=='stage');values={}
 for n in stage.body:
  if isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Attribute) and n.value.func.attr=='write_text':break
  if not isinstance(n,ast.Assign):continue
  if len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='needle':values['needle']=ast.literal_eval(n.value)
  if len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='s' and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='replace':
   a,b=n.value.args[1:];get=lambda x:values[x.id]if isinstance(x,ast.Name)else ast.literal_eval(x);complete=rep(complete,get(a),get(b))
 exact(complete,OLD_COMPLETE)
 # No filesystem writes, only exact transformation anchor checks.
 return {'gd_before':sha(gd),'gd_after':sha(transform_gd(gd)),'complete_before':sha(complete),'complete_after':sha(transform_complete(complete)),'new_gd_row_source':hashlib.sha256((H/'gd_row211.blood').read_bytes()).hexdigest()}
def apply(root):
 gd=root/'scaled/ghostdag.blood';c=root/'complete/complete.blood';new=root/'scaled/gd_row211.blood';assert not new.exists()
 a=transform_gd(gd.read_text());b=transform_complete(c.read_text())
 gd.write_text(a);c.write_text(b);new.write_bytes((H/'gd_row211.blood').read_bytes())
if __name__=='__main__':
 parser=argparse.ArgumentParser();g=parser.add_mutually_exclusive_group(required=True);g.add_argument('--source-check',type=Path);g.add_argument('--staged-root',type=Path);args=parser.parse_args()
 if args.source_check:print(source_check(args.source_check))
 else:apply(args.staged_root)
