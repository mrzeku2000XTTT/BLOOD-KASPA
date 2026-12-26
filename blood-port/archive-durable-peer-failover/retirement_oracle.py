#!/usr/bin/env python3
"""Independent prior physical journal and exact original ancestry; no raw new capture input."""
from pathlib import Path
import argparse,hashlib,json,runpy,sys
D=Path(__file__).resolve().parent;P=D.parent;R=P/'archive-dynamic-restart-resume';F=P/'archive-peer-failover-source-only';sys.dont_write_bytecode=True
h=lambda b:hashlib.sha256(b).digest();sha=lambda b:h(b).hex();hx=bytes.fromhex;le=lambda x,n=8:x.to_bytes(n,'little')
def build():
 j,files,_,fixture=runpy.run_path(str(R/'restart_oracle.py'),run_name='prior_exact_record')['build']();assert j==json.loads((R/'ORACLE.json').read_text())
 f,f2=runpy.run_path(str(F/'failover_oracle.py'),run_name='prior_source_only_oracle')['build']();assert f==json.loads((F/'ORACLE.json').read_text()) and fixture==f2
 d=dict(scope='Independent exact original first37 observed messages, verified archive and deterministic two-endpoint metadata, no live/current authority',generation=j['generation'],prefix_file_hashes=j['prefix_file_hashes'],prefix_files=j['prefix_files'],total_files=38,original_high=f['original_high'],shorter_high=f['shorter_high'],known=f['known'],discovery_response_sha256=f['distinct_discovery_events'][-1]['wire_sha256'],prior_source_only_oracle_sha256=sha((F/'ORACLE.json').read_bytes()),prior_journal_oracle_sha256=sha((R/'ORACLE.json').read_bytes()),anchor_layout='KBDRFA01 + 188B KBDRES01 + seed u16 + protocol u32 + port u16 + observed lab ID16 + discovery nonce u64 + discovery response len u32 + exact canonical response + SHA256',negative_refuses_without_archive_dial=['wrong-generation','wrong-anchor-pin','corrupt-object','forged-old-route','forged-retired-port','forged-retired-identity','duplicate-address'])
 return d,files,fixture,f

def anchor(d,nonce,seed,discovery_nonce,raw):
 r=d['generation'];a=b'KBDRES01'+hx(r['digest'])+hx(r['reportPin'])+hx(r['transcriptPin'])+hx(r['source'])+le(nonce)+le(r['pendingRoute'],4)+le(r['bodies']);a+=h(a);assert len(a)==188
 b=b'KBDRFA01'+a+le(seed,2)+le(10,4)+le(41001,2)+b'\xe8'*16+le(discovery_nonce)+le(len(raw),4)+raw;return b+h(b)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');o=a.parse_args();d,*_=build();f=D/'ORACLE.json';s=json.dumps(d,indent=2)+'\n'
 if o.write:f.write_text(s)
 else:assert f.read_text()==s
 print('Exact 37-message prior journal: 11 bodies/22 transactions, 38 files including new bound retirement anchor',flush=True)
