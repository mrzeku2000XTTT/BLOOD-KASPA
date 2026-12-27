#!/usr/bin/env python3
"""Offline source audit of genuinely anchored strict PoW-positive ordinary fixtures.
Only evaluates fixed IMMUTABLE source nonces of identified direct children and one
existing independently supplied current control. No nonce generation/search,
mining, peer call, consensus status or database mutation; no new compilation.
"""
from pathlib import Path
import argparse,ast,ctypes,ctypes.util,gzip,hashlib,json,struct,subprocess
H=lambda b:hashlib.sha256(b).hexdigest()
B=lambda b:hashlib.blake2b(b,key=b'BlockHash',digest_size=32).hexdigest()
le=lambda n,w=8:int(n).to_bytes(w,'little')
def exact(p,want):
 x=p.read_bytes();assert H(x)==want,(p,H(x),want);return x
def levels(h):
 if 'parentsByLevel'in h:return h['parentsByLevel']
 return [r['parentHashes']for r in h['parents']]
def preimage(h,override=False):
 p=levels(h);b=le(h['version'],2)+le(len(p))
 for l in p:b+=le(len(l))+b''.join(bytes.fromhex(x)for x in l)
 for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'):b+=bytes.fromhex(h[k])
 b+=le(0 if override else h['timestamp'])+le(h['bits'],4)+le(0 if override else h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 work=int(h['blueWork'] or '0',16).to_bytes(24,'big').lstrip(b'\0')
 return b+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
def target(h):
 e=int(h['bits'])>>24;m=int(h['bits'])&0xffffff
 assert m<=0x7fffff
 return (m>>(8*(3-e)))if e<=3 else m<<(8*(e-3))
def walk(r):
 if isinstance(r,dict):
  h=r.get('header')
  if isinstance(h,dict)and 'parents'in h and 'daaScore'in h:
   i=r.get('verboseData',{}).get('hash') or r.get('id')or r.get('hash')or h.get('hash')
   yield i,h
  for x in r.values():yield from walk(x)
 elif isinstance(r,list):
  for x in r:yield from walk(x)

def run(a):
 R=Path(a.rust);P=Path(a.port);G=Path(a.git)
 assert subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
 rp={'consensus/core/src/config/genesis.rs':'5a2b4e7954eb3ab3fab018d3805ec881e370f666ec6c5c8f337e0458abe1a445','consensus/core/src/config/params.rs':'dde48b628f602de112eb999285901257347f74f7c3811caa8e8eb016e2ded233','consensus/core/src/constants.rs':'e972b0582b2e40566cb0fc1140da7cd7de88d681104a0b6b63d7a5b2e06d3a2e'}
 z={k:exact(R/k,v).decode()for k,v in rp.items()}
 assert 'BLOCK_VERSION: u16 = 2' in z['consensus/core/src/constants.rs']
 tn=z['consensus/core/src/config/params.rs'].split('pub const TESTNET_PARAMS:',1)[1].split('pub const SIMNET_PARAMS:',1)[0]
 assert 'skip_proof_of_work: false' in tn and 'max_block_level: 250' in tn and 'crescendo_activation: ForkActivation::new(88_657_000)' in tn
 # Pinned prior independent Nettle oracle functions only, not module execution/generation.
 pow_src=exact(P/'pow-validation/generate.py','77054f42effae722d88dcccaeb938c7e4c1325ddd6465722317dee6700ea56e4')
 want={'left_encode','encode_string','cshake','rol','rand','rank','matrix','heavy','pow_value','decode'}
 defs=[n for n in ast.parse(pow_src.decode()).body if isinstance(n,ast.FunctionDef)and n.name in want];assert {n.name for n in defs}==want
 N=ctypes.CDLL(ctypes.util.find_library('nettle'));perm=N.nettle_sha3_permute;A=ctypes.c_uint64*25;perm.argtypes=[ctypes.POINTER(A)];perm.restype=None
 env={'A':A,'permute':perm,'RATE':136,'MASK':(1<<64)-1,'struct':struct,'ctypes':ctypes};exec(compile(ast.Module(body=defs,type_ignores=[]),'pinned_fixed_input_oracle','exec'),env)
 assert env['cshake'](b'Email Signature',bytes(range(4))).hex()=='d008828e2b80ac9d2218ffee1d070c48b8e4c87bff32c9699d5b6896eee0edd1'
 def fixed(h,maxlevel):
  p=preimage(h);dig,attempt=env['pow_value'](bytes.fromhex(B(preimage(h,True))),int(h['timestamp']),int(h['nonce']));v=int.from_bytes(dig,'little');t=target(h);assert env['decode'](int(h['bits']))==t
  return {'raw_preimage_sha256':H(p),'nonce':int(h['nonce']),'pow_le':dig.hex(),'claimed_target_be':t.to_bytes(32,'big').hex(),'pow_meets_claimed_target':v<=t,'block_level':max(maxlevel-v.bit_length(),0),'matrix_attempt':attempt}
 g=json.loads(exact(P/'genesis-bootstrap/source-receipt.json','739516c05729b9640786cef856dc53371b4362d7c1507895796964745722dce4'))['fixtures']
 tn_gen=g['Testnet10']['genesis_hash'];dev_gen=g['Devnet']['genesis_hash'];genids={n:d['genesis_hash']for n,d in g.items()};assert len(genids)==4
 assert tn_gen=='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'and dev_gen=='4cb48d0b2073b802360145a15ad1abdc01d89b5c2fe4722630ab9b5fe9dfc4f2'
 old=json.loads(exact(P/'genesis-prefix-seq-replay/source-receipt.json','318d3873b4d6eabccd67ced049e83aa067936af292077bd7b76994daf15e8f48'))['archives']
 archives={};direct=[]
 for name,v in sorted(old.items()):
  p=R/v['file'];raw=exact(p,v['sha256']);known={};children=[]
  with gzip.open(p,'rt')as f:
   cfg=json.loads(next(f));assert cfg==v['full_archive_override'] and cfg['skip_proof_of_work'] is True and cfg['max_block_level']==254
   h=json.loads(next(f))['header'];assert h['hash']==dev_gen and B(preimage(h))==dev_gen;known[dev_gen]=0
   prior={x['id']:x for x in v['frames']}
   for row,line in enumerate(f,1):
    h=json.loads(line)['header'];i=h['hash'];assert i not in known and B(preimage(h))==i
    ps=levels(h);assert ps and all(x in known for x in ps[0]);known[i]=row
    if dev_gen in ps[0]:
     assert ps[0]==[dev_gen]and int(h['blueScore'])==1 and int(h['daaScore'])==0
     record={'row':row,'id':i,'direct_parents':ps[0],'blue_score':int(h['blueScore']),'daa_score':int(h['daaScore']),'timestamp':int(h['timestamp']),'version':h['version'],'bits':h['bits'],'source_genesis':dev_gen,**fixed(h,254)}
     if i in prior:assert record['pow_le']==prior[i]['evaluated_pow_le']and record['pow_meets_claimed_target']==prior[i]['pow_meets_claimed_target'];record['prior_receipt_match']=True
     children.append(record);direct.append(record)
  archives[name]={'source':v['file'],'archive_sha256':v['sha256'],'canonical_headers_rehashed':len(known),'original_skip_pow':True,'genesis_direct_children':children,'strict_positive_direct_children':sum(x['pow_meets_claimed_target']for x in children)}
 assert sum(x['canonical_headers_rehashed']for x in archives.values())==10268 and len(direct)==7
 # Exact canonical actual TN10 public capture and prior independently verified actual fixed proof roster.
 pp=P/'tn10-header-bundle-context/public-header-bundle.json.gz';raw=exact(pp,'6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac');bundle=json.loads(gzip.decompress(raw));rows=bundle['rows']
 prior=json.loads(exact(P/'tn10-header-bundle-context/source-receipt.json','f05fe16a039f20568d129dd8cc7f7f94f45c9aac307035035200a92893bdec1e'))['fixtures']['actual_full'];proofs=prior['proofs'];assert len(rows)==len(proofs)==251
 actual={};valid=0
 for x,p in zip(rows,proofs):
  h=x['header'];i=x['id'];assert i not in actual and B(preimage(h))==i==p['hash'] and B(preimage(h,True))==p['pre'];v=int.from_bytes(bytes.fromhex(p['pow']),'little');assert v<=target(h) and max(250-v.bit_length(),0)==p['level'];valid+=1;actual[i]=h
 assert valid==251
 parents={x for h in actual.values()for x in levels(h)[0]};external=parents-set(actual)-{tn_gen};all_levels={p for h in actual.values()for l in levels(h)for p in l};missing_all=all_levels-set(actual)-{tn_gen};missing_point={h['pruningPoint']for h in actual.values()}-set(actual)-{tn_gen};assert len(external)==5 and len(missing_all)==41 and len(missing_point)==1 and len(missing_all|missing_point)==prior['external']==42
 rooted={tn_gen};change=True
 while change:
  new={i for i,h in actual.items()if all(p in rooted for p in levels(h)[0])};change=not new<=rooted;rooted|=new
 oldscope=json.loads(exact(P/'tn10-genesis-linear-header-validator/source-receipt.json','02bdc827e192aba96d1c2d2a151efe766310fe5237e41afbd50b2053bc0dfb9e'))
 captures=[];all_canonical=dict(actual)
 for d in oldscope['corpus_coverage']:
  path=d['source'];data=exact(P/path,d['sha256'])
  if 'body-source' in path:
   body=json.loads(data);assert all(r['id']==rows[r['row']]['id']for r in body['exact_bodies']+body['excluded_bodies'])
   continue
  if path.endswith('.gz') or 'genesis-capture' in path:continue
  hs=list(walk(json.loads(data)));assert len(hs)==d['headers'];complete=0;missing=0;found=0
  for i,h in hs:
   found+=bool(levels(h) and tn_gen in levels(h)[0])
   if i and B(preimage(h))==i:complete+=1;all_canonical[i]=h
   else:missing+=1
  captures.append({'source':path,'sha256':d['sha256'],'header_projections':len(hs),'canonical_matches':complete,'incomplete_or_unbound':missing,'genesis_direct_children':found})
 # Later 24/32 candidate acquisitions use the exact same source projection, not new complete ancestry.
 subsets=[]
 for path,w in [('tn10-public-capture24-adapter/fixture-manifest.json','124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47'),('tn10-public-capture32-adapter/fixture-manifest.json','fea94c32692fbd851e2b320c4da67f5ce8a5c57bd4dc9cae55989c0f04222159')]:
  x=json.loads(exact(P/path,w));assert x['header_projection_sha256']==H(raw) and x['original_batch_sha256']==bundle['original_batch_sha256'];subsets.append({'source':path,'sha256':w,'same_header_projection_sha256':x['header_projection_sha256'],'target_row':x['target_row'],'target_id':x['target_id'],'unavailable_predecessor_count':x['unavailable_predecessor_count']})
 # Local exact Grok PR7 full RPC adapter example and the point/parent incomplete projection (nothing fetched).
 ref='c0634924948e38f2552450d5f92eb64ac3408e6a';assert subprocess.check_output(['git','-C',str(G),'rev-parse','refs/pull/7/head'],text=True).strip()==ref
 grok=[]
 for n,w in [('control','3b89b0429a02e8fd632e6026f2331972aee26780de196f933b832a892530f615'),('corpus','d5146de92262b9fb2b9e63434f35ad50264405418cfee214965963d51d41d6e1'),('parent','2eb96c9c71c16e3d3c8bf43034f7dab278711817ea4c9522e72c634180ff09b3'),('point','f52dd80a21f3bbed5812f3a21bdfb38de1a775f7c599fbca4e16fa650344ca0e')]:
  rawp=subprocess.check_output(['git','-C',str(G),'show',ref+':blood-port/tn10-rpc-header-adapter/fixtures/'+n+'.json']);assert H(rawp)==w;x=json.loads(rawp);i=x['hash'];h=x['header'];computed=B(preimage(h));row={'name':n,'sha256':w,'claimed_id':i,'computed_id':computed,'canonical_id_matches':i==computed,'parent_levels':len(levels(h)),'direct_parents':levels(h)[0],'blue_score':int(h['blueScore']),'daa_score':int(h['daaScore'])}
  if i==computed:
   all_canonical[i]=h
   if n=='control':row['single_fixed_original_proof']=fixed(h,250)
  grok.append(row)
 # Official fresh isolated reference genesis proof contains no other block.
 official=json.loads(exact(P/'peer-pruning-wire-sync/ACTUAL-GENESIS-PROOF.json','f1a4bd39db5ad68242619448e8b33fffdc78030885b6ac397251aca7ed6d9b8e'))
 assert official['configured_genesis']==tn_gen and official['unique_headers']==1 and official['proof_chunks']==251
 # Known original published vectors contain exactly four genesis roots, then unit/synthetic fixtures.
 hv=json.loads(exact(P/'consensus-header/fixtures/header-vectors.json','13538e40a80f1cafada8c7009294bc57d41ec74aea20247dadf87d1b15837541'))
 assert len(hv)==7 and {x['blake2b_hash']for x in hv[:4]}==set(genids.values());assert all(B(bytes.fromhex(x['preimage_hex']))==x['blake2b_hash']for x in hv)
 # Original DAG-only and reachability shapes are not immutable header inputs.
 shapes=[]
 for p in sorted((R/'testing/integration/testdata/reachability').glob('*.gz')):
  j=json.load(gzip.open(p,'rt'));assert all(set(x)=={'id','parents'}for x in j);shapes.append({'path':str(p.relative_to(R)),'sha256':H(p.read_bytes()),'rows':len(j),'kind':'abstract id/parents only'})
 for p in sorted((R/'testing/integration/testdata/dags').glob('*.json')):
  j=json.loads(p.read_bytes());assert 'GenesisID'in j and 'Blocks'in j and all('ID'in x and 'ExpectedScore'in x for x in j['Blocks']);shapes.append({'path':str(p.relative_to(R)),'sha256':H(p.read_bytes()),'rows':len(j['Blocks']),'kind':'abstract GHOSTDAG expected score/color only'})
 direct_public=[i for i,h in all_canonical.items()if levels(h) and any(gid in levels(h)[0] for gid in genids.values())];assert not direct_public
 union_direct={p for h in all_canonical.values()for p in levels(h)[0]};union_external=union_direct-set(all_canonical)-{tn_gen}
 for q in grok:q['direct_parents_absent_from_all_canonical_public_sources']=[p for p in q['direct_parents']if p not in all_canonical and p!=tn_gen]
 combined_rooted={tn_gen};change=True
 while change:
  n={i for i,h in all_canonical.items()if levels(h)and all(p in combined_rooted for p in levels(h)[0])};change=not n<=combined_rooted;combined_rooted|=n
 return {'scope':'Source-only already local exact public archival evidence and previously verified proof receipts; no new network, mining/nonce search, compile or ordinary status. Fixed proof re-evaluated on identified same-source genesis children only and one pinned extra public current control.','upstream_commit':'2607c4629fe3eddad4e957247c6955358fc96e04','original_source_pins':rp,'configured_genesis_ids':genids,'original_archive_canonical_header_count':sum(x['canonical_headers_rehashed']for x in archives.values()),'archival_direct_children_fixed_nonce_checks':len(direct),'archives':archives,'tn10_current_capture':{'canonical_headers_rehashed':len(actual),'prior_fixed_pow_receipts_matched_and_target_checked':valid,'unavailable_direct_parent_refs_unique':len(external),'unavailable_direct_parent_ref_occurrences':sum(p in external for h in actual.values()for p in levels(h)[0]),'unavailable_higher_and_direct_parent_ids_unique':len(missing_all),'separate_unavailable_declared_pruning_point_ids':sorted(missing_point),'total_prior_missing_parent_or_point_ids_unique':len(missing_all|missing_point),'direct_genesis_children':sum(tn_gen in levels(h)[0]for h in actual.values()),'reachable_from_configured_genesis_with_only_this_capture':len(rooted)-1,'blue_score_range':[min(int(h['blueScore'])for h in actual.values()),max(int(h['blueScore'])for h in actual.values())],'daa_score_range':[min(int(h['daaScore'])for h in actual.values()),max(int(h['daaScore'])for h in actual.values())]},'earlier_capture_files':captures,'same_projection_subsets':subsets,'official_fresh_reference_genesis_proof':{'proof_chunks':official['proof_chunks'],'unique_headers':official['unique_headers'],'configured_genesis':tn_gen},'latest_local_grok_adapter_commit':ref,'latest_local_grok_projection_checks':grok,'all_public_canonical_headers_after_prior_capture_and_grok_union':len(all_canonical),'all_public_direct_children_any_configured_genesis':direct_public,'full_union_rooted_from_configured_tn10_genesis':len(combined_rooted)-1,'full_union_missing_direct_parent_ids':sorted(union_external),'previous_configured_tn10_first_child_expected_current_reference_profile':oldscope['first_child_expected'],'abstract_original_test_datasets_excluded':shapes,'strict_positive_anchored_direct_children_found':sum(x['pow_meets_claimed_target']for x in direct)+len(direct_public),'actual_ordinary_admission_executed':False,'actual_status':False,'actual_write':False,'current_admission':False}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('rust');p.add_argument('port');p.add_argument('git');a=p.parse_args();print(json.dumps(run(a),sort_keys=True,indent=2))
