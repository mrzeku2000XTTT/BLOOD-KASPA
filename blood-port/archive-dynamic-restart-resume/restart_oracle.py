#!/usr/bin/env python3
"""Independent expected physical prefix/anchor from actual prior exact source.
Never supplies remote body data to either native process."""
from pathlib import Path
import argparse,hashlib,json,runpy,sys,base64,gzip
D=Path(__file__).resolve().parent;P=D.parent;J=P/'archive-dynamic-candidate-journal';R=P/'archive-live-dynamic-reconnect';sys.dont_write_bytecode=True
h=lambda b:hashlib.sha256(b).digest();sha=lambda b:h(b).hex();hx=bytes.fromhex;le=lambda x,n=8:x.to_bytes(n,'little')
def build():
 o=runpy.run_path(str(J/'oracle.py'),run_name='exact_journal_independent');o['build'].__globals__['STOPS']=[0,24,37]
 d,trees,_,_,events=o['build']();r=d['generations'][-1];assert r['events']==37 and r['bodies']==11 and r['transactions']==22 and r['batches']==2 and r['pendingRoute']==803 and r['pendingSend']is None
 # Check the earlier real reconnect's first attempt equals exact source prefix.
 raw=gzip.decompress(base64.b64decode((R/'ACTUAL-RECONNECT.json.gz.b64').read_bytes()));assert sha(raw)=='97bf7d6e8fec30da6cf49f68837143c8598b9165781ef1c35fbecd57a9987b04'
 actual=json.loads(raw);fraw=gzip.decompress(base64.b64decode((R/'FIXTURES.json.gz.b64').read_bytes()));fixture=json.loads(fraw);assert sha(fraw)=='a1df69473baad90bd95a582415e9cfadbbbe9cbd4bd6bb14c57b3f93a00145ae'
 for case,ex in zip(actual['cases'],fixture['cases']):
  for a,b in zip(case['attempts'],ex['attempts']):
   assert len(a['events'])==len(b['events']) and all(all(e[k]==v for k,v in q.items()if k!='count')for e,q in zip(a['events'],b['events']))
  assert case['attempts'][0]['events']==events[:37]
 tree=trees[-1];assert len(tree)==len({e['object']for e in d['edges'][:37]})+4
 anchors={}
 for nonce in (594,596,598,600):
  a=b'KBDRES01'+hx(r['digest'])+hx(r['reportPin'])+hx(r['transcriptPin'])+hx(r['source'])+le(nonce)+le(r['pendingRoute'],4)+le(r['bodies']);a+=h(a);assert len(a)==188;anchors[nonce]=a
 return dict(scope='Exact original recorded prefix independent physical oracle; no live authority',prior_reconnect_capture_sha256=sha(raw),prior_actual_prefix_sha256=sha(b''.join(hx(x['wire_hex'])for x in events[:37])),generation=r,prefix_file_hashes={k:sha(v)for k,v in sorted(tree.items())},anchor_hashes={str(n):sha(a)for n,a in anchors.items()},prefix_files=len(tree),total_files=len(tree)+1),tree,anchors,fixture
def main():
 a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');o=a.parse_args();d,*_=build();p=D/'ORACLE.json';s=json.dumps(d,indent=2)+'\n'
 if o.write:p.write_text(s)
 else:assert p.read_text()==s
 print('Exact 37 observations, 11 bodies; generation',d['generation']['digest'],'native physical files',d['total_files'],flush=True)
if __name__=='__main__':main()
