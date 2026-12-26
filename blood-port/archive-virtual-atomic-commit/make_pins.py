#!/usr/bin/env python3
from pathlib import Path
import argparse,json
H=Path(__file__).resolve().parent
def render():
 rows=json.loads((H/'oracle.json').read_text())['reports'];z=['// Generated only from independently verified original archive oracle.','namespace kaspa.dynamic_store','priv fn vc_expected(rev:u64)->Option<VcExpected>{']
 for i,r in enumerate(rows):
  z.append(' if rev==%d{return .Some(VcExpected{%s})}'%(i,','.join(k+':dyn_hex(b"'+r[src]+'")'for k,src in [('meta','catalogPin'),('body','bodyIndexPin'),('accepted','acceptedIndexPin'),('virtual_pin','virtualGeneration')])))
 z+=[' .None','}'];return '\n'.join(z)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args();p=H/'vc_pins.blood';v=render()
 if o.check:assert p.read_text()==v
 else:p.write_text(v)
