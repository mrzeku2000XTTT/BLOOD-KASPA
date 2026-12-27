#!/usr/bin/env python3
"""Combined SOURCE-ONLY late overlay. No compilation or runtime invocation.
Use --source-check for read-only text/hash verification (executed here).
--staged-root reserved for a NEW pristine verified source stage in a future authorized run.
"""
import argparse,hashlib,json,runpy
from pathlib import Path
from overlay_gd import source_check as gd_source_check,transform_gd,transform_complete
H=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
STAGE_LEDGER='0511880bee890f12d328cfba200549e54e11b2a2ab3cfd2d1212e82303dcc9d7'
DEPTH_MANIFEST='ae76e02f9a7fda1c9027e0f6f8f5814011501f596a91ec4695711c8712dbbc17'
EXPECTED_OUTPUTS={'scaled/ghostdag.blood':'5f9e199d154b103b1468af4edd954f96d4766b8622b305ce753c369a45431ad8','complete/complete.blood':'37228144005ba6a979a97703cb0f0ea2b20325b16774b82dfa61264d1c2df01a','scaled/gd_row211.blood':'4d10c64703125a15c5b27708a304a0f7a87e9b8a09cdd44f02acaef3deb0f302','scaled/depth_range.blood':'c2b7b54cc8406d5bfcca55cba909a96bb0f42a136f4aa7c67429ca73e63c6d94','complete/depth_live_gate.blood':'7fffb1a9c67bedc406bd4e0b1f16da76ea6e36b183fc49daa86bb5d8e9eccebb'}
def depth_helpers():return runpy.run_path(str(H/'depth/overlay.py'),run_name='read_only_depth_transform')
def source_check(port):
 ledger=port/'archive-live-contextual-depth/STAGED-SHA256.txt';assert sha(ledger.read_bytes())==STAGE_LEDGER
 gd=gd_source_check(port);d=depth_helpers()
 a=d['depth']((port/'archive-live-contextual-depth/range.blood').read_text());b=d['coordinator']((port/'archive-live-contextual-depth/depth_live_gate.blood').read_text())
 actual={'scaled/ghostdag.blood':gd['gd_after'],'complete/complete.blood':gd['complete_after'],'scaled/gd_row211.blood':gd['new_gd_row_source'],'scaled/depth_range.blood':sha(a.encode()),'complete/depth_live_gate.blood':sha(b.encode())};assert actual==EXPECTED_OUTPUTS
 # Source-level agreement only: the prior writer path still calls the
 # legacy gated JSON helper; the new read-only path invokes no writer.
 section=b[b.index('pub fn review_live_header211('):];assert 'run_state('not in section and 'install_proofs('not in section and 'retained_gd_review(c)'in section
 gdtext=(H/'gd_row211.blood').read_text();assert all(x in gdtext for x in ['RetainedGdRow211','RetainedGdRowReport','gd_row211_report','declared_pruning','derived_parent_levels'])
 from expected_gd import expected
 g,j=expected(port);assert g==json.loads((H/'EXPECTED-GD-ROW.json').read_text())and j==json.loads((H/'EXPECTED-JOIN.json').read_text())
 return dict(scope='source text/hash checks only; proposed Blood source NOT compiled or native/VM tested',prior_stage_manifest=STAGE_LEDGER,storage_worker_frozen_manifest=DEPTH_MANIFEST,staged_output_sha256=actual,expected_gd_row_pin=g['row_pin'],expected_join_pin=j['join_pin'],native_execution=False,vm_execution=False,compile_check=False,current_authority=False)
def apply(root,port):
 ledger=port/'archive-live-contextual-depth/STAGED-SHA256.txt';assert sha(ledger.read_bytes())==STAGE_LEDGER
 # Verify all old staged source files BEFORE transforming any file.
 expected={}
 for line in ledger.read_text().splitlines():
  dg,n=line.split('  ',1);p=Path(n);assert not p.is_absolute()and'..'not in p.parts;f=root/p;assert f.is_file()and not f.is_symlink()and sha(f.read_bytes())==dg;expected[n]=dg
 assert {str(f.relative_to(root))for f in root.rglob('*')if f.is_file()}==set(expected),'overlay requires fresh exact source-only stage'
 d=depth_helpers();outputs={'scaled/ghostdag.blood':transform_gd((root/'scaled/ghostdag.blood').read_text()),'complete/complete.blood':transform_complete((root/'complete/complete.blood').read_text()),'scaled/gd_row211.blood':(H/'gd_row211.blood').read_text(),'scaled/depth_range.blood':d['depth']((root/'scaled/depth_range.blood').read_text()),'complete/depth_live_gate.blood':d['coordinator']((root/'complete/depth_live_gate.blood').read_text())}
 assert {k:sha(v.encode())for k,v in outputs.items()}==EXPECTED_OUTPUTS
 assert not (root/'scaled/gd_row211.blood').exists()
 for k,v in outputs.items():(root/k).write_text(v)
 print('APPLIED ONLY source overlay to new verified source stage; no compiler/runtime execution',EXPECTED_OUTPUTS)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('blood_port',type=Path);g=p.add_mutually_exclusive_group(required=True);g.add_argument('--source-check',action='store_true');g.add_argument('--staged-root',type=Path);a=p.parse_args()
 if a.source_check:print(json.dumps(source_check(a.blood_port),indent=2,sort_keys=True))
 else:apply(a.staged_root,a.blood_port)
