#!/usr/bin/env python3
"""Independent original-context oracle, authentic prior same-running raw bytes."""
import sys,runpy,hashlib,struct,json,re,argparse
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;sys.dont_write_bytecode=True
sha=lambda b:hashlib.sha256(b).hexdigest()
le=lambda n:struct.pack('<Q',n)
nums=lambda a:le(len(a))+b''.join(le(x)for x in a)
hx=bytes.fromhex
def reference():
 old=sys.argv;sys.argv=[str(P/'archive-contextual-depth-pruning/generate.py'),'--check']
 try:x=runpy.run_path(sys.argv[0],run_name='independent_previous_depth')
 finally:sys.argv=old
 return x
def build():
 x=reference();rows=x['rows'];ancestor=x['ancestor'];chain=x['chain'];depth=x['depth'];N=x['N'];ids=x['ids'];context=x['report']['digest'];pin=x['PIN']
 c=P/'archive-live-ibd-state-loopback/ACTUAL-LIVE-STATE-IBD.json'
 assert sha(c.read_bytes())=='92760635126ea2e8d239e8f4f426c27e365aca0b194d791d826f960dd60cdad1'
 capture=json.loads(c.read_text());events=capture['events'];assert len(events)==456 and capture['wire_and_state_same_running_native_process'] and not capture['current_admission']
 for e in events:
  w=hx(e['wire_hex']);assert len(w)==e['wire_bytes'] and sha(w)==e['wire_sha256']
 trusted=events[257:314];headers=[e for e in events[317:]if e['direction']=='recv' and e['field']==41]
 assert len(trusted)==57 and trusted[0]['direction']=='send' and len(headers)==5
 hpin=sha(b'KBRGIBD1'+le(len(headers))+b''.join(le(e['wire_bytes'])+hx(e['wire_hex'])for e in headers))
 tpin=sha(b'KBATRW01'+le(len(trusted))+b''.join(bytes([e['direction']=='recv'])+le(e['wire_bytes'])+hx(e['wire_hex'])for e in trusted))
 assert hpin=='e37d77c565d3e041e2a4e0a0adb57d38ac526c9639385b7ef6f2de069daa8279'
 assert tpin=='56953df40c7cd028a393ef45532b43dd2ba3991c38629dd8d02ec5468af8f5f9'
 old=json.loads((P/'archive-observed-trusted-retained-context/source-receipt.json').read_text())
 assert old['capture_pin']==tpin
 full=old['full_rows'];point,high=206,320;path=[];j=high
 while j!=point:path.append(j);j=rows[j]['selected']
 path=[point]+path[::-1];assert len(path)==42
 order=[j for i in path[1:]for j in rows[i]['blue']if not ancestor(j,point)]+[high]
 witness=json.loads((P/'archive-ibd-witness-loopback/FIXTURES.json').read_text())
 assert order==witness['header_body_order'] and path==witness['chain'] and len(order)==115
 assert set(order)=={j for j in range(high+1)if ancestor(j,high)and not ancestor(j,point)}
 z=b'KBRDP001'+hx(pin)+hx(context)+hx(hpin)+hx(tpin)+le(point)+le(high)+nums(path)+le(len(order))
 overlap=[];miss=[];mr_count=fp_count=0;records=[]
 for j in order:
  r=rows[j];sp=r['selected'];known=sum(ancestor(point,p)for p in r['direct']);selected=chain(point,sp);old=j in full
  assert all(p<j and (p in order or ancestor(p,point))for p in r['direct'])
  if old:
   assert known==0;overlap.append(j);mr=fp=N
  else:
   assert known>0
   if not selected:miss.append(j)
   mr=depth(sp,r['score'],point,128);fp=depth(sp,r['score'],point,200)
   mr_count+=mr==N;fp_count+=fp==N
  z+=le(j)+ids[j]+le(sp)+bytes([old])+le(known)+bytes([selected])+le(mr)+le(fp)+le(r['merge_root'])+le(r['finality'])
  records.append(dict(row=j,id=ids[j].hex(),selected_parent=sp,trusted_overlap=old,known_future_parents=known,selected_contains_point=selected,merge_root=mr,finality=fp,original_merge_root=r['merge_root'],original_finality=r['finality']))
 assert overlap==[204,205,207,208,210,209] and miss==[212,214,216,217,218] and mr_count==fp_count==109
 return dict(scope='actual prior live raw and independent original retained source, archive-only context, no valid/current status',source=pin,original_context=context,header_pin=hpin,trusted_pin=tpin,digest=sha(z),point=point,high=high,received=115,trusted_overlap=overlap,selected_path=path,contextual_rows=109,selected_excludes_point=miss,origin_merge=mr_count,origin_finality=fp_count,reference_original=True,historical_point_proof_join_required=True,actual_valid_status=False,current_allowed=False,prior_actual_capture=sha(c.read_bytes()),records=records)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args()
 d=build();text=json.dumps(d,indent=2,sort_keys=True)+'\n';p=H/'source-receipt.json'
 if o.check:assert p.read_text()==text
 else:p.write_text(text)
 print({k:v for k,v in d.items()if k not in ('records','selected_path')},flush=True)
