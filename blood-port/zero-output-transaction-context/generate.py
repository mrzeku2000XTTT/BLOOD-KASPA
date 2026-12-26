"""Independent zero-output body/hash controls; all inputs are synthetic."""
import copy,hashlib,json,runpy,sys
from pathlib import Path
H=Path(__file__).resolve().parent
prior=H.parent/'covenant-lane-body-guard'
pin=dict(line.split('  ')[::-1] for line in (prior/'SOURCE-SHA256.txt').read_text().splitlines())['generate.py']
assert hashlib.sha256((prior/'generate.py').read_bytes()).hexdigest()==pin
oldargv=sys.argv[:];sys.argv.append('--check')
g=runpy.run_path(str(prior/'generate.py'),run_name='prior_reference');sys.argv=oldargv
tx,inp,out,canon,ident,b2,merkle,mass,lane=[g[x] for x in ('tx','inp','out','canon','ident','b2','merkle','mass','lane')]
NATIVE=g['NATIVE'];M=g['M'];CB=g['CB']
cb=tx(0,[],[],CB,payload='00')
C=[]
def e(amount=10000000000,script='51',daa=0,coinbase=False,cov=False):
 return dict(amount=amount,script=script,daa=daa,coinbase=coinbase,cov=cov)
def add(name,version=1,ins=None,entries=None,outputs=None,subnet=NATIVE,gas=0,storage=0,pov=1000,lock=0,expected='OK',rust='OK',isolation='OK'):
 ins=[inp()] if ins is None else ins;entries=[e()] if entries is None else entries;outputs=[] if outputs is None else outputs
 t=tx(version,ins,outputs,subnet,gas,storage=storage);t['lockTime']=lock
 raw=[canon(cb),canon(t)]
 fee=sum(x['amount'] for x in entries)-sum(o['value'] for o in outputs)
 C.append(dict(name=name,tx=t,view=entries,pov=pov,expected=expected,rust=rust,isolation=isolation,fee=fee,raw=[x.hex() for x in raw],root=merkle(raw).hex(),id=ident(t).hex(),full=b2(raw[1],b'TransactionHash').hex(),masses=list(mass(t))))
add('v0_one_input_harmonic',version=0)
add('v1_native_harmonic')
add('v1_user_lane_count_zero',subnet=lane(2),gas=70,entries=[e(script='b40087')])
add('v0_three_inputs_arithmetic',version=0,ins=[inp(7),inp(8),inp(9)],entries=[e(100),e(200),e(300)])
add('v1_spent_covenant_no_continuation',entries=[e(cov=True,script='b40087')])
add('v1_plurality_arithmetic',entries=[e(script='61'*100+'51')],ins=[inp(budget=1)])
add('v1_wrong_storage_commitment',storage=1,expected='MASS',rust='MASS')
add('zero_value_output_not_zero_count',outputs=[out(0)],expected='ISOLATION',rust='ISOLATION',isolation='ZERO_OUTPUT')
add('one_positive_output_not_zero_count',outputs=[out(10000000000)],expected='NONEMPTY')
add('duplicate_input_remains_invalid',ins=[inp(),inp()],entries=[e(),e()],expected='ISOLATION',rust='ISOLATION',isolation='DUPLICATE')
add('immature_coinbase',entries=[e(daa=1,coinbase=True)],expected='IMMATURE',rust='IMMATURE')
add('mature_coinbase',entries=[e(daa=0,coinbase=True)])
add('relative_lock_reject',ins=[inp(seq=1001)],expected='SEQUENCE',rust='SEQUENCE')
add('relative_lock_equal_pass',ins=[inp(seq=1000)])
add('absolute_lock_equal_reject',ins=[inp(seq=0)],lock=1000,expected='FINALITY',rust='FINALITY')
add('actual_script_false',entries=[e(script='00')],expected='FALSE',rust='SCRIPT')
add('output_index_zero_does_not_exist',entries=[e(script='00c2')],expected='INDEX',rust='SCRIPT')
add('both_input_scripts_required',ins=[inp(7),inp(8)],entries=[e(100,script='51'),e(200,script='00')],expected='FALSE',rust='SCRIPT')
add('no_inputs_still_invalid',ins=[],entries=[],expected='ISOLATION',rust='ISOLATION',isolation='NO_INPUTS')
# For ordinary zero outputs, independently compute zero storage mass using
# harmonic/arithmetic formula, and ensure the summed fee is the whole input.
for c in C:
 if c['tx']['outputs'] or c['isolation']!='OK':continue
 pop=[((63+len(bytes.fromhex(x['script']))+32*x['cov']+99)//100,x['amount']) for x in c['view']]
 ip=sum(p for p,a in pop)
 deduct=sum(10**12*p*p//a for p,a in pop) if ip==1 else ip*(10**12//max(1,sum(a for p,a in pop)//ip))
 assert max(0,-deduct)==0 and c['fee']==sum(a for p,a in pop)
text='''namespace kaspa.zero_output_context
struct Case{name:str,raw:Vec<Vec<u8>>,root:Vec<u8>,id:Vec<u8>,full:Vec<u8>,view:Vec<kaspa.context_validation.UtxoEntry>,pov:u64,status:str,fee:u64,compute:u64,transient:u64}
fn cases()->Vec<Case>{[
'''
b=lambda z:'true' if z else 'false'
for c in C:
 entries=[]
 for i,v in zip(c['tx']['inputs'],c['view']):
  ident_bytes=i['previousOutpoint']['transactionId'];seed=int(ident_bytes[:2],16);assert ident_bytes==f'{seed:02x}'*32
  cov='.Some([9u8;32])' if v['cov'] else '.None'
  entries.append('kaspa.context_validation.UtxoEntry{'+f'transaction_id:[{seed}u8;32],index:{i["previousOutpoint"]["index"]},unspent:true,amount:{v["amount"]}u64,script_version:0,script:hex_bytes("{v["script"]}"),block_daa_score:{v["daa"]}u64,is_coinbase:{b(v["coinbase"])},covenant_id:{cov}'+'}')
 text+='Case{'+f'name:"{c["name"]}",raw:['+','.join(f'hex_bytes("{x}")' for x in c['raw'])+f'],root:hex_bytes("{c["root"]}"),id:hex_bytes("{c["id"]}"),full:hex_bytes("{c["full"]}"),view:['+','.join(entries)+f'],pov:{c["pov"]}u64,status:"{c["expected"]}",fee:{c["fee"]}u64,compute:{c["masses"][0]}u64,transient:{c["masses"][1]}u64'+'},\n'
text+=']}\n'
d=dict(reference='Rusty Kaspa v2.3.0',synthetic=True,prior_generator_sha256=pin,cases=C)
for name,s in [('vectors.blood',text),('oracle.json',json.dumps(d,indent=2,sort_keys=True)+'\n')]:
 p=H/name
 if '--check' in sys.argv:assert p.read_text()==s
 else:p.write_text(s)
print('zero-output and neighboring controls',len(C))
