#!/usr/bin/env python3
from pathlib import Path
import importlib.util,json,shutil,sys
H=Path(__file__).resolve().parent
def replace(path,old,new):
 s=path.read_text();assert s.count(old)==1;(path).write_text(s.replace(old,new))
def extend(ws):
 # Existing native-acquire staged from candidate-review. Its actual entry
 # and state authority stay intact; stage only this read-only query.
 package=ws/'tx-context-roster';package.mkdir()
 for f in ('package.blood','roster.blood'):shutil.copyfile(H/f,package/f)
 ac=ws/'native-acquire';shutil.copyfile(H/'sealed.blood',ac/'tx_context_review.blood')
 replace(ac/'package.blood','deps:[','deps:[Dep{name:"kaspa_next_tn10_tx_roster"},Dep{name:"kaspa_node_candidate_storage",caps:[.Fs]},')
 replace(ac/'bridge.blood',' if cmd==.Some("candidate-review")',' if cmd==.Some("tx-context"){return tx_context_command()}\n if cmd==.Some("candidate-review")')
 w=ws/'workspace.blood'
 replace(w,'members: [','members: ["tx-context-roster",')
if __name__=='__main__':
 src,ws=map(Path,sys.argv[1:]);prior=H.parent/'tn10-unified-candidate-review'/'stage.py'
 spec=importlib.util.spec_from_file_location('candidate_stage',prior);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 m.stage(src,ws);extend(ws)
