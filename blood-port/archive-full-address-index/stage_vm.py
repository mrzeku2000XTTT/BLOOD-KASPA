#!/usr/bin/env python3
"""Isolated shallow source clone for pure mechanics tests; no full replay."""
from pathlib import Path
import sys,shutil,hashlib
H=Path(__file__).resolve().parent
def main():
 source,root=map(Path,sys.argv[1:3]);root.mkdir()
 for x in source.iterdir():
  if x.name in ('.blood','joint'):continue
  if x.is_dir():shutil.copytree(x,root/x.name,ignore=shutil.ignore_patterns('.blood'))
  elif x.is_file():shutil.copyfile(x,root/x.name)
 p=root/'workspace.blood';s=p.read_text();assert s.count(',"joint"')==1;p.write_text(s.replace(',"joint"',''))
 shutil.copyfile(H/'vm_tests.blood',root/'full-address/vm_tests.blood')
if __name__=='__main__':main()
