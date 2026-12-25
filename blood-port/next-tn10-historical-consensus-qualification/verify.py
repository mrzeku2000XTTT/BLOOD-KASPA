#!/usr/bin/env python3
import argparse,importlib.util,json,os,shutil,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent
def module(path,name):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
rf=module(H/'reference.py','qualification_reference');ov=module(H/'overlay.py','qualification_overlay');m=rf.m;b=m.b;p=m.p;v=m.v;lit=p.lit;vec=p.vec;hx=p.hx
def main():
 q=argparse.ArgumentParser();q.add_argument('--repo',type=Path,required=True);q.add_argument('--reference',type=Path,required=True);q.add_argument('--rustc',default='rustc');q.add_argument('--blood',default='blood');a=q.parse_args()
 ref=rf.ref(a.repo,a.reference,a.rustc);g=ref['g']
 with tempfile.TemporaryDirectory(prefix='qualification-native-')as f:
  t=Path(f);w=t/'ws';w.mkdir();(w/'workspace.blood').write_text('Workspace{members:[]}')
  d=ov.add_sources(w,a.repo);(w/'qualification.bin').write_bytes(ref['data'])
  pkg=d/'package.blood';pkg.write_text(pkg.read_text().replace('caps:[],','caps:[],test_caps:[.Fs,.Env],',1))
  ts=['namespace kaspa.archivequalify',
      'fn original_rows()->Vec<kaspa.utxostate.Record>{['+','.join(p.rb(x)for x in g['rows'])+']}']
  for i in [688,690,687,689,691]:
   ts.append(f'fn b{i}()->kaspa.historical_indexed.ArchiveBlock{{kaspa.historical_indexed.ArchiveBlock{{row:{i},header:{lit(g["head"](g["heads"][i]))},body:{vec(g["body"](g["blocks"][i]))}}}}}')
  ts += ['test "actual exact original corpus historical transaction and consensus qualification external source" {',
    'provide {std.sys.Host} {','let .Ok(file)=try std.sys.Fs.read_regular_bounded_nofollow("qualification.bin",SOURCE_BYTES)else{assert false;return};let raw=cp(file.view_of())',
    'let p=b688();let rows=original_rows();let m:Vec<kaspa.historical_indexed.ArchiveBlock>=[b690(),b687(),b689()];let c=b691()',
    'let .Ok(a)=kaspa.tn10_archive_admission.review(p,rows,m,c)else{assert false;return}',
    'let z=review_bytes(a,p,rows,m,c,raw);assert !(z is .Err(.Identity));assert !(z is .Err(.Profile));assert !(z is .Err(.Header));assert !(z is .Err(.Graph));assert !(z is .Err(.Window));assert !(z is .Err(.Pruning));assert !(z is .Err(.Proof));assert !(z is .Err(.Transaction));assert !(z is .Err(.Sequence));assert !(z is .Err(.Lane));assert !(z is .Err(.Branch));assert !(z is .Err(.Binding));let .Ok(q)=z else{assert false;return};let s=report(q)',
    f'assert s.digest=={lit(ref["expected"])}&&s.header_pin=={lit(ref["header_pin"])}&&s.pow_pin=={lit(ref["pow_pin"])}&&s.pruning_row==206&&s.pruning_sample_row==602&&s.selected_row==688&&s.ordered_sources==[688u64,690,687,689]&&s.header_count==693&&s.fixed_pow_checked==6&&s.pow_met_target==0',
    'assert s.archive_qualified&&s.pow_skipped_by_archive&&s.kip21_required&&!s.current_authorized&&!s.physical_write_allowed&&current_authority(q)is .Err(.Authority)',
    'let bad=raw.clone();bad[50]^=1;assert review_bytes(a,p,rows,m,c,bad)is .Err(.Identity)',
    '}','}']
  fx=json.loads((a.repo/'cli-replay/public-tn10-same-block/vectors.json').read_text())[0]
  ts+= ['test "current input canonical body with missing history cannot mint qualification" {',
       f'let .Ok(w)=kaspa.tn10_archive_admission.wait_current({lit(hx(fx["header_hex"]))},{lit(hx(fx["hash"]))},{vec([hx(x)for x in fx["tx_preimages"]])})else{{assert false;return}}',
       'assert review_current(w)is .Err(.Authority)','}']
  (d/'tests.blood').write_text('\n'.join(ts)+'\n')
  v.run(w,t/'db','native',d.name,a.blood)
if __name__=='__main__':main()
