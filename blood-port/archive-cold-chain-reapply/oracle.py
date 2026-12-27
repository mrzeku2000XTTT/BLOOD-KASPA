"""Independent actual selected-parent paths and original order/limit contract."""
import json,gzip,hashlib,runpy

def generate(source,rust,out,ws):
 p=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert hashlib.sha256(p.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f:
  assert json.loads(next(f))['skip_proof_of_work'];h=[json.loads(next(f))['header']for _ in range(662)]
 q=runpy.run_path(str(source/'blood-port/historical-transaction-replay-later/generate_vectors.py'),run_name='original_headers');idx={x['hash']:i for i,x in enumerate(h)};assert len(idx)==len(h)
 for x in h:assert hashlib.blake2b(q['hb'](x),key=b'BlockHash',digest_size=32).hexdigest()==x['hash']
 rank=lambda i:(int(h[i]['blueWork'],16),bytes.fromhex(h[i]['hash']));parents=[None]+[max([idx[x]for x in b['parentsByLevel'][0]],key=rank)for b in h[1:]];assert all(x<i for i,x in enumerate(parents)if i)
 def path(high,low):
  ancestors=set();a=low
  while a is not None:ancestors.add(a);a=parents[a]
  a=high;removed=[];added=[]
  while a not in ancestors:removed.append(a);a=parents[a]
  b=low
  while b!=a:added.append(b);b=parents[b]
  return dict(common=a,removed=removed,added=added[::-1])
 v=[dict(frm=a,to=b,**path(a,b))for a,b in [(660,657),(657,660),(660,661),(660,660),(651,660)]]
 assert v[:3]==[dict(frm=660,to=657,common=657,removed=[660],added=[]),dict(frm=657,to=660,common=657,removed=[],added=[660]),dict(frm=660,to=661,common=657,removed=[660],added=[661])]
 assert v[-1]['common']==651 and len(v[-1]['added'])>1 and rank(660)>rank(661)
 src=rust/'consensus/src/processes/traversal_manager.rs';s=src.read_text();assert 'pub fn calculate_chain_path' in s and 'removed.push(current)'in s and 'added.reverse();' in s and '.take(chain_path_added_limit.unwrap())'in s
 ref=dict(actual_headers_rehashed=len(h),original_traversal_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),canonical=660,refused_sibling=661,paths=v)
 (out/'oracle.json').write_text(json.dumps(ref,indent=2)+'\n')
 def hexbytes(x):return '['+','.join(str(b)+'u8'for b in bytes.fromhex(x))+']'
 (ws/'virtual/cycle_vectors.blood').write_text('namespace kaspa.archive_virtual_selection\npriv fn original_cycle_path()->Vec<Vec<u8>>{['+','.join(hexbytes(h[x]['hash'])for x in v[-1]['added'])+']}\n')
 return ref
