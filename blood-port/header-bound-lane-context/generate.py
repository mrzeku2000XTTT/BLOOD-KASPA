"""Original public header/body and independent synthetic header DAA/PMT controls."""
import hashlib,json,sys,runpy,gzip,copy
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[1];P=H.parent/'covenant-lane-body-guard'
assert hashlib.sha256((P/'oracle.json').read_bytes()).hexdigest()=='4eb2a50e8965cd6ce1979ce0b9f6393a594b9ffdb32e918d4a7bfc1d26fb69f2'
own_ref=R/'consensus/src/pipeline/virtual_processor/utxo_validation.rs'
assert hashlib.sha256(own_ref.read_bytes()).hexdigest()=='dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0'
assert 'using its own DAA score for both POV and' in own_ref.read_text()
old=sys.argv[:];sys.argv=['body-generate.py','--check'];prior=runpy.run_path(str(P/'generate.py'),run_name='prior_body');sys.argv=old
canon,merkle,ident=prior['canon'],prior['merkle'],prior['ident'];M=(1<<64)-1;TH=500_000_000_000
def le(n,w=8):return n.to_bytes(w,'little')
def enc_header(h):
 levels=h['parentsByLevel'];work=bytes.fromhex(h['blueWork']).lstrip(b'\0')
 return le(h['version'],2)+le(len(levels))+b''.join(le(len(l))+b''.join(bytes.fromhex(x) for x in l) for l in levels)+b''.join(bytes.fromhex(h[k]) for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
def hh(raw):return hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()
def synth_header(daa,root):
 return dict(version=2,parentsByLevel=[['42'*32]],hashMerkleRoot=root.hex(),acceptedIdMerkleRoot='11'*32,utxoCommitment='22'*32,timestamp=999_900_000_000,bits=0,nonce=0,daaScore=daa,blueScore=daa,blueWork='01',pruningPoint='00'*32)
def finality(ts,daa,pmt):
 lookups=0;timed=0
 for j,t in enumerate(ts):
  n=t['lockTime']
  if n==0:continue
  b=daa
  if n>=TH:
   timed+=1;lookups=1
   if pmt is None:return dict(status='MISSING_PMT',ordinal=j,id=ident(t).hex(),lookups=lookups)
   b=pmt
  if n<b:continue
  for i,inp in enumerate(t['inputs']):
   if inp['sequence']!=M:return dict(status='NOT_FINALIZED',ordinal=j,id=ident(t).hex(),input=i,lookups=lookups)
 return dict(status='OK',time_locks=timed,lookups=lookups)
C=[]
def add(name,ts,daa=1000,pmt=None,header=None,origin='synthetic identity-only'):
 raw=[canon(t) for t in ts];root=merkle(raw);h=synth_header(daa,root) if header is None else header
 hr=enc_header(h);hid=hh(hr)
 assert h['hashMerkleRoot']==root.hex()
 if 'hash' in h:assert hid.hex()==h['hash']
 C.append(dict(name=name,txs=ts,header=hr.hex(),header_id=hid.hex(),root=root.hex(),declared_seq=h['acceptedIdMerkleRoot'],declared_utxo=h['utxoCommitment'],daa=h['daaScore'],raw=[x.hex() for x in raw],pmt=pmt,origin=origin,result=finality(ts,h['daaScore'],pmt)))
base0=next(c['txs'] for c in prior['C'] if c['name']=='runtime_budget0_body_isolation_pass')
base1=next(c['txs'] for c in prior['C'] if c['name']=='runtime_budget1_body_isolation_pass')
add('budget0_own_source',base0)
add('budget1_own_source',base1)
add('same_body_header_999',base1,999)
def edit(n,seq):
 t=copy.deepcopy(base1);t[1]['lockTime']=n;t[1]['inputs'][0]['sequence']=seq;return t
add('daa_lock_less',edit(999,0))
add('daa_lock_equal',edit(1000,0))
add('daa_lock_greater',edit(1001,0))
add('daa_lock_equal_all_final',edit(1000,M))
add('threshold_minus_one_is_daa',edit(TH-1,0))
add('time_lock_missing_median',edit(TH,0))
add('time_lock_all_final_still_needs_median',edit(TH,M))
add('time_lock_equal_fails',edit(TH,0),pmt=TH)
add('time_lock_less_pass',edit(TH,0),pmt=TH+1)
add('time_lock_equal_all_final_pass',edit(TH,M),pmt=TH)
add('relative_lock_only_header_pass',edit(0,1001))
two=edit(1000,M);extra=copy.deepcopy(two[1]['inputs'][0]);extra['previousOutpoint']['transactionId']='09'*32;extra['sequence']=0;two[1]['inputs'].append(extra)
add('two_inputs_second_not_final',two)
# Synthetic second tx: unique input, same lane, full raw body finality first.
x=copy.deepcopy(base1);second=copy.deepcopy(x[1]);second['inputs'][0]['previousOutpoint']['transactionId']='08'*32;second['lockTime']=1000;second['inputs'][0]['sequence']=0;x.append(second)
add('later_body_tx_blocks_first_review',x)
y=copy.deepcopy(x);y[1]['lockTime']=TH;y[1]['inputs'][0]['sequence']=M;y[2]['lockTime']=TH+1;y[2]['inputs'][0]['sequence']=M
add('two_time_locks_single_pmt_read',y,pmt=TH)
# Real public archive header/body, source-only, no replay.
p=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
with gzip.open(p,'rt') as f:next(f);rows=[json.loads(next(f)) for _ in range(213)]
a=rows[212];add('original_Custom450_row212_header_body',a['transactions'],header=a['header'],origin='original public archive exact header/body hash only')
D=dict(reference='v2.3.0 2607c4629fe3eddad4e957247c6955358fc96e04',prior_body_oracle_sha256='4eb2a50e8965cd6ce1979ce0b9f6393a594b9ffdb32e918d4a7bfc1d26fb69f2',own_block_pov_reference_sha256='dc018541a13ddf7f06eaae96d6f427eff57d3ab63302cfab3fc5bbbcd8bcd2a0',cases=C)
text='namespace kaspa.header_bound_lane\nstruct Case{name:str,header:Vec<u8>,id:Vec<u8>,raw:Vec<Vec<u8>>,root:Vec<u8>,seq:Vec<u8>,utxo:Vec<u8>,daa:u64,pmt:Option<u64>,status:str,ordinal:u64,txid:Vec<u8>,idx:u64,time_count:u64}\nfn cases()->Vec<Case>{[\n'
for c in C:
 r=c['result'];pmt='.None' if c['pmt'] is None else f'.Some({c["pmt"]}u64)'
 text+='Case{'+f'name:"{c["name"]}",header:hex_bytes("{c["header"]}"),id:hex_bytes("{c["header_id"]}"),raw:['+','.join(f'hex_bytes("{x}")' for x in c['raw'])+f'],root:hex_bytes("{c["root"]}"),seq:hex_bytes("{c["declared_seq"]}"),utxo:hex_bytes("{c["declared_utxo"]}"),daa:{c["daa"]}u64,pmt:{pmt},status:"{r["status"]}",ordinal:{r.get("ordinal",0)},txid:hex_bytes("{r.get("id","")}"),idx:{r.get("input",0)},time_count:{r.get("time_locks",0)}'+'},\n'
text+=']}\n'
for f,s in [('oracle.json',json.dumps(D,indent=2,sort_keys=True)+'\n'),('vectors.blood',text)]:
 p=H/f
 if '--check' in sys.argv:assert p.read_text()==s
 else:p.write_text(s)
print('header-body finality controls',len(C),'actual archive 1; synthetic',len(C)-1)
