#!/usr/bin/env python3
"""Compile exact original method bodies into isolated ready-callback adapter."""
from pathlib import Path
import os,argparse,subprocess,runpy,tempfile
H=Path(__file__).resolve().parent
def run(stage):
 r=runpy.run_path(str(H/'stage_reference.py'),run_name='source_stage');r['stage'](stage,False)
 rust=os.environ.get('RUSTC','rustc')
 subprocess.run([rust,'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(stage/'reference.rs'),'-o',str(stage/'reference')],check=True,env=os.environ|{'RUSTC_BOOTSTRAP':'1'})
 f=runpy.run_path(str(H/'fixture.py'),run_name='fixture_oracle');f['compare'](stage/'reference',stage,False)
 subprocess.run(['python3',str(H/'generate_gold.py'),'--check'],check=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--keep',type=Path);x=a.parse_args()
 if x.keep:run(x.keep.resolve())
 else:
  with tempfile.TemporaryDirectory(prefix='rust-ibd-resume-',dir=os.environ.get('TMPDIR'))as t:run(Path(t))
