#!/usr/bin/env python3
"""Stage exact prior verified bounded native progress/candidate source plus
new read-only serialization exports and compact evidence backend. No old
source mutation or provider changes. Test-only executable is separate.
"""
import argparse,hashlib,importlib.util,json,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;C=P/'tn10-durable-evidence-capacity'
sha=lambda b:hashlib.sha256(b).hexdigest();sys.dont_write_bytecode=True
assert sha((C/'stage.py').read_bytes())=='f2af6b01dbd61922968e208c86fa4723a42471fa10dfc6346fa72f8c566f72f4'
assert sha((C/'PATCH-RECEIPT.json').read_bytes())=='3e479768218e7cbc483ce33fc1186ddb6df0072845d57f4b53223a5edb71e73e'
def stage(root):
 spec=importlib.util.spec_from_file_location('prior_capacity_stage',C/'stage.py');m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
 q=m.stage(root);assert json.loads((C/'PATCH-RECEIPT.json').read_text())==q
 shutil.copyfile(H/'progress-freeze.blood',root/'progress/compaction_accessors.blood')
 d=root/'compact';d.mkdir()
 for n in ('package.blood','codec.blood','checkpoint.blood','disk.blood','context.blood'):shutil.copyfile(H/n,d/n)
 f=root/'workspace.blood';s=f.read_text();members=json.loads(s.split('members: ',1)[1].split(', toolchain:',1)[0]);members.append('compact');f.write_text('Workspace { members: '+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
 print('Exact capacity source stage plus two read-only canonical Progress accessors and new compact immutable evidence backend.',flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('workspace',type=Path);z=a.parse_args();stage(z.workspace)
