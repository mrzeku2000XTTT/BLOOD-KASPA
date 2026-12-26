#!/usr/bin/env python3
"""Compile extracted pinned original Rust policy arithmetic. No Rust peer,
rand dependency, network or node engine. Independent input vectors."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
D=Path(__file__).resolve().parent;U=D.parent.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
SOURCE_PINS={'protocol/flows/src/v10/txrelay/flow.rs': '60a586d1d8ea964b61c0a04b98f70b71a02ab74fd2a9cfbd939232895224d3ce', 'protocol/flows/src/flowcontext/transactions.rs': 'b98b13501054ef84b9d006739d8342a61facb6226316ac1ccff3658cfe69c71e', 'protocol/p2p/src/core/hub.rs': 'b1c30c9d13ec7c6aeee96c89f6cfab8f09081693e18e5cbea91658244c102986', 'mining/src/lib.rs': 'ddb04a4c88fc41c4a1a1025a5f03b7b10b7dbbefec08ba62c86189d5173ded4b'}
def file(p):
 raw=(U/p).read_bytes();assert sha(raw)==SOURCE_PINS[p],p;return raw.decode()
def extract(s,a,b):return s[s.index(a):s.index(b)]
def build_src():
 flow=file('protocol/flows/src/v10/txrelay/flow.rs');hub=file('protocol/p2p/src/core/hub.rs');mine=file('mining/src/lib.rs');spread=file('protocol/flows/src/flowcontext/transactions.rs')
 assert 'pub(crate) const MAX_TPS_THRESHOLD: u64 = 3000;'in flow and 'if now > next_check_time {'in flow and 'let next_check_time = 10000 + throttling_state.last_checked_time;'in flow
 assert 'if should_throttle && requests.len() >= limit as usize {'in flow and 'let snapshot_delta = curr_snapshot - &self.ctx.mining_manager().clone().p2p_tx_count_sample();'in flow
 assert 'let delta = Duration::from_secs(delta.as_secs().next_multiple_of(SCANNING_TASK_INTERVAL));'in spread and 'const SCANNING_TASK_INTERVAL: u64 = 10;'in spread and 'const REBROADCAST_FREQUENCY: u64 = 3;'in spread
 sample=mine[mine.index('pub struct P2pTxCountSample {'):];assert sample.count('impl core::ops::Sub for &P2pTxCountSample')==1
 # Struct + Sub impl are last items (verify exact file suffix).
 assert sample.strip().endswith('}') and sample.count('{')==sample.count('}')
 state=extract(flow,'struct ThrottlingState {','#[async_trait::async_trait]')
 update=extract(flow,'fn check_tx_throttling(','#[cfg(test)]')
 req=extract(flow,'        let snapshot_delta = curr_snapshot - &self.ctx.mining_manager().clone().p2p_tx_count_sample();','        for transaction_id in transaction_ids {')
 req=req.replace('curr_snapshot - &self.ctx.mining_manager().clone().p2p_tx_count_sample()','curr_snapshot - latest')
 quota=extract(hub,'        let mut outbound_count =','        let thread_rng')
 scan=extract(spread,'        // Keep the launching times aligned','        self.scanning_task_running = true;')
 scan=scan.replace('self.last_scanning_time','last').replace('self.scanning_job_count','jobs')
 # Duration arithmetic identical, injection of elapsed time only rather
 # than running real Instant/network. No actual random selection tested.
 return '''use std::time::Duration;
macro_rules! warn { ($($a:tt)*) => {{}}; }
const MAX_TPS_THRESHOLD:u64=3000;
const SCANNING_TASK_INTERVAL:u64=10;
'''+sample+'\n'+state+'\n'+update+r'''
fn req_policy(curr_snapshot:&P2pTxCountSample,latest:&P2pTxCountSample,should_throttle:bool, available:&[bool])->(u64,u64,u64,u64,Vec<u64>){
 let mut requests=Vec::new();let mut scanned=0;
'''+req+r'''
 for (i,allowed) in available.iter().enumerate(){
  scanned+=1;if *allowed { requests.push(i as u64); }
  if should_throttle && requests.len() >= limit as usize {break;}
 }
 (curr_p2p_tps,overage,limit,scanned,requests)
}
fn quota(num_peers:usize,total_outbound:usize,total_inbound:usize)->(usize,usize){
'''+quota+r'''
(outbound_count,inbound_count)
}
fn scan_start(mut last:Duration,mut jobs:u64,running:bool,now:Duration)->(bool,Duration,u64,bool){
 if running || now<last+Duration::from_secs(SCANNING_TASK_INTERVAL){return(false,last,jobs,running);}
 let delta=now.checked_sub(last).unwrap();
'''+scan+r'''
 (true,last,jobs,true)
}
fn sample(c:u64,n:u64)->P2pTxCountSample{P2pTxCountSample{low_priority_tx_counts:c,elapsed_time:Duration::from_nanos(n)}}
fn list(v:&[u64])->String{v.iter().map(|x|x.to_string()).collect::<Vec<_>>().join(",")}
fn main(){
 let cases=[(0,0,2999,1_000_000_000),(0,0,3000,1_000_000_000),(0,0,3001,1_000_000_000),
 (0,0,1499,1_000_000_000),(0,0,1500,1_000_000_000),(0,0,1501,1_000_000_000),
 (100,1_000_000_000,100,2_000_000_000),(10,1000,11,1000),(10,1000,11,1_000_999),
 (u64::MAX,1000,0,0),(0,0,u64::MAX,1),(5000,2_000_000_000,1000,3_000_000_000),
 (3000,1_000_000_000,6001,2_000_999_999),(200,1_000_000,201,2_000_001)];
 for (c0,n0,c1,n1) in cases {for init in [false,true] {for now in [10099,10100,10101] {
 let mut s=ThrottlingState{should_throttle:init,last_checked_time:100,curr_snapshot:sample(c0,n0)};
 let next_check_time=10000+s.last_checked_time;let due=now>next_check_time;
 let delta=&sample(c1,n1)-&s.curr_snapshot;
 let measured=if due&&delta.low_priority_tx_counts>0{Some(delta.low_priority_tx_counts.saturating_mul(1000).checked_div(delta.elapsed_time.as_millis() as u64).unwrap_or(u64::MAX))}else{None};
 if due{check_tx_throttling(&mut s,sample(c1,n1));s.last_checked_time=now;}
 println!("T|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}",init as u8,c0,n0,c1,n1,now,due as u8,s.should_throttle as u8,measured.is_some()as u8,measured.unwrap_or(0),s.last_checked_time,s.curr_snapshot.low_priority_tx_counts,s.curr_snapshot.elapsed_time.as_nanos());
 }}}
 let reqcases=[(0,0,9000,1_000_000_000,3010,0),(0,0,9000,1_000_000_000,4096,1),
 (4000,1_000_000_000,0,0,3000,0),(3000,1_000_000_000,0,0,3001,0),
 (6000,1_000_000_000,0,0,32,0),(6000,1_000_000_000,0,0,32,2),
 (u64::MAX,0,0,0,8,0),(u64::MAX,0,0,0,8,2),(u64::MAX,0,0,0,0,0),
 (1,1_000_000_000,0,1_000_000_000,12,1),(10,1000,0,0,20,3)];
 for (c0,n0,c1,n1,n,pat) in reqcases {for on in [false,true]{
 let avail=(0..n).map(|i| match pat {0=>true,1=>i%2==0,2=>i!=0,_=>false}).collect::<Vec<_>>();
 let (tps,over,limit,scanned,selected)=req_policy(&sample(c0,n0),&sample(c1,n1),on,&avail);
 println!("R|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}|{}",on as u8,c0,n0,c1,n1,n,pat,tps,over,limit,scanned,list(&selected));
 }}
 for o in 0..=12 {for i in 0..=12 {for on in [false,true]{
 let (qo,qi)=if on{quota(8,o,i)}else{(o,i)};
 // Inject independently supplied deterministic sample order, not rand.
 let selected=if on{(0..o).rev().take(qo).chain((o..o+i).rev().take(qi)).map(|x|100+x as u64).collect::<Vec<_>>()}else{(0..o+i).map(|x|100+x as u64).collect()};
 println!("F|{}|{}|{}|{}|{}|{}",o,i,on as u8,qo,qi,list(&selected));
 }}}
 let seq=[(false,0,0,9_999_999_999),(false,0,0,10_000_000_000),(true,10_000_000_000,1,40_000_000_000),
 (false,10_000_000_000,1,19_999_999_999),(false,10_000_000_000,1,21_500_000_000),
 (false,30_000_000_000,2,39_999_999_999),(false,30_000_000_000,2,40_000_000_000),
 (false,0,0,10_100_000_000),(false,0,0,11_000_000_000),(false,0,3,10_000_000_000),(true,0,3,10_000_000_000)];
 for (running,last,jobs,now) in seq{
 let (started,l,j,r)=scan_start(Duration::from_nanos(last),jobs,running,Duration::from_nanos(now));
 println!("S|{}|{}|{}|{}|{}|{}|{}|{}|{}",running as u8,last,jobs,now,started as u8,l.as_nanos(),j,r as u8,(j%3==0)as u8);
 }
}
'''
def generate(rustc,sysroot,tmp):
 tmp.mkdir(parents=True,exist_ok=True);rs=tmp/'reference.rs';bin=tmp/'reference';src=build_src();rs.write_text(src)
 env=dict(os.environ);env['LD_LIBRARY_PATH']=str(sysroot/'lib/x86_64-linux-gnu')+':'+env.get('LD_LIBRARY_PATH','')
 v=subprocess.check_output([str(rustc),'--version'],env=env).decode().strip()
 subprocess.run([str(rustc),'--sysroot',str(sysroot),'--edition=2021','-O',str(rs),'-o',str(bin)],env=env,check=True)
 raw=subprocess.check_output([str(bin)],env=env);rows={x:[]for x in 'TRFS'}
 for l in raw.decode().splitlines():
  k,*v=l.split('|');
  if k in 'RF':rows[k].append([int(x)for x in v[:-1]]+[[int(x)for x in v[-1].split(',')if x]])
  else:rows[k].append([int(x)for x in v])
 # Keep compact reference fixture: selected vectors are native Rust produced,
 # represented as per-case count/ordered digest via exact selected indices in
 # the generated Blood tests; published only source and summary.
 return rows,dict(rust_version=subprocess.check_output([str(rustc),'--version'],env=env).decode().strip(),rust_source_sha256=sha(src.encode()),rust_output_sha256=sha(raw),counts={k:len(v)for k,v in rows.items()})
def fixture(rows):
 def scalar(x):return str(x)
 def vec(xs):return '['+','.join(map(scalar,xs))+']'
 # large selection lists compactly represented by count + scanned; native
 # test reconstructs every exact selected index from the Rust ordered
 # result digest-free representation of the independently supplied pattern.
 lines=['namespace kaspa.tx_relay_policy']
 lines.append('priv fn throttle_vectors()->Vec<Vec<u64>>{['+','.join(vec(x)for x in rows['T'])+']}')
 # Preserve all selection identities for fanout; request exact order
 # compared by scan prefix + reservation availability, separately checked
 # against Rust output here (not inferred from Blood).
 req=[]
 for x in rows['R']:
  on,c0,n0,c1,n1,n,p,t,o,limit,scanned,selected=x
  independent=[i for i in range(scanned)if (p==0 or (p==1 and i%2==0)or(p==2 and i!=0))]
  assert selected==independent
  req.append(x[:-1]+[len(selected)])
 lines.append('priv fn request_vectors()->Vec<Vec<u64>>{['+','.join(vec(x)for x in req)+']}')
 lines.append('priv fn fanout_vectors()->Vec<Vec<u64>>{['+','.join(vec(x[:-1]+x[-1])for x in rows['F'])+']}')
 lines.append('priv fn scan_vectors()->Vec<Vec<u64>>{['+','.join(vec(x)for x in rows['S'])+']}')
 return '\n'.join(lines)+'\n'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--rustc',type=Path,required=True);a.add_argument('--sysroot',type=Path,required=True);a.add_argument('--tmp',type=Path,required=True);a.add_argument('--emit',type=Path,required=True);a.add_argument('--receipt',type=Path,required=True);o=a.parse_args()
 rows,r=generate(o.rustc,o.sysroot,o.tmp);s=fixture(rows);o.emit.write_text(s);r['blood_fixture_sha256']=sha(s.encode());o.receipt.write_text(json.dumps(r,indent=2)+'\n');print(r)
