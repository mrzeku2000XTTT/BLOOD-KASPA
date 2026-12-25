"""Exact prior official relay/genesis capture; archived diagnostic locator; actual Rust heuristic/status oracle."""
from pathlib import Path
import hashlib,json,sys,subprocess,tempfile,shutil,re,ast,random,os
D=Path(__file__).resolve().parent;P=Path(os.environ['BLOOD_RESTORED_PORT_ROOT']) if 'BLOOD_RESTORED_PORT_ROOT' in os.environ else D.parent;UP=Path(sys.argv[1]).resolve();RUSTC=Path(sys.argv[2]).resolve()
G='2607c4629fe3eddad4e957247c6955358fc96e04';sha=lambda b:hashlib.sha256(b).hexdigest()
protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
B=P/'next-tn10-ibd-body-progression';assert sha((B/'SHA256SUMS').read_bytes())=='009b39bcb4955dbaf731c283059fa1bc52ea685e90b007ae20cb49997d6cfab0'
for ln in (B/'SHA256SUMS').read_text().splitlines():
 dig,n=ln.split('  ');assert sha((B/n).read_bytes())==dig
bm=json.loads((B/'VECTORS.json').read_text());bv={}
for ln in (B/'vectors.blood').read_text().splitlines():
 z=re.fullmatch(r'priv fn v_(\w+)\(\)->Vec<u8>\s*\{\s*(\[.*\])\s*\}',ln)
 if z:
  raw=bytes(ast.literal_eval(z.group(2)));assert sha(raw)==bm['vectors'][z.group(1)]['sha256'];bv[z.group(1)]=raw
assert len(bv)==len(bm['vectors'])
capturep=P/'node-p2p-rpc-checkpoint-loopback/VERIFICATION.json';capture=json.loads(capturep.read_text())
assert sha(capturep.read_bytes())=='ba3ce92b39cc5180e1a9863a71dd1d0dc6f0cabd4c8dd1d3853cb7cb98c4cbc1'
cap=next(c['actual_capture']for c in capture['cases']if c['protocol']==11 and c['mode']=='valid')
def actual_frame(row):
 raw=bytes.fromhex(row['wire_hex']);assert sha(raw)==row['sha256'];return raw
gen_frames=[actual_frame(next(x for x in cap if x['field']==k))for k in [54,43,13,57]]
pin=sha(b'KBLSTA01'+b''.join(len(x).to_bytes(8,'little')+x for x in gen_frames))
assert pin=='fff472c784e7e1c809d1d44651ab376f9133f9d394d5d547b3def31663fec8e4'
relayp=P/'node-relay-reference-intake/VERIFICATION.json';relay=json.loads(relayp.read_text())
actual=next(c['actual_frames']for c in relay['cases']if c['protocol']==11)
real400=actual_frame(next(x for x in actual if x['field']==2 and x['route']==400))
real401=actual_frame(next(x for x in actual if x['field']==2 and x['route']==401))
pins={}
def source(p):
 raw=subprocess.check_output(['git','-C',str(UP),'show',G+':'+p]);pins[p]=sha(raw);return raw
flow=source('protocol/flows/src/v10/blockrelay/flow.rs').decode()
ctx=source('protocol/flows/src/flow_context.rs').decode();status=source('consensus/core/src/blockstatus.rs').decode()
params=source('consensus/core/src/config/params.rs').decode();bps=source('consensus/core/src/config/bps.rs').decode()
for p in ['protocol/flows/src/v10/blockrelay/handle_requests.rs','protocol/flows/src/v10/request_block_locator.rs','protocol/flows/src/flowcontext/orphans.rs','protocol/p2p/src/common.rs','consensus/src/processes/sync/mod.rs']:source(p)
assert re.search(r'net: NetworkId::with_suffix\(NetworkType::Testnet, 10\)',params)
assert re.search(r'pub type TenBps = Bps<10>;',bps) and re.search(r'10 => 124',bps)
def method(src,sig):
 start=src.index(sig);brace=src.index('{',start);n=1;i=brace+1
 while n:
  if src[i]=='{':n+=1
  elif src[i]=='}':n-=1
  i+=1
 return src[start:i]
heur=method(flow,'fn check_orphan_ibd_conditions(')
body=method(status,'pub fn has_block_body(')
# Verify actual relay ordering and reverse has_block_body scan from source.
loc=method(flow,'async fn check_orphan_resolution_range(')
assert 'RequestBlockLocatorMessage { high_hash: Some(hash.into()), limit: self.ctx.orphan_resolution_range() }' in loc and 'locator_hashes.into_iter().rev()' in loc and 's.has_block_body()' in loc
assert 'Err(RuleError::MissingParents(missing_parents))' in flow and 'self.process_orphan' in flow
assert 'if block.hash() != requested_hash' in flow
# Compile exact method bodies and exact config computation lines with
# typed minimal stubs; not a Rust node or consensus adapter.
base_line=re.search(r'const BASELINE_ORPHAN_RESOLUTION_RANGE: u32 = \d+;',ctx).group(0)
max_line=re.search(r'const MAX_ORPHANS_UPPER_BOUND: usize = \d+;',ctx).group(0)
bps_line=re.search(r'let bps = config.bps\(\) as usize;',ctx).group(0)
range_line=re.search(r'let orphan_resolution_range = BASELINE_ORPHAN_RESOLUTION_RANGE[^;]+;',ctx).group(0)
pool_line=re.search(r'let max_orphans\s*=\s*\(2u64.pow\(orphan_resolution_range\) as usize\)[^;]+;',ctx).group(0)
MAX=(1<<64)-1
cases=[(None,x)for x in [0,1,MAX]]
for r in [0,1,101,102,103,512,1024,10**8,MAX-513,MAX-512,MAX-1,MAX]:
 for off in [-103,-102,-101,-1,0,1,511,512,513]:
  cases.append((r,max(0,min(MAX,r+off))))
rng=random.Random(12331)
for _ in range(45):cases.append((rng.randrange(1<<64),rng.randrange(1<<64)))
rs='''struct Ctx{ d: Option<u64>, n:usize }
impl Ctx{fn ibd_relay_daa_score(&self)->Option<u64>{self.d} fn max_orphans(&self)->usize{self.n}}
struct Flow{ctx:Ctx}
impl Flow{'''+heur+'''}
#[derive(Copy,Clone)] enum BlockStatus{StatusInvalid,StatusUTXOValid,StatusUTXOPendingVerification,StatusDisqualifiedFromChain,StatusHeaderOnly}
impl BlockStatus{'''+body+'''}
struct Config; impl Config{fn bps(&self)->u64{10} fn ghostdag_k(&self)->u16{124}}
'''+base_line+max_line+'''fn main(){
let config=Config;'''+bps_line+range_line+pool_line+'''
println!("profile {} {}",orphan_resolution_range,max_orphans);
for s in [BlockStatus::StatusInvalid,BlockStatus::StatusUTXOValid,BlockStatus::StatusUTXOPendingVerification,BlockStatus::StatusDisqualifiedFromChain,BlockStatus::StatusHeaderOnly]{println!("status {}",s.has_block_body());}
'''
for r,x in cases:rs+=f'println!("case {{}}",Flow{{ctx:Ctx{{d:{f"Some({r}u64)" if r is not None else "None"},n:max_orphans}}}}.check_orphan_ibd_conditions({x}u64));\n'
rs+='}\n'
with tempfile.TemporaryDirectory(prefix='relay-orphan-oracle-') as td:
 t=Path(td);(t/'oracle.rs').write_text(rs)
 subprocess.run([str(RUSTC),'--edition=2021',str(t/'oracle.rs'),'-o',str(t/'oracle')],check=True)
 output=subprocess.check_output([str(t/'oracle')],text=True).splitlines()
 assert output[0]=='profile 9 1024' and output[1:6]==['status false','status true','status true','status true','status false']
 results=[x=='case true' for x in output[6:]];assert len(results)==len(cases)
 assert all(y==(r is not None and min(MAX,x+102)>r and x<min(MAX,r+512)) for (r,x),y in zip(cases,results))
 for p in ['protocol/p2p/proto/messages.proto','protocol/p2p/proto/p2p.proto']:(t/Path(p).name).write_bytes(source(p))
 def q(x):return '"'+''.join(f'\\{z:03o}'for z in x)+'"'
 def hf(name,x):return f'{name} {{ bytes:{q(x)} }}'
 def env(name,txt='',req=0,resp=0):
  text=f'{name} {{ {txt} }}'+(f' request_id:{req}'if req else '')+(f' response_id:{resp}'if resp else '')
  return subprocess.check_output([protoc,f'-I{t}','--encode=protowire.KaspadMessage','messages.proto'],input=text.encode())
 def varint(raw,p):
  v=0;shift=0
  while True:
   z=raw[p];p+=1;v|=(z&127)<<shift
   if z<128:return v,p
   shift+=7
 def nested(raw,p,field):
  tag,p=varint(raw,p);assert tag==field*8+2
  n,p=varint(raw,p);assert p+n<=len(raw);return raw[p:p+n]
 archived_full=nested(bv['full_c83'],0,13)
 full_text=subprocess.check_output([protoc,f'-I{t}','--decode=protowire.BlockMessage','p2p.proto'],input=archived_full).decode()
 g=bv['genesis'];c=bv['c'];a=bv['a']
 v={'genesis':g,'candidate':c,'parent':a,'cap_pin':bytes.fromhex(pin),'cap_locator':gen_frames[0],'cap_done':gen_frames[1],'cap_block':gen_frames[2],'cap_body':gen_frames[3],
    'actual_genesis_relay400':real400,'actual_genesis_relay401':real401}
 v['req_genesis400']=env('requestRelayBlocks',hf('hashes',g),req=400)
 v['inv_genesis']=env('invRelayBlock',hf('hash',g))
 v['inv_candidate']=env('invRelayBlock',hf('hash',c))
 v['inv_parent']=env('invRelayBlock',hf('hash',a))
 v['inv_wrongroute']=env('invRelayBlock',hf('hash',c),req=400)
 v['inv_empty']=env('invRelayBlock')
 v['req_candidate400']=env('requestRelayBlocks',hf('hashes',c),req=400)
 v['req_parent400']=env('requestRelayBlocks',hf('hashes',a),req=400)
 v['req_multi']=env('requestRelayBlocks',hf('hashes',c)+' '+hf('hashes',a),req=400)
 v['candidate_block400']=env('block',full_text,resp=400)
 v['candidate_block401']=env('block',full_text,resp=401)
 v['wrong_type400']=env('ibdBlock',full_text,resp=400)
 headertext=subprocess.check_output([protoc,f'-I{t}','--decode=protowire.BlockHeader','p2p.proto'],input=bv['header_c']).decode()
 v['empty_body400']=env('block','header { '+headertext+' }',resp=400)
 for k,high,lim,route in [('req_locator',c,9,400),('req_locator_parent',a,9,400),('req_locator_small',c,8,400),('req_locator_badroute',c,9,401),('req_locator_genesis',g,9,400)]:
  v[k]=env('requestBlockLocator',hf('highHash',high)+f' limit:{lim}',req=route)
 def loc(values,route=400):return env('blockLocator',' '.join(hf('hashes',x)for x in values),resp=route)
 v['loc_archive_only']=loc([c,a])
 # Fabricated peer locator claim of genesis ancestry for adversarial
 # structural test; local genesis really known, ancestry is NOT proven.
 v['loc_claim_genesis']=loc([c,a,g])
 v['loc_repeat']=loc([c,c,a])
 v['loc_badfirst']=loc([a,c])
 v['loc_empty']=loc([])
 v['loc_toomany']=loc([c,a]*5)
 v['loc_wrongroute']=loc([c,a],401)
 v['loc_genesis_first']=loc([g])
 v['malformed']=bytes([42,128])
 refp=P/'peer-pruning-wire-sync/ACTUAL-GENESIS-REFUSALS.json';rf=next(x['actual_frames'][0] for x in json.loads(refp.read_text())['cases']if x['mode']=='smt-genesis')
 v['reject']=bytes.fromhex(rf['wire_hex']);assert sha(v['reject'])==rf['wire_sha256']
text='namespace kaspa.relayorphan\n'+'\n'.join(f'priv fn v_{k}()->Vec<u8>{{{list(x)}}}'for k,x in v.items())+'\n'
text+='priv struct HeuristicCase{d:Option<u64>,orphan:u64,result:bool}\n'
text+='priv fn heuristic_cases()->Vec<HeuristicCase>{['+', '.join(f'HeuristicCase{{d:{".None" if r is None else f".Some({r})"},orphan:{x},result:{str(y).lower()}}}'for (r,x),y in zip(cases,results))+']}\n'
doc={'scope':'Exact previous isolated official configured-genesis relay response and local authority capture; archived full body re-encoded with original protobuf, illustrative INV/locator only (fabricated genesis-claim adversarial test), no live/current ancestry/authority.','upstream':G,'source_sha256':pins,'body_manifest':sha((B/'SHA256SUMS').read_bytes()),'authority_capture_sha256':sha(capturep.read_bytes()),'authority_pin':pin,'actual_relay_capture_sha256':sha(relayp.read_bytes()),'rustc':subprocess.check_output([str(RUSTC),'--version'],text=True).strip(),'rust_source_sha256':sha(rs.encode()),'rust_cases':len(cases),'actual_profile':[9,1024],'status_has_body':[False,True,True,True,False],'protoc':subprocess.check_output([protoc,'--version'],text=True).strip(),'vectors':{k:{'bytes':len(x),'sha256':sha(x)}for k,x in v.items()}}
if '--verify'in sys.argv:
 assert (D/'vectors.blood').read_text()==text and json.loads((D/'VECTORS.json').read_text())==doc
else:
 (D/'vectors.blood').write_text(text);(D/'VECTORS.json').write_text(json.dumps(doc,indent=2)+'\n')
print(len(v),'exact actual/archived/protoc wire vectors;',len(cases),'actual compiled pinned Rust heuristic cases; range=9 cap=1024 and five statuses')
