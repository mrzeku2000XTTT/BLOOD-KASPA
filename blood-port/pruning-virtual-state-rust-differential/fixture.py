#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,gzip,runpy,argparse,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'pruning-point-transactions-rust-differential'
assert sha((Q/'SOURCE-SHA256.txt').read_bytes())=='dda2963633a41c8b095fc75b4367aee59fddf5726a0a230a85391ac7b0b0715b'
for l in (Q/'SOURCE-SHA256.txt').read_text().splitlines():
 d,k=l.split(maxsplit=1);assert sha((Q/k).read_bytes())==d,k
for k,d in {'active-sequence-state/generate.py':'54bc33dc8ca1a2e807afe9a1baa7b453d020a3ab71e85435c66bad12289687f0','genesis-coinbase-archive-extended/generate.py':'41f6f0e40f1fa9c3f9b22e14383a902c44a766d19ed2809bf3a8097e46c6a012','utxo-commitment/generate_fixtures.py':'ac8ea26364ddb0679ee5fe58088dfe58ec9f4e539d21d844db8fd56310a61afa'}.items():assert sha((P/k).read_bytes())==d,k
previous=runpy.run_path(str(Q/'fixture.py'),run_name='prior_point_fixture')
t=previous['t'];u=previous['u'];le=lambda n,w=8:int(n).to_bytes(w,'little');hx=bytes.fromhex
# Load only previously established independent primitive definitions, not
# historical replay or generated fixture mutation.
e={'__file__':str(P/'genesis-coinbase-archive-extended/generate.py')}
exec(compile(Path(e['__file__']).read_text().split('source=[fixture')[0],e['__file__'],'exec'),e)
b3=e['b3'];seqsrc=P/'active-sequence-state/generate.py'
s=seqsrc.read_text();g={'b3':b3,'le':le,'Z':bytes(32)}
exec(compile(s[s.index('def branch(a,b):'):s.index('def raw_source(')],str(seqsrc),'exec'),g)
CB=b'\1'+bytes(19);NATIVE=bytes(20)
def key(id):return b3('SeqCommitLaneKey',id)
def encode(x):
 n=(x.bit_length()+7)//8;m=x<<(8*(3-n))if n<=3 else x>>(8*(n-3))
 if m>0x7fffff:m>>=8;n+=1
 return (n<<24)|m
def main(o,write):
 previous['generate'](o,False);src=(previous['src']).read_bytes();assert sha(src)=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970';all_rows=gzip.decompress(src).splitlines()[1:];a=[json.loads(x)for x in all_rows[:605]];hs=[x['header']for x in a];actual_children={206:[],602:[]}
 for i,line in enumerate(all_rows):
  child=json.loads(line)['header']['parentsByLevel']
  for n in actual_children:
   if child and child[0]==[hs[n]['hash']]:actual_children[n].append(i)
 assert actual_children=={206:[],602:[603,604]}
 ix={h['hash']:i for i,h in enumerate(hs)}
 windows=json.loads((H/'WINDOWS.json').read_text());old=json.loads((Q/'FIXTURES.json').read_text());caps=u['captures']()
 comp=json.loads((P/'pruning-utxo-chunk-rust-differential/COMPARISON.json').read_text())
 cases=[];lines=['KBVIRT01','2'];gold=['namespace kaspa.historical_indexed'];wgold=['namespace kaspa.historical_indexed']
 def hcode(x):return 'point_hex(b"'+(x if isinstance(x,str)else x.hex())+'")'
 ser=t['scope']['serialize'];rb=t['rb'];rr=t['rr'];dec=e['env']['pe']['decode']
 for i,(n,w,f)in enumerate(zip([206,602],windows['cases'],old['cases'])):
  h=hs[n];point=hx(h['hash']);daa=w['daa'];blue=w['blue'];assert w['selected']==point.hex() and daa==h['daaScore']+1 and blue==h['blueScore']+1
  ds=w['daa_samples'];ps=w['pmt_samples'];remove=min(ds,key=lambda q:(hs[q]['timestamp'],int(hs[q]['blueWork'],16),hs[q]['hash']))
  target=encode(min((1<<255)-1,sum(dec(hs[q]['bits'])for q in ds if q!=remove)//(len(ds)-1)*max(1,max(hs[q]['timestamp']for q in ds)-hs[remove]['timestamp'])//((len(ds)-1)*2000)))
  times=sorted(hs[q]['timestamp']for q in ps);k=min(11,len(times));end=(len(times)+k+1)//2;assert target==w['bits'] and (sum(times[end-k:end])+k//2)//k==w['pmt']
  txs=a[n]['transactions'];wire=caps[n];row_full=u['typed'](u['unique'](wire[25])[25]);rows=[dict(id=x,index=y,value=z,daa=d,coinbase=bool(c),version=v,script=sc,creator=-1)for x,y,z,d,c,v,sc,cv in row_full if not cv];assert len(rows)==len(row_full)
  before=ser([rb(x)for x in rows]);assert sha(before)==comp['cases'][i]['final']['serialized_sha256'] and rr(rows).hex()==f['root']
  removed=[];added=t['outrows'](txs[0],daa,True,n)
  for x in f['ordinary']:
   prev=x['spent'];z=next(z for z in rows if z['id']==hx(prev['id']) and z['index']==prev['index']);removed.append(z)
   oo=t['outrows'](txs[x['ordinal']],daa,False,n);added+=oo
  final=t['apply'](rows,removed,added);root=rr(final);after=ser([rb(x)for x in final]);assert len(final)==len(rows)-len(removed)+len(added)
  for z in (60,61):(o/f'point{n}-wire{z}.bin').write_bytes(wire[z])
  md=u['unique'](u['unique'](wire[60])[60]);lanes=u['lanes'](u['unique'](wire[61])[61]);parents={}
  for lk,tip,score,proof in lanes:
   lane=CB if lk==key(CB)else NATIVE;assert lk==key(lane);parents[lk]=dict(id=lane,tip=tip,last=score)
  assert g['lane_root'](parents)==md[1][:32]
  # Exact original parent seq uses already validated observed snapshot;
  # select shortcut via original canonical first-parent chain, no invented
  # prior or arbitrary parent-state truth.
  history=[];j=n
  while True:
   q=hs[j];history.append((hx(q['hash']),q['blueScore'],hx(q['acceptedIdMerkleRoot'])))
   if j==0:break
   j=ix[q['parentsByLevel'][0][0]]
  history.reverse();parent=dict(id=point,blue=h['blueScore'],timestamp=h['timestamp'],seq=hx(h['acceptedIdMerkleRoot']),lanes=parents,history=history)
  sc=next(z for z in reversed(history)if z[1]<=blue-201);p_parent=next(z for z in reversed(history)if z[1]<=h['blueScore']-201);assert p_parent[0].hex() in ['fb73a28b138713edb53905771d9f1e10faeef72b27ebe1aa8ce533ae807b1f31','ab7af148cea92b1d0d1466efbc95da8d40e45ac0fb2cb97273e9544c03b4ce9d']
  source=dict(id=point,work=hx(h['blueWork']),payload=hx(txs[0]['payload']),accepted=[dict(ordinal=k,id=t['tid'](v),version=v['version'],lane=hx(v['subnetworkId']))for k,v in enumerate(txs)])
  # A virtual is not a canonical block; the placeholder id is deliberately
  # not used in commitment calculation. Actual 603/604 have same state.
  b=dict(id=b'\x00'*32,selected=point,blue=blue,daa=daa,timestamp=h['timestamp']);state,seq=g['calc'](parent,b,[source],200)
  assert seq['shortcut']==sc
  if n==602:
   for j in (603,604):
    ch=hs[j];assert ch['parentsByLevel'][0]==[h['hash']] and ch['daaScore']==daa and ch['bits']==w['bits'] and ch['utxoCommitment']==root.hex() and ch['acceptedIdMerkleRoot']==seq['sequence'].hex()
  lines.append(' '.join(map(str,[n,daa,w['bits'],w['pmt'],blue,len(rows),len(final),len(added),len(removed),sum(z['fee']for z in f['ordinary']),root.hex(),seq['sequence'].hex(),before.hex(),after.hex(),len(txs)]))+' '+' '.join(z.hex()for z in [t['tid'](v)for v in txs]))
  def typed(x):return dict(id=x['id'].hex(),index=x['index'],amount=x['value'],daa=x['daa'],coinbase=x['coinbase'],version=x['version'],script=x['script'].hex())
  c=dict(row=n,point=h['hash'],before_root=f['root'],after_root=root.hex(),before_serial_sha256=sha(before),after_serial_sha256=sha(after),before_count=len(rows),after_count=len(final),add=[typed(x)for x in added],remove=[typed(x)for x in removed],daa=daa,bits=w['bits'],pmt=w['pmt'],blue=blue,point_timestamp=h['timestamp'],point_work=h['blueWork'],point_seq=h['acceptedIdMerkleRoot'],point_blue=h['blueScore'],fee=sum(z['fee']for z in f['ordinary']),accepted_ids=f['tx_ids'],subsidy=int.from_bytes(hx(txs[0]['payload'])[8:16],'little'),parent_smt_root=md[1][:32].hex(),parent_smt_payload=md[1][32:64].hex(),parent_smt_parent_seq=md[1][64:].hex(),parent_old_shortcut=p_parent[0].hex(),parent_old_shortcut_seq=p_parent[2].hex(),shortcut=sc[0].hex(),shortcut_seq=sc[2].hex(),shortcut_blue=sc[1],sequence=seq['sequence'].hex(),context=seq['context'].hex(),after_lanes_root=seq['lanes_root'].hex(),active_before=seq['active_before'],active_after=seq['active_after'],parent_lanes=[dict(key=k.hex(),id=v['id'].hex(),tip=v['tip'].hex(),score=v['last'])for k,v in parents.items()],after_lanes=[dict(key=k.hex(),id=v['id'].hex(),tip=v['tip'].hex(),score=v['last'])for k,v in state['lanes'].items()],actual_children=[603,604]if n==602 else [])
  cases.append(c)
  # Original complete selected-chain header preimages from preceding
  # shortcut to point, supplied as real source, not a caller-trust flag.
  # Only tiny exact header subset to prove new cutoff.
  sc_indices=[];j=n
  while True:
   sc_indices.append(j)
   if hs[j]['hash']==p_parent[0].hex():break
   j=ix[hs[j]['parentsByLevel'][0][0]]
  gold.append(f'priv fn vh{n}()->Vec<Vec<u8>>{{['+','.join(hcode(t['hb'](hs[j]))for j in sc_indices)+']}')
  # Read-only data helper; expected public constraints generated from original source.
  struct=f'VirtualPins{{row:{n},daa:{daa},bits:{w["bits"]}u32,pmt:{w["pmt"]},blue:{blue},after_root:{hcode(root)},after_seq:{hcode(seq["sequence"])},after_count:{len(final)},add:{len(added)},remove:{len(removed)},parent_root:{hcode(md[1][:32])},parent_payload:{hcode(md[1][32:64])},parent_seq_ref:{hcode(md[1][64:])},old_shortcut:{hcode(p_parent[0])},shortcut:{hcode(sc[0])},shortcut_seq:{hcode(sc[2])},after_lanes:{hcode(seq["lanes_root"])},context:{hcode(seq["context"])},daa_ids:['+','.join(hcode(hs[j]['hash'])for j in ds)+'],pmt_ids:['+','.join(hcode(hs[j]['hash'])for j in ps)+']}';
  gold.append(f'priv fn vp{n}()->VirtualPins{{'+struct+'}')
  lane_code=[]
  for k,v in parents.items():lane_code.append(f'VirtualLane{{id:{hcode(v["id"])},key:{hcode(k)},tip:{hcode(v["tip"])},score:{v["last"]}}}')
  gold.append(f'priv fn vl{n}()->Vec<VirtualLane>{{['+','.join(lane_code)+']}')
  wgold.append(f'priv fn wd{n}()->Vec<Vec<u8>>{{['+','.join(hcode(t['hb'](hs[j]))for j in ds)+']}')
  wgold.append(f'priv fn wm{n}()->Vec<Vec<u8>>{{['+','.join(hcode(t['hb'](hs[j]))for j in ps)+']}')
  wgold.append(f'priv fn ws{n}()->Vec<u8>{{{hcode(bytes.fromhex(sha(wire[60])))}}}')
  wgold.append(f'priv fn wl{n}()->Vec<u8>{{{hcode(bytes.fromhex(sha(wire[61])))}}}')
 (o/'virtual.txt').write_text('\n'.join(lines)+'\n')
 r=dict(scope='actual selected-parent p602 virtual state matches genuine original 603 and 604 headers, hypothetical p206 solely selected point and actual archived inputs, no current authority',prior_ledger=sha((Q/'SOURCE-SHA256.txt').read_bytes()),windows_sha256=sha((H/'WINDOWS.json').read_bytes()),virtual_input_sha256=sha((o/'virtual.txt').read_bytes()),cases=cases)
 for k,v in [('FIXTURES.json',json.dumps(r,indent=2,sort_keys=True)+'\n'),('virtual_gold.blood','\n'.join(gold)+'\n'),('virtual_window_gold.blood','\n'.join(wgold)+'\n')]:
  p=H/k
  if write:p.write_text(v)
  else:assert p.read_text()==v,k
 print(json.dumps([{k:v for k,v in c.items()if k in ['row','after_root','sequence','after_count','daa','bits','pmt','shortcut_blue','fee']}for c in cases],indent=2))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--stage',required=True,type=Path);a.add_argument('--write',action='store_true');x=a.parse_args();main(x.stage,x.write)
