#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,runpy,argparse,sys,gzip,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w=8:int(n).to_bytes(w,'little');hx=bytes.fromhex
Q=P/'archive-utxo-relative-anchor';V=P/'pruning-virtual-state-rust-differential'
for q,ledger,d in [(Q,'PACKAGE-SHA256.txt','12b974fd05c29d0a4d8981b6d927d8efbb24ce25d747d90cd54784cf593ea487'),(V,'SOURCE-SHA256.txt','2fa890bf823a25a6bc2cda1837edca8a3351f1ac889d58d3a56e0dad2cb403f7')]:
 assert sha((q/ledger).read_bytes())==d
 # Package ledger paths are local package files.
 for l in (q/ledger).read_text().splitlines():
  v,k=l.split(maxsplit=1);assert sha((q/k).read_bytes())==v,k
prior=runpy.run_path(str(V/'fixture.py'),run_name='prior_virtual')
t=prior['t'];g=prior['g'];u=prior['u'];b3=prior['b3'];CB=prior['CB'];NATIVE=prior['NATIVE']
old=P/'historical-transaction-replay-later/generate_vectors.py';assert sha(old.read_bytes())=='c504951697eb8ed1006ab119c909a391aceb5bf336124c3cc812f27895d8c72b';later=runpy.run_path(str(old),run_name='actual_ordinary_source')
ROWS=[602,603,604,656,657];ROUTES=[(602,603),(603,604),(604,603),(603,602),(656,657),(657,656),(602,602)]
def snap(rows):return le(len(rows))+b''.join(le(len(x))+x for x in sorted(rows,key=lambda x:x[:36]))
def diff(a,b):
 x={r[:36]:r for r in a};y={r[:36]:r for r in b}
 return dict(add=[y[k]for k in sorted(y)if x.get(k)!=y[k]],remove=[x[k]for k in sorted(x)if y.get(k)!=x[k]])
def dpin(d):return sha(snap(d['add'])+snap(d['remove']))
def decode(r):
 assert len(r)>=63 and r[52] in (0,1) and int.from_bytes(r[55:63],'little')==len(r)-63
 return dict(id=r[:32],index=int.from_bytes(r[32:36],'little'),daa=int.from_bytes(r[36:44],'little'),value=int.from_bytes(r[44:52],'little'),coinbase=bool(r[52]),version=int.from_bytes(r[53:55],'little'),script=r[63:],creator=-1)
def read_anchor(o,pin):
 n=pin['row'];b=(o/f'anchor-{n}.bin').read_bytes();assert sha(b)==pin['wire']and b[:8]==b'KBANCH01'and int.from_bytes(b[8:16],'little')==n and b[16:48].hex()==pin['id']and b[48:80].hex()==pin['root'];i=80;c=int.from_bytes(b[i:i+8],'little');i+=8;rs=[]
 for _ in range(c):
  k=int.from_bytes(b[i:i+8],'little');i+=8;rs.append(b[i:i+k]);i+=k
 assert i==len(b)and c==pin['count']and sha(snap(rs))==pin['state'];return rs
def phys(r):
 d=decode(r);return d['id']+(le(d['index'],4).rstrip(b'\0')or bytes(1)),le(d['value'])+le(d['version'],2)+le(len(d['script']))+d['script']+le(d['daa'])+bytes([d['coinbase'],0])
def physical(rows,chain,ids):
 out={}
 for r in rows:
  k,v=phys(r);out[bytes([27])+k]=v
 for j,n in enumerate(chain):out[bytes([20])+le(j)]=hx(ids[n]);out[bytes([21])+hx(ids[n])]=le(j)
 out[bytes([22])]=le(len(chain)-1)
 return out
def ppin(p):return sha(le(len(p))+b''.join(le(len(k))+k+le(len(v))+v for k,v in sorted(p.items())))
def main(o,anchors,write):
 o.mkdir(parents=True,exist_ok=True);F=json.loads((Q/'FIXTURES.json').read_text());assert sha((anchors/'headers.bin').read_bytes())==F['header_sha256'];shutil.copyfile(anchors/'headers.bin',o/'headers.bin')
 pa={x['row']:x for x in F['state_witnesses']};past={n:read_anchor(anchors,pa[n])for n in pa}
 for n in pa:shutil.copyfile(anchors/f'anchor-{n}.bin',o/f'anchor-{n}.bin')
 src=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(src.read_bytes())==F['original']
 archive_lines=gzip.decompress(src.read_bytes()).splitlines()[1:];blocks=[json.loads(x) for x in archive_lines[:662]];h=[v['header']for v in blocks];ids=[x['hash']for x in h];ix={v:k for k,v in enumerate(ids)}
 full=P/'archive-continuous-pruning-full/source-receipt.json';ctx=prior['e'] # prior module's independent helper environment; use exact compressed-safe context reader
 wr=runpy.run_path(str(H/'window_reference.py'),run_name='virtual_windows');_,expected,_,_,_,_=wr['prior']['load_inputs']();frames={i:x for i,x in enumerate(expected)if i and i<=661}
 adv=P/'archive-continuous-pruning-advance/source-receipt.json';assert sha(adv.read_bytes())=='4762984fef597e4da727ad6e9030e847af9e81b4b75e97a8fe5c67ad210ccdce';af={x['row']:x for x in json.loads(adv.read_text())['frames']}
 windows={x['row']:x for x in json.loads((H/'WINDOWS.json').read_text())['cases']}
 actual_children={n:[]for n in ROWS}
 for i,line in enumerate(archive_lines):
  q=json.loads(line)['header']['parentsByLevel']
  for n in ROWS:
   if q and q[0]==[ids[n]]:actual_children[n].append(i)
 assert actual_children=={602:[603,604],603:[],604:[],656:[],657:[660,661]}
 seed=next(x for x in json.loads((V/'FIXTURES.json').read_text())['cases']if x['row']==602)
 def ancestry(n,base=0):
  p=[n]
  while p[-1]!=base:p.append(ix[h[p[-1]]['parentsByLevel'][0][0]])
  return p[::-1]
 def source(n,selected):
  ts=blocks[n]['transactions'];accepted=[dict(ordinal=i,id=t['tid'](v),version=v['version'],lane=hx(v['subnetworkId']))for i,v in enumerate(ts)if selected or i>0]
  return dict(id=hx(ids[n]),work=hx(h[n]['blueWork']),payload=hx(ts[0]['payload']),accepted=accepted)
 seedstate=dict(id=hx(ids[602]),blue=h[602]['blueScore'],timestamp=h[602]['timestamp'],seq=hx(h[602]['acceptedIdMerkleRoot']),lanes={hx(x['key']):dict(id=hx(x['id']),tip=hx(x['tip']),last=x['score'])for x in seed['parent_lanes']},history=[(hx(ids[i]),h[i]['blueScore'],hx(h[i]['acceptedIdMerkleRoot']))for i in ancestry(602)])
 assert g['lane_root'](seedstate['lanes']).hex()==seed['parent_smt_root']
 states={602:seedstate};details={602:dict(lanes_root=hx(seed['parent_smt_root']),payload_context=hx(seed['parent_smt_payload']),shortcut=(hx(seed['parent_old_shortcut']),h[ix[seed['parent_old_shortcut']]]['blueScore'],hx(seed['parent_old_shortcut_seq'])))}
 seq_checked=[]
 def ensure(n):
  if n in states:return states[n]
  x=af[n];sp=x['selected'];assert frames[n]['selected']==sp and frames[n]['blue']==x['merges'] and not frames[n]['red'] and x['declined']==0
  parent=ensure(sp);sources=[source(i,j==0)for j,i in enumerate(x['merges'])];assert sum(len(s['accepted'])for s in sources)==x['accepted']+1
  tx=dict(id=hx(ids[n]),selected=parent['id'],blue=h[n]['blueScore'],daa=h[n]['daaScore'],timestamp=h[n]['timestamp'])
  st,q=g['calc'](parent,tx,sources,200);assert st['seq'].hex()==h[n]['acceptedIdMerkleRoot']==x['sequence'];states[n]=st;details[n]=q;seq_checked.append(n);return st
 def ser(rows):return t['scope']['serialize']([t['rb'](decode(r))for r in rows])
 def root(rows):return hashlib.blake2b(ser(rows),digest_size=32,key=b'MuHashFinalize').hexdigest()
 cases=[];virt={};text=['KBVCREF1',str(len(blocks)),*[(ids[i]+' '+str(ix[x['parentsByLevel'][0][0]])if i else ids[0]+' 65535')for i,x in enumerate(h)],str(len(ROWS))]
 gold=['namespace kaspa.archive_relative_anchor']
 def b(x):return 'vphex(b"'+(x if isinstance(x,str)else x.hex())+'")'
 for n in ROWS:
  parent=ensure(n);q=details[n];w=windows[n];ds=w['daa_samples'];ps=w['pmt_samples'];dec=prior['e']['env']['pe']['decode']
  remove=min(ds,key=lambda j:(h[j]['timestamp'],int(h[j]['blueWork'],16),h[j]['hash']))
  expected_bits=prior['encode'](min((1<<255)-1,sum(dec(h[j]['bits'])for j in ds if j!=remove)//(len(ds)-1)*max(1,max(h[j]['timestamp']for j in ds)-h[remove]['timestamp'])//((len(ds)-1)*2000)))
  times=sorted(h[j]['timestamp']for j in ps);k=min(11,len(times));end=(len(times)+k+1)//2;assert expected_bits==w['bits'] and (sum(times[end-k:end])+k//2)//k==w['pmt']
  ts=blocks[n]['transactions'];rows=[decode(x)for x in past[n]];assert root(past[n])==pa[n]['root'];assert t['body']['merkle']([t['txhash'](v)for v in ts]).hex()==h[n]['hashMerkleRoot']
  own=[later['verify_archive'](v,rows,h[n]['daaScore'],n,i)for i,v in enumerate(ts[1:],1)]
  # Roots are derived by independently validating point own signed output,
  # then retiming outputs to the actual singleton virtual acceptance DAA.
  adds=t['outrows'](ts[0],w['daa'],True,n);rem=[]
  for i,z in enumerate(own,1):rem.append(z['spent']);adds+=t['outrows'](ts[i],w['daa'],False,n)
  final=t['apply'](rows,rem,adds);vr=sorted([t['rb'](r)for r in final],key=lambda x:x[:36]);virt[n]=vr;d=diff(past[n],vr)
  st,s=g['calc'](parent,dict(id=bytes(32),selected=hx(ids[n]),blue=w['blue'],daa=w['daa'],timestamp=h[n]['timestamp']),[source(n,True)],200)
  children=[j for j,x in enumerate(h)if x['parentsByLevel'] and x['parentsByLevel'][0]==[ids[n]]]
  assert children==({602:[603,604],657:[660,661]}.get(n,[]))
  for j in children:
   assert (root(vr),s['sequence'].hex(),w['daa'],w['bits'])==(h[j]['utxoCommitment'],h[j]['acceptedIdMerkleRoot'],h[j]['daaScore'],h[j]['bits'])
  # Parent commitment binds parent lanes via previous actual shortcut,
  # payload/context and selected parent header sequence.
  pp=ix[h[n]['parentsByLevel'][0][0]];prev=hx(h[pp]['acceptedIdMerkleRoot'])
  c=dict(row=n,id=ids[n],past_count=len(past[n]),past_root=pa[n]['root'],past_digest=pa[n]['state'],count=len(vr),root=root(vr),sequence=s['sequence'].hex(),past_sequence=h[n]['acceptedIdMerkleRoot'],state_digest=sha(snap(vr)),delta=dpin(d),added=len(d['add']),removed=len(d['remove']),daa=w['daa'],bits=w['bits'],pmt=w['pmt'],blue=w['blue'],point_blue=h[n]['blueScore'],timestamp=h[n]['timestamp'],fee=sum(z['fee']for z in own),own_storage=[z['storage']for z in own],actual_children=children,context=s['context'].hex(),lanes_root=s['lanes_root'].hex(),shortcut=ix[s['shortcut'][0].hex()],shortcut_seq=s['shortcut'][2].hex(),parent_root=q['lanes_root'].hex(),parent_payload=q['payload_context'].hex(),parent_prev=prev.hex(),parent_shortcut_seq=q['shortcut'][2].hex(),parent_shortcut=ix[q['shortcut'][0].hex()],accepted_ids=[v['id'].hex()for v in source(n,True)['accepted']],parent_lanes=[dict(id=v['id'].hex(),key=k.hex(),tip=v['tip'].hex(),score=v['last'])for k,v in parent['lanes'].items()],after_serial_sha256=sha(ser(vr)))
  cases.append(c)
  chain=ancestry(n,602);text += [' '.join(map(str,[n,c['root'],c['sequence'],c['daa'],c['bits'],c['pmt'],c['blue'],sha(snap(vr)),len(chain),*chain,len(vr)])),*[r.hex()for r in vr]]
  fdata=f'CandidatePins{{row:{n},id:{b(c["id"])},past_root:{b(c["past_root"])},past_digest:{b(c["past_digest"])},count:{c["count"]},root:{b(c["root"])},sequence:{b(c["sequence"])},past_sequence:{b(c["past_sequence"])},state_digest:{b(c["state_digest"])},delta_pin:{b(c["delta"])},daa:{c["daa"]},bits:{c["bits"]}u32,pmt:{c["pmt"]},blue:{c["blue"]},point_blue:{c["point_blue"]},timestamp:{c["timestamp"]},fee:{c["fee"]},context:{b(c["context"])},lanes_root:{b(c["lanes_root"])},shortcut:{c["shortcut"]},shortcut_seq:{b(c["shortcut_seq"])},parent_root:{b(c["parent_root"])},parent_payload:{b(c["parent_payload"])},parent_prev:{b(c["parent_prev"])},parent_shortcut:{c["parent_shortcut"]},parent_shortcut_seq:{b(c["parent_shortcut_seq"])},work:{b(h[n]["blueWork"].zfill(48))},miner_payload:{b(ts[0]["payload"])},actual_child:{str(bool(children)).lower()},'
  fdata+='own_add:['+','.join(b(x)for x in d['add'])+'],own_remove:['+','.join(b(x)for x in d['remove'])+'],lanes:['+','.join(f'kaspa.active_sequence.Lane{{id:{b(v["id"])},key:{b(v["key"])},tip:{b(v["tip"])},last_blue:{v["score"]}}}'for v in c['parent_lanes'])+'],accepted:['+','.join(f'kaspa.active_sequence.Accepted{{ordinal:{v["ordinal"]},id:{b(v["id"])},version:{v["version"]}u16,lane_id:{b(v["lane"])}}}'for v in source(n,True)['accepted'])+']}'
  gold.append(f'priv fn cv{n}()->CandidatePins{{'+fdata+'}')
 reports=[];text.append(str(len(ROUTES)))
 for x,y in ROUTES:
  a,bp=ancestry(x,602),ancestry(y,602);k=0
  while k<min(len(a),len(bp))and a[k]==bp[k]:k+=1
  assert k>0;rem=a[k:][::-1];add=bp[k:];split=a[k-1];d=diff(virt[x],virt[y]);pre=physical(virt[x],a,ids);post=physical(virt[y],bp,ids)
  r=dict(from_row=x,to_row=y,split=split,reverse=rem,forward=add,added=len(d['add']),removed=len(d['remove']),diff=dpin(d),before=ppin(pre),after=ppin(post),old_high=len(a)-1,new_high=len(bp)-1,old_root=root(virt[x]),new_root=root(virt[y]),old_sequence=next(c['sequence']for c in cases if c['row']==x),new_sequence=next(c['sequence']for c in cases if c['row']==y))
  r['batch_ops']=len(d['add'])+len(d['remove'])+1+2*(len(rem)+len(add))+1
  reports.append(r);text.append(' '.join(map(str,[x,y,split,len(rem),*rem,len(add),*add,len(d['add']),len(d['remove']),r['diff'],r['before'],r['after'],r['batch_ops']])))
  gold.append(f'priv fn plan{x}_{y}()->RoutePins{{RoutePins{{from_row:{x},to_row:{y},split:{split},reverse:{rem},forward:{add},adds:{r["added"]},removes:{r["removed"]},delta:{b(r["diff"])},before:{b(r["before"])},after:{b(r["after"])},operations:{r["batch_ops"]}}}}}')
 (o/'commit-input.txt').write_text('\n'.join(text)+'\n')
 r=dict(scope='exact archival past-state anchors and sole-parent virtual candidates; p602,p657 genuine child roots, p603,p604,p656 hypothetical singleton, no actual live virtual state',prior_relative_ledger=sha((Q/'PACKAGE-SHA256.txt').read_bytes()),prior_virtual_ledger=sha((V/'SOURCE-SHA256.txt').read_bytes()),input_sha256=sha((o/'commit-input.txt').read_bytes()),header_source=F['header_sha256'],sequence_checked=seq_checked,cases=cases,routes=reports)
 for name,z in [('FIXTURES.json',json.dumps(r,indent=2,sort_keys=True)+'\n'),('gold.blood','\n'.join(gold)+'\n')]:
  p=H/name
  if write:p.write_text(z)
  else:assert p.read_text()==z,name
 print('actual virtual candidate/reorg counts',[(c['row'],c['count'],c['root'][:8],c['sequence'][:8],c['own_storage'])for c in cases],[(r['from_row'],r['to_row'],r['removed'],r['added'])for r in reports])
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--anchors',required=True,type=Path);a.add_argument('--write',action='store_true');x=a.parse_args();main(x.stage,x.anchors,x.write)
