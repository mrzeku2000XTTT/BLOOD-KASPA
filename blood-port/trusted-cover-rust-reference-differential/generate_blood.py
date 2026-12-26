#!/usr/bin/env python3
import argparse
from pathlib import Path
from run_reference import compare
H=Path(__file__).resolve().parent
def arr(x):return '['+','.join(f'{v}u64'for v in x)+']'
def hx(x):return f'unhex(b"{x}")'
def gen(stage):
 r=compare(stage);s='namespace kaspa.scalable_proof\n'
 for q in r['cases']:
  p=q['point'];f=q['frontier'];s+=f'''test "actual original Rust trusted cover point {p}"{{
 provide {{std.sys.Host}}{{
  let .Ok(raw)=try std.sys.Fs.read_regular_bounded_nofollow("archive-source.bin",MAX_SOURCE) else{{assert false;return}}
  let pin={hx(r['source_pin'])}
  let .Ok(c)=derive_archive_cover(raw.view_of(),pin,{p},{f}) else{{assert false;return}}
  let q=cover_report(c)
  assert q.point=={p}&&q.frontier=={f}&&q.source_rows=={f+1}&&q.cutoff=={q['cutoff']}
  assert q.metadata_digest=={hx(q['metadata_digest'])}&&q.cover_digest=={hx(q['cover_digest'])}
  assert q.minimum_work=={hx(q['minimum_work'].to_bytes(24,'big').hex())}
  assert q.exact_archived_history&&!q.current_history_authenticated&&!q.current_import_allowed
'''
  for k,v in q['rosters'].items():s+=f'  assert q.{k}=={arr(v)}\n'
  s+=f'  assert q.windows.len()=={len(q["windows"])}\n'
  for i,w in enumerate(q['windows']):
   s+=f'  let w{i}=q.windows[{i}];assert w{i}.owner=={w["owner"]}&&w{i}.pmt=={w["pmt"]}\n'
   for k in ['difficulty','median','cover','missing_pmt_metadata']:s+=f'  assert w{i}.{k}=={arr(w[k])}\n'
  s+=f'  assert cover_meta(c).len()=={q["retained"]}\n }}\n}}\n'
 return s
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--rust-stage',type=Path,required=True);a.add_argument('--check',action='store_true');x=a.parse_args();s=gen(x.rust_stage);p=H/'native_tests.blood'
 if x.check:assert p.read_text()==s
 else:p.write_text(s)
 print('trusted cover original Rust fixtures unchanged' if x.check else 'trusted cover original Rust fixtures generated')
