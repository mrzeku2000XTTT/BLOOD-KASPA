"""Derive exact local fixture test vectors from authenticated source72 model."""
import json,hashlib
def sha(b):return hashlib.sha256(b).hexdigest()
def derive(raw):
 if sha(raw)!='7144bd2cc01fd975702e2f01b9f818dd04dff8f70567505a42688c027202e94d':raise ValueError('exact source72 expected model required')
 data=json.loads(raw)
 if data['case_count']!=36 or any(c['original_runtime']for c in data['cases']):raise ValueError('expect source-only model')
 lines=['// Exact source72 historical wire-shape fixture subset; runtime UNRUN.',
        'namespace kaspa.archive_fixture_rpc','priv struct LocalTipStatsFixture{priv request:Vec<u8>,priv response:Vec<u8>}',
        'priv fn tip_stats_front_expected(row:u64,slot:u64)->Option<LocalTipStatsFixture>{']
 def arr(b):return '['+','.join(str(x)+'u8'for x in b)+']'
 seen=set()
 for c in data['cases']:
  if c['row']not in (220,222):continue
  key=(c['row'],c['slot'])
  if key in seen:raise ValueError('duplicate fixture')
  seen.add(key)
  request=bytes.fromhex(c['request_hex']);response=bytes.fromhex(c['response_hex'])
  if sha(request)!=c['request_sha256'] or sha(response)!=c['response_sha256']:raise ValueError('case digest mismatch')
  lines.append(f" if row=={c['row']}&&slot=={c['slot']}{{return .Some(LocalTipStatsFixture{{request:{arr(request)},response:{arr(response)}}})}}")
 if seen!={(row,slot)for row in (220,222)for slot in range(12)}:raise ValueError('fixture subset roster')
 lines+=[' .None','}']
 return ('\n'.join(lines)+'\n').encode()
