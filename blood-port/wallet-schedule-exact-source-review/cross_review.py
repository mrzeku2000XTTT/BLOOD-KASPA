#!/usr/bin/env python3
"""Source-derived numeric audit only: no Blood/Rust execution or transactions."""
import json,hashlib,base64,gzip,sys,subprocess,math,copy
from pathlib import Path
from collections import deque,Counter
from bisect import bisect_left
root,rust,pin_file,prior_expected,out=map(Path,sys.argv[1:])
sha=lambda b:hashlib.sha256(b).hexdigest()
assert subprocess.check_output(['git','-C',str(rust),'rev-parse','HEAD']).decode().strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
pins=json.loads(pin_file.read_text());assert len(pins)==6 and all(sha((rust/n).read_bytes())==h for n,h in pins.items())
g=(rust/'wallet/core/src/tx/generator/generator.rs').read_text();mass=(rust/'wallet/core/src/tx/mass.rs').read_text()
cons=(rust/'consensus/core/src/mass/mod.rs').read_text();par=(rust/'consensus/core/src/config/params.rs').read_text();cst=(rust/'consensus/core/src/constants.rs').read_text()
assert 'fee_rate * mass as f64' in g and 'context.utxo_stash.push_back(utxo_entry_reference)' in g and 'previous.utxo_accumulator.into_iter()' in g
assert 'MINIMUM_RELAY_TRANSACTION_FEE_PER_KG: u64 = 100_000' in mass and 'SIGNATURE_SIZE: u64 = 1 + 64 + 1' in mass
assert 'if outs_plurality == 1' in cons and 'saturating_sub(harmonic_ins)' in cons
assert 'STORAGE_MASS_PARAMETER: u64 = SOMPI_PER_KASPA * 10_000' in cst and 'TRANSIENT_BYTE_TO_MASS_FACTOR: u64 = 4' in cst
dev=par.split('pub const DEVNET_PARAMS: Params = Params {',1)[1];assert 'compute: 500_000, storage: 500_000, transient: 1_000_000' in dev
m=json.loads((root/'manifest.json').read_text())['files']['source-receipt.json']
packed=b''
for c in m['chunks']:
 b=(root/c['file']).read_bytes();assert len(b)==c['bytes'] and sha(b)==c['sha256'];packed+=b
z=base64.b64decode(packed);assert len(z)==m['compressed_bytes'] and sha(z)==m['compressed_sha256'];raw=gzip.decompress(z);assert len(raw)==m['bytes'] and sha(raw)==m['sha256']=='67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53'
x=json.loads(raw)['actual_children']['5000'];s=x['rows'][0]['script'];daa=x['pov']
rows=[r for r in x['rows'] if r['version']==0 and r['script']==s and r['daa']<=daa and daa-r['daa']>=(200 if r['coinbase']else 10)]
assert len(rows)==6611 and sum(r['value']for r in rows)==210539999999813
MAX=2_900_000_000_000_000_000;LIMIT=500000;C=10**12
def ref_mass(n):
 # Original upstream fields; no Blood function calls.
 size=(2+8+8+8+20+8+32+8)+(32+4+8+8+66)*n+(8+2+8+34)
 return max(size+(2+34)*10+n*1000,math.ceil((size*4)*.5))
def port_mass(n):
 size=94+52+118*n;return max(size+360+1000*n,size*2)
rate_samples=[0,1,99,100,101,128,300,1000,999999,1000000]
precision=0
for n in range(1,448):
 a=ref_mass(n);b=port_mass(n);assert a==b
 if a<=LIMIT:
  for rate in rate_samples:
   assert max(a*100,int(float(rate)*float(a)))==max(b*100,b*rate)
   precision+=1
assert ref_mass(446)==499134 and ref_mass(447)==500252
def row(stage,kind,first,group,rate,ref):
 non=ref_mass(len(group))if ref else port_mass(len(group))
 fee=max(non*100,int(float(rate)*float(non)) if ref else rate*non)
 value=sum(group);o=value-fee
 if o<=0:return 'Insufficient',None
 storage=max(0,C//o-sum(C//v for v in group))
 standard=max(non,storage)
 if standard>LIMIT:return 'Nonstandard',None
 return 'Success',dict(stage=stage,kind=kind,first=first,count=len(group),input_value=value,fee=fee,output_value=o,
   noncontextual_mass=non,relay_mass=non,contextual_storage=storage,standard_mass=standard)
def model(values,rate,ref):
 initial=sum(values)
 if not 0<=rate<=1000000:return ('Rate',None)
 if len(values)>8192 or any(v<=0 for v in values)or initial>MAX:return ('BoundsOrAmount',None)
 if len(values)<2:return ('NoOpFewerThanTwo',0)
 out=[];stage=0;stream=values
 while True:
  groups=[]
  if ref:
   pool=deque(stream);group=[]
   while pool:
    v=pool.popleft()
    if ref_mass(len(group)+1)>LIMIT:
     pool.appendleft(v);groups.append(group);group=[]
    else:group.append(v)
   groups.append(group)
  else:
   at=0;group=[]
   while at<len(stream):
    if port_mass(len(group)+1)>LIMIT:
     groups.append(group);group=[]
    else:
     group.append(stream[at]);at+=1
   groups.append(group)
  final=len(groups)==1
  if final:
   rg=groups[0];non=ref_mass(len(rg))if ref else port_mass(len(rg))
   fee=max(non*100,int(float(rate)*float(non))if ref else non*rate)
   total=sum(rg)
   if total<fee:return ('Insufficient',None)
   if (total-fee)//603<100:
    # The finite port intentionally refuses a partial prior schedule, even
    # if the original streaming generator already emitted prior nodes.
    return ('InsufficientAfterEarlierStage'if out else'NoOpDust',None if out else fee)
  outputs=[];offset=0
  for i,group in enumerate(groups):
   k='Final'if final else 'Edge'if i+1==len(groups)else'Node'
   status,t=row(stage,k,offset,group,rate,ref)
   if status!='Success':return status,None
   out.append(t);outputs.append(t['output_value']);offset+=len(group)
  stage+=1
  if final:
   fees=sum(t['fee']for t in out);assert fees+outputs[0]==initial
   return ('Complete',dict(stages=stage,transactions=out,aggregate_fee=fees,final_output=outputs[0],aggregate_mass=sum(t['standard_mass']for t in out)))
  stream=outputs
order={'wallet_smallest':sorted(rows,key=lambda r:(r['value'],r['id'],r['index'])),'source_key':sorted(rows,key=lambda r:(r['id'],r['index']))}
cases=[];outcomes=Counter()
for name,rs in order.items():
 for n in [1,2,445,446,447,892,893,2048,6611]:
  for rate in [0,100,101,300,1000000]:
   values=[r['value']for r in rs[:n]]
   a=model(values,rate,True);b=model(values,rate,False);assert a==b,(name,n,rate,a,b)
   status,report=a;outcomes[status]+=1
   cases.append({'order':name,'count':n,'rate':rate,'status':status,'summary':report if report is None or type(report) is int else {k:v for k,v in report.items()if k!='transactions'},'schedule_sha256':sha(json.dumps(report,sort_keys=True,separators=(',',':')).encode())if report is not None else None})
old=json.loads(prior_expected.read_text())
for k,rs in order.items():
 status,r=model([x['value']for x in rs[:447]],0,True)
 assert status=='Complete'
 assert all(r[n]==old['cases'][k][n]for n in r)
 # Exact cap semantics are narrower than upstream streaming; for complete
 # schedules all strictly positive fees sum and cap-1 refusal follows.
 total_fee=r['aggregate_fee'];assert total_fee==50350000
# Actual archive-backed numerical dust pair. No original record key or transaction exported.
vals=sorted(r['value']for r in rows)
min_fee=ref_mass(2)*100
pair=None
for i,a in enumerate(vals):
 j=bisect_left(vals,max(1,min_fee-a),i+1)
 if j<len(vals) and min_fee<=a+vals[j]<min_fee+60300:
  pair=(a,vals[j]);break
if pair:
 ref=model(list(pair),0,True);port=model(list(pair),0,False);assert ref==port and ref==('NoOpDust',min_fee)
else:ref=None
# Replicate currently private geometry-only guard (not the trusted scheduler).
# Deliberately change numerical diagnostics without creating actual records
# or invoking the implementation. It shows why a detached check is NOT an
# independent exact fee validator, even though current bind invokes the
# trusted scheduler internally.
def geometry(values,report,cap):
 groups=[values[i:i+446]for i in range(0,len(values),446)];schedule=report['transactions']
 expected_stages=1 if len(groups)==1 else 2
 if report['stages']!=expected_stages or len(schedule)>20:return False
 stream=values;pos=fees=masses=0
 for stage in range(report['stages']):
  cursor=0;produced=[];final=stage+1==report['stages']
  while pos<len(schedule) and schedule[pos]['stage']==stage:
   t=schedule[pos];n=t['count']
   if cursor>len(stream)or t['first']!=cursor or not 1<=n<=446 or n>len(stream)-cursor:return False
   if stage==0 and (pos>=len(groups)or n!=len(groups[pos])):return False
   last=cursor+n==len(stream);kind='Final'if final else'Edge'if last else'Node'
   if t['kind']!=kind or(final and not last)or(not final and not last and n!=446):return False
   v=sum(stream[cursor:cursor+n]);non=port_mass(n)
   if t['input_value']!=v or t['fee']>=v or t['output_value']!=v-t['fee'] or t['fee']>cap-fees or t['standard_mass']>LIMIT or t['noncontextual_mass']!=non or t['relay_mass']!=non or t['standard_mass']!=max(t['contextual_storage'],non):return False
   fees+=t['fee'];masses+=t['standard_mass'];produced.append(t['output_value']);cursor+=n;pos+=1
  if cursor!=len(stream)or not produced or(stage==0 and pos!=len(groups))or(not final and len(produced)<2)or(final and len(produced)!=1):return False
  stream=produced
 return pos==len(schedule)and len(stream)==1 and fees==report['aggregate_fee']and masses==report['aggregate_mass']and fees<=sum(values)and stream[0]==sum(values)-fees and report['final_output']==stream[0]
values=[r['value'] for r in order['wallet_smallest'][:447]]
_,good=model(values,0,True);cap=good['aggregate_fee']
assert geometry(values,good,cap)
fee_edit=copy.deepcopy(good)
fee_edit['transactions'][0]['fee']-=1
fee_edit['transactions'][0]['output_value']+=1
fee_edit['transactions'][2]['input_value']+=1
fee_edit['transactions'][2]['output_value']+=1
fee_edit['aggregate_fee']-=1;fee_edit['final_output']+=1
assert geometry(values,fee_edit,cap) and fee_edit!=good
storage_edit=copy.deepcopy(good)
assert storage_edit['transactions'][1]['contextual_storage']==1429 and storage_edit['transactions'][1]['standard_mass']==1624
storage_edit['transactions'][1]['contextual_storage']=0
assert geometry(values,storage_edit,cap)and storage_edit!=good
r={'scope':'read-only independently source-derived arithmetic and geometry review, not Blood/Rust execution; historical public receipt; no transaction objects or authority',
   'original_reference_pins':pins,'source_receipt_sha256':m['sha256'],'prior_expectations_sha256':sha(prior_expected.read_bytes()),
   'cardinalities_1_through_447_compared':447,'selected_integer_rate_precision_comparisons':precision,
   'exactness_reason':'All network standard relay masses <=500000, permitted integer rate <=1,000,000, product<=500,000,000,000<2^53. Exact integer cast parity in original f64 rate multiply; fractional rates purposely unsupported.',
   'archive_order_count_rate_cases':len(cases),'outcomes':dict(outcomes),'cases':cases,'prior_two_actual_447_schedules_match_all_expected_fields':True,
   'actual_dust_pair_values':pair,'dust_pair_result':ref,
   'maximum_bound_arithmetic':{'max_input_total':MAX,'source_key_count':8192,'max_stage_zero_groups':19,'max_steps':20,'max_stages':2,'max_audit_order_bytes':8192*98,'max_fee_product':LIMIT*1000000,'max_harmonic_sum':8192*C,'max_aggregate_standard_mass':20*LIMIT},
   'private_geometry_counterexamples':{'fee_minus_one_with_conservation_fields_repaired':{'geometry_model_pass':True,'exact_scheduler_result_differs':True},'contextual_storage_1429_to_0_when_noncontextual_dominates':{'geometry_model_pass':True,'exact_scheduler_result_differs':True}},
   'current_binding_uses_trusted_scheduler_directly':True,'public_raw_schedule_route':False,'runtime_executions':0}
out.write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:r[k]for k in ['cardinalities_1_through_447_compared','selected_integer_rate_precision_comparisons','archive_order_count_rate_cases','outcomes','actual_dust_pair_values','dust_pair_result','private_geometry_counterexamples']},indent=2))
