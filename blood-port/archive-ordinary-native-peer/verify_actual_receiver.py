#!/usr/bin/env python3
"""Use the pinned existing native archive verifier; only add dual-protocol cases.
No peer implementation, new locator oracle, fabricated remote fixture or network
fallback. Must run in a new isolated loopback user/network/PID namespace.
"""
from pathlib import Path
import hashlib,argparse,sys
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
a=argparse.ArgumentParser(add_help=False)
a.add_argument('--original-harness',type=Path,required=True)
o,rest=a.parse_known_args()
dynamic=o.original_harness.resolve()
assert sha(dynamic)=='e17a3fb405a743ce92cff69a2a8dabbb0c211bb8075d7dbe13d4ab9c4bf718a8'
assert sha(dynamic.with_name('FIXTURES.json'))=='21fa33b9491441eed01d374dc5b3c28c1d92f02b6f8f5188cc67a7c7e044a72c'
assert sha(dynamic.parent.parent/'archive-live-on-demand-peer/verify_live.py')=='4cb121ef160b0d049230d1623ae4f6a0d7823ea996abfdc542d09e24fd243489'
s=dynamic.read_text()
def replace(x,y):
 global s
 assert s.count(x)==1, x
 s=s.replace(x,y)
replace("  for k,a in enumerate(j['cases']):", "  for k,a in enumerate([j['cases'][0],*j['cases']]):\n   protocol=10 if k==0 else 11")
replace("home=o.run_root/('peer-'+name)","home=o.run_root/(f'peer-v{protocol}-'+name)")
replace("str(home/'local-prefix.bin'),name]","str(home/'local-prefix.bin'),name,str(protocol)]")
replace("ls=stdout.decode().splitlines();assert f'DYNAMIC HANDSHAKE 11 matched_pong=true PID {q.pid}' in ls and q.pid not in (s.pid,c.pid)","(home/'native.stdout.txt').write_bytes(stdout)\n   ls=stdout.decode().splitlines();assert f'DYNAMIC HANDSHAKE {protocol} matched_pong=true PID {q.pid}' in ls and q.pid not in (s.pid,c.pid)\n   assert f'DYNAMIC HANDSHAKE protocol={protocol} localArchiveOnly=true' in ls\n   if name in ('full','header-route','body-route'):assert 'DYNAMIC LOCATOR source=83636b0db121544619ef5e60d92dcb76717f57e6f52ed217cff08db4a58d0285 restarts=0 zooms=4 currentAuthority=false transmitHeadersAllowed=false' in ls")
replace("   sr=[];ss=[]","   assert f'ARCHIVE PEER PROTOCOL {k} {protocol} accepted=true' in cl.read_text().splitlines()\n   sr=[];ss=[]")
replace("row=dict(case=name,requester_pid=q.pid","row=dict(case=name,requester_protocol=protocol,requester_pid=q.pid")
replace("assert result[0]['candidate_only'] and all(x['receiver_refused']for x in result[1:])","assert len(result)==6 and all(x['candidate_only'] for x in result[:2]) and all(x['receiver_refused'] for x in result[2:])")
# Original capture/receipt keys still use protocol=11 for the original
# 459-event producer session. Per-native-requester protocol is above.
replace("cases=all_actual,local_source_sha256=","cases=all_actual,requester_protocols=[10,11],local_source_sha256=")
replace("cases=result,acquisition=","cases=result,requester_protocols=[10,11],acquisition=")
sys.argv=[str(dynamic),*rest]
g={'__name__':'__main__','__file__':str(dynamic)}
exec(compile(s,str(dynamic),'exec'),g)
