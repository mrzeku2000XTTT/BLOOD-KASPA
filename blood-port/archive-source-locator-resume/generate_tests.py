"""Deterministically render the two previously tested Blood files from pinned original public headers.
No network or compilation; no materialized archive inputs are checked in.
"""
import argparse,gzip,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent
T={'small_tests.blood': '32eba0517573a432f447029c865524898825fe10ef54b51c1e4ab57ea4c9126e', 'large_tests.blood': '92d3526fdeeab730d9cbe843db2613f5d3f2b176225685836d4216b165436cbd'}
def render(upstream,out):
 F=json.loads((H/'fixtures.json').read_text())
 source_file=upstream/F['source'];assert hashlib.sha256(source_file.read_bytes()).hexdigest()==F['source_sha256']
 with gzip.open(source_file,'rt') as f:
  cfg=json.loads(next(f));assert cfg['skip_proof_of_work'];rows=[json.loads(next(f))['header']for _ in range(221)]
 def le(x,n=8):return x.to_bytes(n,'little')
 def hb(h):
  data=le(h['version'],2)+le(len(h['parentsByLevel']))
  for lev in h['parentsByLevel']:data+=le(len(lev))+b''.join(bytes.fromhex(x)for x in lev)
  data+=b''.join(bytes.fromhex(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
  data+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
  work=bytes.fromhex(h['blueWork']).lstrip(bytes([0]))
  return data+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
 for row in rows:assert hashlib.blake2b(hb(row),key=b'BlockHash',digest_size=32).hexdigest()==row['hash']
 for count,pin in F['pins'].items():
  n=int(count);data=b'KBARCH01'+bytes([1])+le(n)
  for h in rows[:n]:
   raw=hb(h);data+=bytes.fromhex(h['hash'])+le(len(raw))+raw
  assert hashlib.sha256(data).hexdigest()==pin
 def hx(i):return bytes.fromhex(rows[i]['hash'])
 def source(n):
  q=rows[:n];return 'fn source_input()->Vec<kaspa.archive_authority.HeaderInput>{let v:Vec<kaspa.archive_authority.HeaderInput>=[]\n'+''.join('v.push(kaspa.archive_authority.HeaderInput{id:decode("'+h['hash']+'"),preimage:decode("'+hb(h).hex()+'")})\n'for h in q)+'move v\n}\n'
 scenarios=F['cases'];out.mkdir(parents=True,exist_ok=True)
 # Tests: assemble one sealed source once per native test, then each
 # scenario gets a cloned view inside the same capability-free module.
 for label,n in [('small',25),('large',212)]:
  tests=['namespace kaspa.archive_locator_resume',source(n)]
  testname=label+' exact original source membership and renegotiation'
  tests+=['test "'+testname+'"{','let .Ok(src)=open_source(source_input()) else{assert false;return}']
  # Always use originally valid source rows, even negative peer frames. 
  for k,c in enumerate(r for r in scenarios if r['count']==n):
   if c['name']=='restart_limit':continue
   for pv in [10,11]:
    sid=f's{k}_{pv}'
    tests+=['let .Ok('+sid+')=start(src,'+str(pv)+',100) else{assert false;return}',f'assert {sid}.request==decode("{c["request_wire"][0]}")','let j'+sid+'=move '+sid+'.journey']
    for i,resp in enumerate(c['response_wire']):
     last=i==len(c['response_wire'])-1
     if c['name']=='wrong_anchor' and i==0:
      tests += [f'assert accept(mut j{sid},decode("{resp}"),{101+i}) is .Err(.Anchor)'];break
     if c['status']=='ERR' and last:
      tests += [f'assert accept(mut j{sid},decode("{resp}"),{101+i}) is .Err(.Session)'];break
     o=f'o{sid}_{i}';tests+=[f'let .Ok({o})=accept(mut j{sid},decode("{resp}"),{101+i}) else{{assert false;return}}',f'assert !{o}.current_authority&&!{o}.transmit_headers_allowed']
     if not last:tests += [f'assert {o}.request==.Some(decode("{c["request_wire"][i+1]}"))&&!{o}.negotiated']
     else:
      sink,known,point=map(int,c['outcome']);tests +=[f'assert {o}.negotiated&&{o}.sink==decode("{hx(sink).hex()}")&&{o}.common==decode("{hx(known).hex()}")&&{o}.pruning_point==decode("{hx(point).hex()}")',f'assert {o}.request.is_none()',f'assert {o}.restarts=={1 if "restart" in c["name"]else 0}']
  # 33 empty narrowed resets: run one loop of authentic repeated original prefixes.
  rst=next((c for c in scenarios if c['name']=='restart_limit'),None)
  if label=='small':
   tests+=['let .Ok(z)=start(src,11,100) else{assert false;return}','let j=move z.journey',
    'for i in 0..33{',f'let .Ok(x)=accept(mut j,decode("{rst["response_wire"][0]}"),101+2*i) else{{assert false;return}}',
    f'assert x.request==.Some(decode("{rst["request_wire"][1]}"))',
    f'let response=accept(mut j,decode("{rst["response_wire"][1]}"),102+2*i)',
    'if i<32{let .Ok(y)=response else{assert false;return};assert y.restarts==i+1&&y.request==.Some(decode("aa0300"))}else{assert response is .Err(.Session)}}']
   good=next(c for c in scenarios if c['name']=='small_direct')
   tests+=['let .Ok(z)=start(src,11,100) else{assert false;return}','let j=move z.journey', f'assert accept(mut j,decode("{good["response_wire"][0]}"),120100) is .Err(.Session)']
   tests+=['let .Ok(z)=start(src,11,100) else{assert false;return}','let j=move z.journey',f'let .Ok(x)=accept(mut j,decode("{good["response_wire"][0]}"),101) else{{assert false;return}}',f'assert accept(mut j,decode("{good["response_wire"][1]}"),10101) is .Err(.Session)']
  tests+=['}']
  tests+=['test "independent local source pin refuses an altered header"{','let rows=source_input();rows[1].preimage[0]=1;assert open_source(rows) is .Err(.LocalSource)','}']
  name=f'{label}_tests.blood';raw=('\n'.join(tests)+'\n').encode();assert hashlib.sha256(raw).hexdigest()==T[name],name;outfile=out/name;assert not outfile.exists();outfile.write_bytes(raw)
 print("Both exact generated Blood source SHA256 values reproduced",T)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 assert __debug__
 render(a.upstream,a.out)
