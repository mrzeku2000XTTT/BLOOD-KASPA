#!/usr/bin/env python3
"""Native Rust upstream estimator (+ single-leaf std adapter), independent fixtures."""
import argparse,hashlib,json,math,os,shutil,struct,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
refs={
'mining/src/feerate/mod.rs':'4d2e46ad31c356e84a9e148dbf9d96cd4d4fa6c4e8f191321bafa853e3b2a443',
'mining/src/mempool/model/frontier.rs':'44c2487ee19f19db645770807762a25688e82d2cbc1a382a06eb4bd5d33878e6',
'mining/src/mempool/model/frontier/feerate_key.rs':'9fbfe3a284e0468117abc6a17034b3c42577fa9cfbb05e2caa2333a97f861a0d',
'mining/src/mempool/model/frontier/search_tree.rs':'22923a0fd5c043f13c2cf8f88a63dc172c0f10816728c490f87a29cbaa64bc7a',
'mining/src/mempool/model/frontier/selectors.rs':'edc109d0cf29561c30f984dc33ee67e35fbe5f83b17b9224e3e3e2efdc0e020e',
'mining/src/mempool/config.rs':'862f3161f6561c300de83a6d97f2b1ede25e7c2a30117f78737fb44502a23bf7',
'mining/src/manager.rs':'c784b12d49a362feee87b237fc53fdd9c58fe4f24ea243ad95fb65a513bf26cc',
'mining/src/mempool/model/transactions_pool.rs':'efe1a2ceecb22890b6a86a1ae9eba9fe8d3ceeb59c00a0dd76b626082b5b396d',
'rpc/service/src/service.rs':'0b0a85b1f6dd61bcd916d9b4d0f825e0dc586b51c15fb9eb9f258c9a111ce079',
'rpc/service/src/converter/feerate_estimate.rs':'27bb4c378e745ae0afd07da841fa4e907c72bfca453e17b7be81cdce9fc78c31',
'rpc/grpc/core/src/convert/feerate_estimate.rs':'4123bed26386f734e65e508cf82d6853fdb9372391271575c1f4fbf14b013806',
'rpc/grpc/core/proto/rpc.proto':'0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06',
'consensus/core/src/mass/mod.rs':'044a6922ac8b3638ef720e90228323c578cad3a7236537513da8a9a423452718',
'consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233',
'testing/integration/src/consensus_integration_tests.rs':'e285030fa4a016de54ad62dbd2b93f3482e4ad3f459319898bc8d0aafd4bcab4',
}
def bits(x):return struct.unpack('<Q',struct.pack('<d',x))[0]
def num(i):return struct.unpack('<d',struct.pack('<Q',i))[0]
def ins(x):return ['i',x['id'],x['fee'],x['mass']]
def key(i,fee,mass):return dict(id=(bytes([i])*32).hex(),fee=fee,mass=mass)
def curve(w,c,target,min):
 def tt(f):return c*w/(f*f*f)+c
 def rate(t):return ((c*w/t)/(1-c/t))**(1/3)
 def q(lo,hi,f):
  if lo==hi or not c or not w:return lo
  z1=c*w/(-2*(lo*lo));z2=c*w/(-2*(hi*hi));z=f*z2+(1-f)*z1
  return ((c*w)/(-2*z))**.5
 high=max(rate(target),min);low=max(rate(3600),q(min,high,.25));normal=max(rate(60),q(low,high,.66));mid=max(rate(1800),q(min,high,.5))
 return [bits(x)for v in (high,normal,mid,low)for x in (v,tt(v))]
def window(args,ops):
 bps,cap,min=args;avg=2036.;active={}
 for op in ops:
  if op[0]=='i':
   _,id,fee,mass=op;assert id not in active;active[id]=(fee,mass)
   avg=avg*.99999+float(mass)*(1-.99999)
  else:del active[op[1]]
 def wt(k):
  r=float(k[0])/float(k[1]);return r*r*r
 a=sorted(((*v,k)for k,v in active.items()),key=lambda k:(wt(k),k[0],k[2]))
 def weight(n):
  total=0.
  for k in a[:n]:total+=wt(k)
  return total
 n=len(a);total=weight(n);mass=sum(k[1]for k in a);avail=float(cap);c=avg/(avail*bps);w=total;r=0
 while r<n:
  i=n-r-1;avail-=a[i][1]
  if avail<=avg:break
  nc=avg/(avail*bps);nw=weight(i)
  if nc*nw+nc<c*w+c:c,w=nc,nw;r+=1
  else:break
 return [n,mass,bits(avg),bits(total),bits(w),bits(c)],r,curve(w,c,1/float(bps),min/1000)
def fn(s,name):
 start=s.index('    pub fn '+name+'(');a=s.index('{',start);level=1;i=a+1
 while level:
  level+=(s[i]=='{')-(s[i]=='}');i+=1
 return s[start:i]
def rust_run(cases):
 c=os.environ.get('RUSTC')or shutil.which('rustc')
 if not c:raise SystemExit('RUSTC must point to a local Rust 1.85+ compiler (offline, no cargo/deps)')
 version=subprocess.check_output([c,'--version'],text=True).strip()
 with tempfile.TemporaryDirectory(prefix='fee-original-rust-')as t:
  p=Path(t);shutil.copyfile(H/'reference_adapter.rs',p/'main.rs')
  orig=(R/'mining/src/feerate/mod.rs').read_text()
  (p/'feerate.rs').write_text(orig+'\n// test-only read access\npub fn inspect(e:&FeerateEstimator)->(f64,f64){(e.total_weight,e.inclusion_interval)}\n')
  m=fn((R/'mining/src/mempool/model/frontier.rs').read_text(),'build_feerate_estimator')
  (p/'frontier_method.rs').write_text('impl Frontier { fn total_weight(&self)->f64{self.search_tree.total_weight()}\n'+m+'\n}\n')
  # Quote no upstream implementation in the published source; compile exact
  # original source fetched at pinned SHA. No Cargo or external runtime.
  subprocess.run([c,'--edition=2021','-C','opt-level=2','-Awarnings','--test',str(p/'main.rs'),'-o',str(p/'tests')],check=True)
  test=subprocess.check_output([str(p/'tests')],text=True)
  assert '3 passed; 0 failed' in test,test
  subprocess.run([c,'--edition=2021','-C','opt-level=2','-Awarnings',str(p/'main.rs'),'-o',str(p/'run')],check=True)
  inp='\n'.join(' '.join(str(x)for x in ([q['name'],'curve',*q['curve']]if 'curve'in q else [q['name'],'window',*q['args'],*(v for op in q['ops']for v in op)]))for q in cases)+'\n'
  out=subprocess.check_output([str(p/'run')],input=inp,text=True)
 return {l.split()[0]:[int(x)for x in l.split()[1:]]for l in out.splitlines()},version,hashlib.sha256(m.encode()).hexdigest()
def rpc_bytes(b,verify=False):
 # Original standard and experimental-nonverbose response share estimate=1.
 def field(tag,x):return bytes([tag])+struct.pack('<d',x) if x else b''
 v=b''
 for i,tag in enumerate((10,18,18,26)):
  q=field(9,num(b[i*2]))+field(17,num(b[i*2+1]));v+=bytes([tag,len(q)])+q
 result=bytes([10,len(v)])+v
 if verify:
  proto=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13')
  if not proto:raise SystemExit('protoc required for independent original schema checks')
  schema=R/'rpc/grpc/core/proto/rpc.proto';labels=('priorityBucket','normalBuckets','normalBuckets','lowBuckets')
  text='estimate {'+' '.join(f'{label} {{ feerate: {num(b[2*i])!r} estimatedSeconds: {num(b[2*i+1])!r} }}'for i,label in enumerate(labels))+'}'
  for response in ('GetFeeEstimateResponseMessage','GetFeeEstimateExperimentalResponseMessage'):
   actual=subprocess.check_output([proto,'--experimental_allow_proto3_optional','-I',str(schema.parent),'--encode=protowire.'+response,str(schema)],input=text.encode())
   assert actual==result,(response,actual.hex(),result.hex())
 return result.hex()
def arr(a):return '['+','.join(str(x)for x in a)+']'
def idlit(s):return arr(bytes.fromhex(s))
def fl(v):return f'std.f64.from_bits({bits(v)}u64)'
def op_lit(x):
 if x[0]=='i':return f'FeeWindowOp.Insert(PriorityKey{{id:{idlit(x[1])},fee:{x[2]},mass:{x[3]}}})'
 return f'FeeWindowOp.Remove({idlit(x[1])})'
def args_lit(x):return f'FeeReviewArgs{{bps:{x[0]},block_mass:{x[1]},minimum_fee_per_kg:{x[2]}}}'
def compare(report,case,scope='Control',row=None):
 meta=case['meta_bits'];bs=case['bucket_bits']
 r=[f' assert {report}.scope==PriorityScope.{scope}&&{report}.row=='+('.None'if row is None else f'.Some({row})')+f'&&!{report}.current_admission',
    f' assert {report}.count=={meta[0]}&&{report}.total_mass=={meta[1]}&&{report}.network_mass_per_second=={case["args"][0]*case["args"][1]}&&{report}.removed_outliers=={case["outliers"]}',
    f' assert std.f64.to_bits({report}.average_mass)=={meta[2]}u64&&std.f64.to_bits({report}.total_weight)=={meta[3]}u64',
    f' assert std.f64.to_bits({report}.reduced_weight)=={meta[4]}u64&&std.f64.to_bits({report}.inclusion_interval)=={meta[5]}u64',
    f' assert {report}.normal.len()==2&&{report}.low.len()==1']
 for i,v in enumerate((f'{report}.priority',f'{report}.normal[0]',f'{report}.normal[1]',f'{report}.low[0]')):
  r.append(f' assert fee_near({v}.feerate,{bs[2*i]}u64)&&fee_near({v}.seconds,{bs[2*i+1]}u64)')
 return r
def wire_test(frontier,order,a,i):
 return [f' let .Ok(w{i})=review_archived_fee_payload({frontier},{order}) else{{assert false;return}}',f' assert w{i}.rpc_message=={arr(bytes.fromhex(a["rpc_payload"]))}&&w{i}.report.row==.Some({a["archive"]})&&!w{i}.report.current_admission']
def main():
 a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');a.add_argument('--rerun-rust',action='store_true');o=a.parse_args()
 for n,h in refs.items():assert sha(R/n)==h,n
 prior=P/'archive-mempool-priority-sequence/priority-oracle.json';assert sha(prior)=='2f7f1b16bf1b60aaff9049ccd9ece748eb0dabef31baba4598b4a7cb609bd7dc'
 x=json.loads(prior.read_text());ready=sorted(x['ready'],key=lambda r:r['row']);dep=x['descendant'];args=[1,500000,100000]
 cases=[]
 def w(name,ops,arg=args,archive=None):cases.append(dict(name=name,args=arg,ops=ops,archive=archive))
 def c(name,z):cases.append(dict(name=name,curve=z))
 w('archive_empty',[],archive=688);w('archive_pair',[ins(r)for r in ready[:2]],archive=688)
 w('archive_six',[ins(r)for r in ready],archive=688)
 w('archive_reverse',[ins(r)for r in reversed(ready)],archive=688)
 w('archive_descendant',[ins(dep)],archive=691)
 # Upstream's three direct unit tests (zero-values test includes three cases).
 for i,z in enumerate([[1002283.659,.004,1.,1.],[.00659,.004,1.,.755],[0.,0.,1.,.755],[0.,.1,1.,.755],[.1,0.,1.,.755]]):c(f'upstream_curve_{i}',z)
 c('curve_heavy',[1e30,.035,.1,100.]);c('curve_small',[1e-24,1e-7,.01,.001])
 w('ctrl_empty',[])
 w('ctrl_zero_and_remove',[ins(key(1,0,50000)),ins(key(2,1,5000)),['r',key(1,0,50000)['id']]])
 w('ctrl_reinsert',[ins(key(1,5000,50000)),['r',key(1,0,0)['id']],ins(key(1,5000,100000))])
 w('ctrl_outlier',[ins(key(i,10**9 if i==1 else 400000,10000 if i==1 else 250000))for i in range(1,6)])
 w('ctrl_capacity',[ins(key(i,1000000000000,249000))for i in range(1,5)],[10,500000,100000])
 w('ctrl_equal',[ins(key(i,10000000,200000))for i in range(1,5)],[10,500000,1000])
 w('ctrl_64',[ins(key(i,100000000 if i%9==0 else 1000000+i,10000+i*1000))for i in range(1,65)],[10,500000,100000])
 w('ctrl_rounding',[ins(key(1,10**18,2000)),ins(key(2,10**18//2+1,1000)),ins(key(3,1,1000))])
 receipt=H/'fee-oracle.json'
 if o.check and not o.rerun_rust:
  old=json.loads(receipt.read_text());native={q['name']:q.get('meta_bits',[])+q['bucket_bits']for q in old['cases']};version=old['rustc'];method_hash=old['frontier_method_sha256']
 else:native,version,method_hash=rust_run(cases)
 assert method_hash==hashlib.sha256(fn((R/'mining/src/mempool/model/frontier.rs').read_text(),'build_feerate_estimator').encode()).hexdigest()
 for q in cases:
  r=native[q['name']]
  if 'curve'in q:meta=[];ref=curve(*q['curve'])
  else:
   meta,n,ref=window(q['args'],q['ops']);assert meta==r[:6],(q['name'],meta,r[:6]);q.update(meta_bits=meta,outliers=n)
  native_b=r[len(meta):];assert len(native_b)==len(ref)==8
  delta=[abs(i-j)for i,j in zip(ref,native_b)];assert max(delta)<=8,(q['name'],delta)
  q.update(bucket_bits=native_b,python_bits=ref,oracle_delta_ulp=delta)
  if q.get('archive') is not None:q['rpc_payload']=rpc_bytes(native_b,verify=not o.check or o.rerun_rust)
 out=['namespace kaspa.mempool_validation',
 'priv fn fee_near(a:f64,b:u64)->bool{let x=std.f64.to_bits(a);let d=if x>b{x-b}else{b-x};d<=8}',
 'test "vm original fee estimator curve and bounded controls" {']
 for i,q in enumerate(cases):
  if 'curve'in q:
   w,t,z,m=q['curve'];out+=[f' let .Ok(c{i})=review_fee_curve(CurveInput{{weight:{fl(w)},interval:{fl(t)},target:{fl(z)}}},{fl(m)}) else{{assert false;return}}',
   f' assert c{i}.len()==4']
   for j in range(4):
    out +=[f' assert fee_near(c{i}[{j}].feerate,{q["bucket_bits"][j*2]}u64)&&fee_near(c{i}[{j}].seconds,{q["bucket_bits"][j*2+1]}u64)']
  elif q['archive'] is None:
   out+=[f' let .Ok(r{i})=review_control_fee_window(['+','.join(op_lit(op)for op in q['ops'])+f'],{args_lit(q["args"])}) else{{assert false;return}}']+compare(f'r{i}',q)
 out+=[' let args=FeeReviewArgs{bps:1,block_mass:500000,minimum_fee_per_kg:100000}',
 ' assert review_control_fee_window([],FeeReviewArgs{bps:0,block_mass:500000,minimum_fee_per_kg:100000}) is .Err(.Bounds)',
 ' assert review_control_fee_window([],FeeReviewArgs{bps:1,block_mass:2036,minimum_fee_per_kg:100000}) is .Err(.Bounds)',
 ' assert review_control_fee_window([],FeeReviewArgs{bps:1,block_mass:500000,minimum_fee_per_kg:0}) is .Err(.Bounds)',
 ' assert review_control_fee_window([.Remove([1u8;32])],args) is .Err(.Missing)',
 ' let k=PriorityKey{id:[1u8;32],fee:1,mass:1000}',
 ' assert review_control_fee_window([.Insert(k),.Insert(k)],args) is .Err(.Duplicate)',
 ' assert review_control_fee_window([.Insert(PriorityKey{id:[2u8;32],fee:1,mass:0})],args) is .Err(.Bounds)',
 ' assert review_control_fee_window([.Insert(PriorityKey{id:[3u8;32],fee:1,mass:500001})],args) is .Err(.Bounds)',
 ' assert review_fee_curve(CurveInput{weight:-1.0,interval:0.1,target:1.0},1.0) is .Err(.Domain)',
 ' assert review_fee_curve(CurveInput{weight:1.0,interval:0.1,target:0.1},1.0) is .Err(.Domain)',
 ' assert review_fee_curve(CurveInput{weight:std.f64.from_bits(0x7ff8000000000000u64),interval:0.1,target:1.0},1.0) is .Err(.Domain)',
 ' assert review_fee_curve(CurveInput{weight:1.0,interval:0.1,target:1.0},0.0) is .Err(.Domain)',
 ' let ops:Vec<FeeWindowOp>=[];for i in 0u64..65{let id=[0u8;32];id[0]=i.to_u8();ops.push(.Insert(PriorityKey{id:id,fee:1,mass:2000}))}',
 ' assert review_control_fee_window(ops,args) is .Err(.Bounds)',
 '}',
 'test "native rooted archive fee windows original Rust parity" {',
 ' let .Ok(b)=kaspa.historical_indexed.bind_source(.Custom450,ab688(),seed688()) else{assert false;return}',
 ' let .Ok(s)=kaspa.utxo_availability.from_archive(b) else{assert false;return}',
 ' let .Ok(p)=new_fixture_pool(b,s,permissive_policy()) else{assert false;return}',
 ' let .Ok(f)=build_archive_priority(p,b,s) else{assert false;return}']
 root=idlit(x['root'])
 q=cases[0];out+=[' let .Ok(a0)=review_archived_fee_window(f,[]) else{assert false;return}']+compare('a0',q,'Archived',688)+[f' assert a0.root=={root}']+wire_test('f','[]',q,0)
 for i,q in enumerate(ready):
  out +=[f' let .Ok(c{i})=prepare({arr(bytes.fromhex(q["raw"]))}) else{{assert false;return}}',
  f' let .Ok(t{i})=submit_fixture(p,b,s,c{i},Options{{allow_orphan:false,rbf:.Forbidden}}) else{{assert false;return}};p=next_pool(t{i})']
  if i==1 or i==5:
   out+=[' let .Ok(f)=build_archive_priority(p,b,s) else{assert false;return}']
   idx=1 if i==1 else 2
   for caseidx in ([idx]if i==1 else[2,3]):
    a=cases[caseidx];order=arr([idlit(op[1])for op in a['ops']]).replace("'",'')
    # idlit returns source literal strings; build list directly.
    order='['+','.join(idlit(op[1])for op in a['ops'])+']'
    out +=[f' let .Ok(a{caseidx})=review_archived_fee_window(f,{order}) else{{assert false;return}}']+compare(f'a{caseidx}',a,'Archived',688)+[f' assert a{caseidx}.root=={root}']+wire_test('f',order,a,caseidx)
 out +=[' assert review_archived_fee_window(f,[]) is .Err(.WrongRoster)',
 ' assert review_archived_fee_window(f,[[0u8;32];6]) is .Err(.WrongRoster)',
 ' assert review_archived_fee_window(f,['+','.join(idlit(ready[0]['id'])for _ in range(6))+']) is .Err(.Duplicate)',
 ' let .Ok(proof)=kaspa.historical_indexed.accept_child(b,[ab690(),ab687(),ab689()],ab691()) else{assert false;return}',
 ' let cb=kaspa.historical_indexed.child_bound(proof);let .Ok(cs)=kaspa.utxo_availability.from_archive(cb) else{assert false;return}',
 ' let .Ok(cp)=new_fixture_pool(cb,cs,permissive_policy()) else{assert false;return}',
 ' let .Ok(ac)=register_archive_accepted(cp,proof) else{assert false;return}',
 ' let .Ok(dep)=prepare('+arr(bytes.fromhex(dep['raw']))+') else{assert false;return}',
 ' let .Ok(dt)=submit_fixture(ac,cb,cs,dep,Options{allow_orphan:false,rbf:.Forbidden}) else{assert false;return}',
 ' let .Ok(f2)=build_archive_priority(next_pool(dt),cb,cs) else{assert false;return}',
 ' let .Ok(a4)=review_archived_fee_window(f2,['+idlit(dep['id'])+']) else{assert false;return}']+compare('a4',cases[4],'Archived',691)+[f' assert a4.root=={idlit(x["child691_root"])}']+wire_test('f2','['+idlit(dep['id'])+']',cases[4],4)+['}']
 result=dict(scope='original public Custom450 archive; counterfactual fresh frontier insertion order; control samples separate; not live fees',reference_sha256=refs,rustc=version,frontier_method_sha256=method_hash,original_estimator_tests=3,prior_oracle_sha256=sha(prior),archival_roots={688:x['root'],691:x['child691_root']},cases=cases)
 values={'fee-oracle.json':json.dumps(result,indent=2,sort_keys=True)+'\n','fee_tests.blood':'\n'.join(out)+'\n'}
 for n,v in values.items():
  p=H/n
  if o.check:assert p.read_text()==v,n
  else:p.write_text(v)
 print('verified',len(cases),'original Rust fixture cases, exact frontier metadata and 8-ULP bucket guard; original upstream tests 3; rerun',not o.check or o.rerun_rust)
if __name__=='__main__':main()
