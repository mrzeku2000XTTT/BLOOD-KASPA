#!/usr/bin/env python3
"""Behavioral integration extension of already reviewed running harness,
consume and independently check the actual state-readiness output inside
the same opened lifecycle before local service is bound."""
from pathlib import Path
import hashlib,sys
H=Path(__file__).resolve().parent;P=H.parent;U=P/'tn10-unified-running-witness-node'
sys.path.insert(0,str(H));from verify_readiness import verify_report
prior=U/'verify_running.py'
for row in (U/'SOURCE-SHA256.txt').read_text().splitlines():
 d,n=row.split('  ')
 if n=='verify_running.py':assert hashlib.sha256(prior.read_bytes()).hexdigest()==d
s=prior.read_text();needle="serving=json.loads(nl.line());assert serving['event']=='witness-expanded-serving'"
assert s.count(needle)==1
s=s.replace(needle,"state=json.loads(nl.line());verify_report(state,24);assert not state['native']['cleanShutdown'] and state['native']['epoch']==epoch\n  "+needle)
needle="same_process_actual_local_service=True,non_lifecycle_files_unchanged_while_serving=True"
assert s.count(needle)==1;s=s.replace(needle,"same_process_actual_local_service=True,same_running_state_readiness=state,non_lifecycle_files_unchanged_while_serving=True")
# Original harness path and fixture module resolution retained; no source
# package changes. The new check reports actual native emitted readiness.
ns={'__file__':str(prior),'__name__':'__main__','verify_report':verify_report};exec(compile(s,str(prior),'exec'),ns)
