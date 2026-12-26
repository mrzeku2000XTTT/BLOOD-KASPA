"""Independent public synthetic wallet-size descriptor arithmetic only."""
from pathlib import Path
import json,sys,math
H=Path(__file__).resolve().parent
MAX=2900000000000000000;C=10**12
def i(w=0,k=1,a=10000000000,s=34,cov=False):return dict(witness=w,commit=k,amount=a,script=s,cov=cov)
def o(v=9000000000,s=34,cov=False):return dict(value=v,script=s,cov=cov)
cases=[]
def case(name,v=0,ins=None,outs=None,payload=0,minsig=1,extra=0):
 ins=[i()] if ins is None else ins;outs=[o()] if outs is None else outs
 pad=66*max(minsig,1);filled=sum(x['witness']==0 for x in ins)
 b=94+payload+len(ins)*(52+2*v)+sum(x['witness'] for x in ins)+sum(18+x['script']+34*x['cov'] for x in outs)
 f=b+filled*pad;inc=b+len(ins)*pad
 units=sum(x['commit'] for x in ins)*(1000 if v==0 else 100)
 spk=sum(x['script']+2 for x in outs)*10
 full=(f,f+units+spk,4*f);incremental=(inc,inc+units+spk,4*inc)
 pi=[((63+x['script']+32*x['cov']+99)//100,x['amount']) for x in ins]
 po=[((63+x['script']+32*x['cov']+99)//100,x['value']) for x in outs]
 ip=sum(p for p,a in pi);op=sum(p for p,a in po);total=sum(a for p,a in pi)
 ho=sum(C*p*p//a for p,a in po)
 if op==1 or ip==1 or (op==2 and ip==2):sub=sum(C*p*p//a for p,a in pi)
 else:sub=ip*(C//max(1,total//ip))
 storage=max(0,ho-sub)
 approx=max(0,sum(C//a for p,a in po)-len(pi)*(C//(total//len(pi))))
 nctx=max(full[1],math.ceil(float(full[2])*0.5));standard=max(nctx,math.ceil(float(storage)))
 relay=nctx+extra;fee=min(MAX,relay*100 if relay else 100000)
 dust=[x['script']<33 or x['value']//(3*(18+x['script']+34*x['cov']+148))<100 for x in outs]
 r=dict(filled=filled,padding=pad,full=full,incremental=incremental,in_value=total,out_value=sum(x['value'] for x in outs),storage=storage,approx=approx,standard=standard,relay=relay,fee=fee,dust=dust)
 cases.append(dict(name=name,version=v,inputs=ins,outputs=outs,payload=payload,minsig=minsig,extra=extra,result=r))
case('one_v0_unsigned')
case('minimum_zero_clamps_one',minsig=0)
case('existing_ecdsa_bytes_not_padded_full',ins=[i(w=66)],outs=[o(s=35)])
case('mixed_empty_and_existing',ins=[i(),i(w=23,k=2)],outs=[o(15000000000)],minsig=3)
case('v0_partial_one_byte_is_not_empty',ins=[i(w=1)],minsig=5)
case('v1_budget_zero_plus_payload',v=1,ins=[i(k=0)],payload=19,minsig=2)
case('v1_max_budget_covenant_output',v=1,ins=[i(k=65535,cov=True)],outs=[o(cov=True)],payload=128)
case('v1_mixed_commitments_and_witness',v=1,ins=[i(k=1),i(w=12,k=3,s=120,cov=True)],outs=[o(15000000000,s=40,cov=True)],minsig=4)
case('large_count_length_only',v=1,ins=[i(k=1)],minsig=65535)
case('zero_output_mass',v=1,ins=[i(k=0)],outs=[])
case('plurality_exact_vs_generator_estimate',v=1,ins=[i(k=0)],outs=[o(100000000,s=35,cov=True)])
case('harmonic_relaxed_differs_from_generator',ins=[i(a=100000000),i(a=300000000)],outs=[o(90000000)])
case('storage_rounds_through_binary64',v=1,ins=[i(a=9000000000,k=0)],outs=[o(1,s=10000,cov=True)])
case('dust_boundary_schnorr_below',outs=[o(59999,34)])
case('dust_boundary_schnorr_exact',outs=[o(60000,34)])
case('dust_boundary_covenant',v=1,ins=[i(k=1)],outs=[o(70499,35,True),o(70500,35,True),o(90000000,32)])
case('relay_additional_mass_only',v=1,ins=[i(k=0)],outs=[o(1,s=1000,cov=True)],extra=33)
case('fee_clamp',extra=MAX//100)
assert any(x['result']['standard']!=x['result']['storage'] and x['result']['storage']>2**53 for x in cases)
assert any(x['result']['storage']!=x['result']['approx'] for x in cases)
def b(x):return str(x).lower()
def num(x):return f'{x}u64'
text='''namespace kaspa.wallet_mass_estimate
struct Case{name:str,version:u16,ins:Vec<Input>,outs:Vec<Output>,payload:u64,minsig:u16,extra:u64,expected:[u64;13],dust:Vec<bool>}
fn cases()->Vec<Case>{[
'''
for c in cases:
 r=c['result'];vals=[r['filled'],r['padding'],*r['full'],*r['incremental'],r['storage'],r['approx'],r['standard'],r['relay'],r['fee']]
 ins=['Input{'+f'witness_bytes:{x["witness"]}u64,commitment:.'+('Sigops' if c['version']==0 else 'Budget')+f'({x["commit"]}),amount:{x["amount"]}u64,prior_script_bytes:{x["script"]}u64,covenant:{b(x["cov"])}'+'}' for x in c['inputs']]
 outs=['Output{'+f'value:{x["value"]}u64,script_bytes:{x["script"]}u64,covenant:{b(x["cov"])}'+'}' for x in c['outputs']]
 text+='Case{'+f'name:"{c["name"]}",version:{c["version"]},ins:['+','.join(ins)+'],outs:['+','.join(outs)+f'],payload:{c["payload"]}u64,minsig:{c["minsig"]},extra:{c["extra"]}u64,expected:['+','.join(map(num,vals))+'],dust:['+','.join(map(b,r['dust']))+']},\n'
text+=']}\n'
for f,s in [('oracle.json',json.dumps({'current_profile':{'compute_per_byte':1,'spk_per_byte':10,'storage_param':C,'compute_limit':500000,'storage_limit':500000,'transient_limit':1000000},'cases':cases},indent=2,sort_keys=True)+'\n'),('vectors.blood',text)]:
 p=H/f
 if '--check' in sys.argv:assert p.read_text()==s
 else:p.write_text(s)
print('versioned wallet mass cases',len(cases))
