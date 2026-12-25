#!/usr/bin/env python3
"""Stage existing verified TN10 authority and evaluate real captured partial DAG."""
import argparse,gzip,hashlib,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
PORT=HERE.parent
PINS={
 'tn10-local-predecessor-authority/run_tests.sh':'1ca386014ef0a087dcdbcba9624cca1328a0ff085ab2554f6dae1ddf08f44bb7',
 'tn10-local-predecessor-authority/authority.blood':'17fb409149836a62db78e1607de2c5c6fa5ff2cdb57e781e1f0d4fa98bb698d8',
 'tn10-local-predecessor-authority/oracle_tests.blood':'e8f8e9e71853a9c8313109ec4feb6db779d3703108d6a925bddd92fb938af857',
 'tn10-header-bundle-context/public-header-bundle.json.gz':'6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac',
 'next-reachability-integration/bridge.blood':'bbdcf61568e8c1d632981cf3886a6f734408baf7f6434d9d43d26435f121f013',
 'next-reachability-integration/ancestry.blood':'fa25ae76ce29234d864dc2f19894a6a984d61770ce04ff154536f67cd5a868a6',
 'dag-reachability-lab/reachability.blood':'d64650a744b350ea69c36231c3d1b6ab0ff0da067c0c390677bd4340ae286ad4',
 'dag-state-replay/state.blood':'33e2c47ee0d253c18685b492e6b25acaea64f1dd3e8eb433ef38ea2aa957c8c1',
 'core-workspace/ghostdag/coloring.blood':'915fceeabe27098dcc8c410c78bc40e552b940fccecb66761dd791a9da5d6d35',
 'selected-parent-order/order.blood':'b4277d7dea5fe20fc1fb265e01742bdb5acfa4d45736387e36d27d363623846a',
}
def read(path,digest):
 b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==digest,f'unexpected bytes {path}'
 return b
def checked(rel):return read(PORT/rel,PINS[rel])
def rust_code(root):
 d=root/'consensus/src/processes/ghostdag'
 order=read(d/'ordering.rs','8b6716afbaddd2becd1910e8d80108747daaa97970669cb50c22ff0fca0dc47f').decode()
 proto=read(d/'protocol.rs','dbfd1297d2f10daa35b200ad1fe579acd7b9ecb93498f0e422c1dd0ac4e6a16a').decode()
 s=order[order.index('#[derive('):order.index('impl<T: GhostdagStoreReader')].replace(', Serialize, Deserialize','')
 method=proto[proto.index('    pub fn find_selected_parent('):proto.index('    /// Runs the GHOSTDAG protocol')]
 return '''use std::{cmp::Ordering,io::{self,BufRead},collections::BTreeMap};
type Hash=[u8;32];type BlueWorkType=[u8;24];
'''+s+'''
struct Store(BTreeMap<Hash,BlueWorkType>);
impl Store {fn get_blue_work(&self,h:Hash)->Option<BlueWorkType>{self.0.get(&h).copied()}}
struct Engine{ghostdag_store:Store}
impl Engine{
'''+method+'''
}
fn hex(x:&[u8])->String{x.iter().map(|b|format!("{b:02x}")).collect()}
fn unhex(s:&str)->Vec<u8>{(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
fn main(){
 for l in io::stdin().lock().lines(){
 let l=l.unwrap();
 let mut parent=vec![];let mut store=BTreeMap::new();
 for w in l.split_whitespace(){
 let h:Hash=unhex(&w[..64]).try_into().unwrap();let work:BlueWorkType=unhex(&w[64..]).try_into().unwrap();
 parent.push(h);store.insert(h,work);
 }
 let e=Engine{ghostdag_store:Store(store)};
 let best=e.find_selected_parent(parent.clone());
 parent.sort_by_cached_key(|x|SortableBlock{hash:*x,blue_work:e.ghostdag_store.get_blue_work(*x).unwrap()});
 parent.reverse();
 println!("{} {}",hex(&best),parent.iter().map(|x|hex(x)).collect::<Vec<_>>().join(" "));
 }
}
'''
def le(x,n=8):return int(x).to_bytes(n,'little')
def preimage(h):
 p=le(h['version'],2)+le(len(h['parents']))
 for l in h['parents']:p+=le(len(l['parentHashes']))+b''.join(bytes.fromhex(x) for x in l['parentHashes'])
 p+=b''.join(bytes.fromhex(h[k]) for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])
 p+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 w=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0')
 return p+le(len(w))+w+bytes.fromhex(h['pruningPoint'])
def fixtures(indices=(0,1,2,17,18,19,20)):
 allrows=json.loads(gzip.decompress(checked('tn10-header-bundle-context/public-header-bundle.json.gz')))['rows']
 # Actual parent-work tie in rows18/19; row20 merges them. Earlier row2
 # has known direct parents but incomplete, different hidden roots.
 rows=[allrows[i] for i in indices]
 ids=[r['id'] for r in rows];known=set(ids);parents={r['id']:r['header']['parents'][0]['parentHashes'] for r in rows}
 work={r['id']:int(r['header']['blueWork'],16) for r in rows}
 for r in rows:assert hashlib.blake2b(preimage(r['header']),key=b'BlockHash',digest_size=32).hexdigest()==r['id']
 pin=hashlib.sha256(b'KBTN1001'+le(len(rows))+b''.join(bytes.fromhex(r['id'])+le(len(preimage(r['header'])))+preimage(r['header']) for r in rows)).hexdigest()
 frontier=set(x for p in parents.values() for x in p if x not in known)
 past={x:{x} for x in frontier}
 for x in ids:past[x]={x}.union(*(past[p] for p in parents[x]))
 def key(x):return work[x],bytes.fromhex(x)
 records=[]
 for x in ids:
  missing=[p for p in parents[x] if p not in known]
  selected=None;members=None
  if not missing:
   selected=max(parents[x],key=key)
   remaining=(past[x]-past[selected]-{x})&known
   # Unknown y ancestors can hide through external roots in y past unless
   # all those roots are known ancestors of the potential predecessor.
   def proven_nonancestor(a,b):return b in past[a] or (past[b]&frontier)<=past[a]
   if (past[x]&frontier)<=(past[selected]&frontier) and all(proven_nonancestor(y,selected) for y in remaining):
    members=[selected]+sorted(remaining,key=key,reverse=True)
  records.append(dict(id=x,missing=missing,selected=selected,members=members,frontier=sorted(past[x]&frontier),parents=parents[x]))
 return rows,work,pin,records

def b(x):return 'unhex(b"'+x+'")'
def arr(xs):return '['+', '.join(b(x) for x in xs)+']'
def generate(rows,pin,recs,all_reports=True):
 out=['namespace kaspa.tn10_local_authority','test "genuine current captures conditional selected context and retained genesis authority" {',
      'let .Some(a)=local() else{assert false;return}',
      'let rows:Vec<kaspa.tn10_bundle.Input>=[']
 for r in rows:
  out.append(f'kaspa.tn10_bundle.Input{{id:{b(r["id"])},preimage:{b(preimage(r["header"]).hex())}}},')
 out+= [']',f'let pin={b(pin)}','let .Ok(bun)=kaspa.tn10_bundle.open_bundle(rows,pin,1798150300000) else{assert false;return}',
 'let .Ok(idx)=prepare_index(a,bun,rows,pin) else{assert false;return}']
 for i,r in enumerate(recs):
  if not all_reports and i!=len(recs)-1:continue
  s=f'r{i}'
  out.append(f'let .Ok({s})=kaspa.tn10_dag_context.review(a,bun,rows,idx,pin,rows[{i}].id) else{{assert false;return}}')
  out.extend([f'assert {s}.candidate==rows[{i}].id && {s}.source_pin==pin',
   f'assert {s}.missing_parent_headers=={arr(r["missing"])}',
   f'assert {s}.missing_parent_status=={arr(r["parents"])}',
   f'assert {s}.unresolved_frontier=={arr(r["frontier"])}',
   f'assert {s}.conditional_selected_parent=='+(f'.Some({b(r["selected"])})' if r["selected"] else '.None'),
   f'assert {s}.conditional_numeric_members_descending=='+(f'.Some({arr(r["members"])})' if r["members"] else '.None'),
   f'assert {s}.authenticated_reachability_rows==1 && {s}.authenticated_target_ancestry.is_none() && {s}.authenticated_selected_parent.is_none()',
   f'assert !{s}.observed_graph_root_complete && !{s}.authenticated_mergeset_available && !{s}.live_admission_allowed',
   f'for p in {s}.parents {{assert p.authenticated_genesis_relation.is_none() && p.local_status==.MissingAuthenticatedStatus}}'])
 out+= ['assert kaspa.tn10_dag_context.review(a,bun,rows,idx,Vec.filled(32,0u8),rows[0].id) is .Err(.Source)',
 'assert kaspa.tn10_dag_context.review(a,bun,rows,idx,pin,Vec.filled(32,0u8)) is .Err(.UnknownTarget)','}']
 return '\n'.join(out)+'\n'
def stage(root,test):
 baseline=checked('tn10-local-predecessor-authority/run_tests.sh').decode()
 # Run existing audited package staging only; no baseline test run/cleanup.
 body=baseline[baseline.index('echo "TN10 node source-only'):baseline.index('export BLOOD_OFFLINE=')]
 subprocess.run(['bash','-c','set -euo pipefail\nhere="$1"\nscratch="$2"\n'+body,'stage',str(PORT/'tn10-local-predecessor-authority'),str(root)],check=True)
 node=root/'node'
 for p in node.glob('*tests.blood'):p.unlink()
 prior=checked('tn10-local-predecessor-authority/oracle_tests.blood').decode()
 (node/'capture_fixture.blood').write_text(prior[:prior.index('test "actual isolated')])
 (node/'capture_review_tests.blood').write_text(test)
 shutil.copyfile(HERE/'review.blood',node/'dag_context_review.blood')
 dagstate=root/'dagstate';dagstate.mkdir()
 for rel,name,path in [('dag-reachability-lab/reachability.blood','interval_query.blood',root/'reachability'),('next-reachability-integration/ancestry.blood','snapshot_ancestor.blood',root/'ghostdag'),('next-reachability-integration/bridge.blood','index_bridge.blood',dagstate),('dag-state-replay/state.blood','dagstate.blood',dagstate)]:
  (path/name).write_bytes(checked(rel))
 (dagstate/'package.blood').write_text('Package {name:"kaspa_dag_state_replay",src:".",caps:[],deps:[Dep{name:"kaspa_ghostdag"},Dep{name:"kaspa_dag_reachability"}]}\n')
 # Read exact original workspace name rather than assume its lab label.
 reach=(root/'reachability/package.blood').read_text()
 dep=re.search(r'name:\s*"([^"]+)"',reach)[1]
 p=dagstate/'package.blood';p.write_text(p.read_text().replace('kaspa_dag_reachability',dep))
 p=node/'package.blood';p.write_text(p.read_text().replace('deps:[','deps:[Dep{name:"kaspa_dag_state_replay"},Dep{name:"kaspa_order_lab"},Dep{name:"kaspa_block_work"},',1))
 p=root/'workspace.blood';p.write_text(p.read_text().replace('"node"]','"node","dagstate"]'))

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rust-root',required=True,type=Path);ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood');ap.add_argument('--engine',choices=['native','vm','both'],default='both');a=ap.parse_args()
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
 def run(cmd,**kw):return subprocess.run(cmd,env=env,check=True,**kw)
 with tempfile.TemporaryDirectory(prefix='tn10-dag-context-') as temp:
  t=Path(temp);(t/'oracle.rs').write_text(rust_code(a.rust_root))
  run([a.rustc,'--version']);run([a.rustc,'--edition=2024','-A','warnings',t/'oracle.rs','-o',t/'oracle'])
  rows,work,pin,recs=fixtures()
  tests=[r for r in recs if r['selected']]
  def line(xs):return ' '.join(x+work[x].to_bytes(24,'big').hex() for x in xs)
  queries=[line(r['parents']) for r in tests]
  outcomes=run([t/'oracle'],input='\n'.join(queries)+'\n',capture_output=True,text=True).stdout.splitlines()
  assert len(outcomes)==len(tests)
  for r,v in zip(tests,outcomes):
   assert v.split()[0]==r['selected']
   assert v.split()[1:]==sorted(r['parents'],key=lambda x:(work[x],x),reverse=True)
  print(f'genuine capture rows {len(rows)} source pin {pin}',flush=True)
  for i,r in enumerate(recs):print(i,r['id'], 'direct',len(r['parents']),'missing',len(r['missing']),'conditional selected',r['selected'],'conditional membership',r['members'],flush=True)
  print(f'{len(tests)} compiled pinned Rust selected-parent comparisons, {sum(r["members"] is not None for r in recs)} exact local conditional membership sets; NO full-history authority',flush=True)
  if a.engine in ('native','both'):
   ws=t/'native';ws.mkdir();stage(ws,generate(rows,pin,recs))
   for command in (['check','node'],['lint','node'],['test','node','--engine','native','--timeout','180']):
    run([a.blood,*command],cwd=ws)
   shutil.rmtree(ws)
  if a.engine in ('vm','both'):
   vr,vw,vp,vrecs=fixtures((17,18))
   # Only one target review, same actual two-row authenticated input open.
   ws=t/'vm';ws.mkdir();stage(ws,generate(vr,vp,vrecs,False))
   print('VM reduced two actual rows, one target review',vp,flush=True)
   vmtests=ws/'node/capture_review_tests.blood'
   # The full native fixture included a tie requiring exact hash order.
   # Verify that same comparator in VM as a separate test, without implying
   # complete authority for the tied captured rows.
   tied=recs[-1];pids=tied['parents']
   assert len(pids)==2 and work[pids[0]]==work[pids[1]]
   src='test "VM current captured equal-work parent comparator" {\n let candidates:Vec<kaspa.order.Candidate>=['
   for x in pids:src+='kaspa.order.Candidate{hash:'+b(x)+',blue_work_le:['+','.join(map(str,work[x].to_bytes(24,'little')))+']},'
   src+=']\n let .Some(i)=kaspa.order.select_parent(candidates) else{assert false;return}\n assert candidates[i].hash=='+b(tied['selected'])+'\n}\n'
   vmtests.write_text(vmtests.read_text()+src)
   for command in (['check','node'],['lint','node'],['test','node','--engine','vm','--timeout','180']):
    run([a.blood,*command],cwd=ws)
if __name__=='__main__':main()
