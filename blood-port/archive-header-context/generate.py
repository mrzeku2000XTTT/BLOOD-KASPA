"""Independent numeric integer/time oracle over previous independent ancestry receipt."""
from pathlib import Path
import argparse,hashlib,json,gzip,copy
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
PREV=HERE.parent/'archive-ancestry-authority/source-receipt.json'
OLD=json.loads(PREV.read_text())
POW_PREV=HERE.parent/'genesis-coinbase-archive-extended/source-receipt.json'
POW_ROWS=json.loads(POW_PREV.read_text())['frames']
PIN=OLD['pin']
def le(v,n=8):return v.to_bytes(n,'little')
def hb(h,override=False):
 data=le(h['version'],2)+le(len(h['parentsByLevel']))
 for lev in h['parentsByLevel']:data+=le(len(lev))+b''.join(bytes.fromhex(x) for x in lev)
 data+=b''.join(bytes.fromhex(h[k]) for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])
 data+=le(0 if override else h['timestamp'])+le(h['bits'],4)+le(0 if override else h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 work=bytes.fromhex(h['blueWork']).lstrip(b'\0');return data+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
def hash_header(h):return hashlib.blake2b(hb(h),key=b'BlockHash',digest_size=32).digest()
def make_pin(rows,code):
 data=b'KBARCH01'+bytes([code])+le(len(rows))
 for h in rows:
  raw=hb(h);data+=bytes.fromhex(h['hash'])+le(len(raw))+raw
 return hashlib.sha256(data).digest()
def arr(a):return '['+','.join(map(str,a))+']'
def lit(b):return 'b"'+b.hex()+'"'
def profile(code):return '.CustomPruning' if code==1 else '.GoReference'
def decode(bits):
 e,m=bits>>24,bits&0xffffff
 v=(m>>(-8*(e-3))) if e<=3 else (m<<(8*(e-3)))%(1<<256)
 assert 0<v<1<<255 and m<=0x7fffff
 return v
def compact(v):
 assert 0<v<1<<255
 e=(v.bit_length()+7)//8
 m=v<<(8*(3-e)) if e<=3 else v>>(8*(e-3))
 if m&0x800000:m>>=8;e+=1
 return (e<<24)|m
def expected_numeric(rows,ances,code):
 minimum=16 if code==1 else 150
 result=[]
 for i,(h,a) in enumerate(zip(rows,ances)):
  assert hash_header(h).hex()==h['hash']==a['id']
  sp=a['sp'] if i else len(rows); parent=rows[sp] if i else h
  dw=a['dw'];pm=a['mw'];fallback=len(dw)<minimum
  if fallback:
   expected=parent['bits'];removed=65535;meas=exp=0;avg=weighted=b''
  else:
   sd=sorted(dw,key=lambda j:(rows[j]['timestamp'],int(rows[j]['blueWork'],16),bytes.fromhex(rows[j]['hash'])))
   removed=sd[0];n=len(sd)-1
   average=sum(decode(rows[j]['bits']) for j in sd[1:])//n
   meas=max(1,rows[sd[-1]]['timestamp']-rows[removed]['timestamp']);exp=2000*n
   adj=min((average*meas)//exp,(1<<255)-1)
   expected=compact(adj);avg=average.to_bytes(32,'big');weighted=adj.to_bytes(32,'big')
  if pm:
   timestamps=sorted(rows[j]['timestamp'] for j in pm);width=min(11,len(timestamps));end=(len(timestamps)+width+1)//2
   pmt=(sum(timestamps[end-width:end])+width//2)//width
  else:pmt=parent['timestamp']
  assert h['bits']==expected,(i,h['bits'],expected)
  if i:assert h['timestamp']>pmt,(i,h['timestamp'],pmt)
  result.append(dict(row=i,sp=sp,bits=expected,fallback=fallback,removed=removed,measured=meas,expected_ms=exp,
   average=avg.hex(),target=weighted.hex(),pmt=pmt,daa=h['daaScore'],blue=h['blueScore'],dw=dw,pm=pm,id=h['hash']))
 return result
def numeric_digest(rs):
 out=b''
 for r in rs:
  avg=bytes.fromhex(r['average']);target=bytes.fromhex(r['target'])
  out+=hashlib.sha256(le(r['row'])+le(r['sp'])+le(r['bits'])+bytes([r['fallback']])+le(r['removed'])+le(r['measured'])+le(r['expected_ms'])+le(len(avg))+avg+le(len(target))+target+le(r['pmt'])+le(r['daa'])+le(r['blue'])+le(len(r['dw']))+b''.join(le(x) for x in r['dw'])+le(len(r['pm']))+b''.join(le(x) for x in r['pm'])+bytes.fromhex(r['id'])).digest()
 return hashlib.sha256(out).digest()
COMMON='''namespace kaspa.archive_header_context
fn unhex(s:[u8])->Vec<u8>{
    let v:Vec<u8>=[]
    for j in 0..s.len()/2{
        let a=s[2*j];let b=s[2*j+1]
        let x=if a<=57{a-48}else{a-87}
        let y=if b<=57{b-48}else{b-87}
        v.push((x<<4)|y)
    }
    v
}
fn input_row(id:[u8],raw:[u8])->kaspa.archive_authority.HeaderInput{
    kaspa.archive_authority.HeaderInput{id:unhex(id),preimage:unhex(raw)}
}
fn bytes(a:[u8])->Vec<u8>{let b:Vec<u8>=[];for x in a{b.push(x)};b}
fn append64(mut b:Vec<u8>,x:u64){for j in 0..8{b.push(((x>>(8*j))&255).to_u8())}}
fn append_rows(mut b:Vec<u8>,v:[u64]){append64(mut b,v.len());for j in v{append64(mut b,j)}}
fn report_digest(a:CheckedArchive)->Vec<u8>{
    let out:Vec<u8>=[]
    for j in 0..checked_count(a){
        let .Some(r)=report_at(a,j) else{return []}
        let b:Vec<u8>=[];let t=r.numeric_target
        if r.live_admission_allowed||r.historical_wallclock_verified||!r.pow_skipped_by_archive{return []}
        if j==0{if !(r.status is .GenesisAnchor){return []}}
        else{if !(r.status is .ArchivedSkipPowContextPass){return []}}
        append64(mut b,r.row);append64(mut b,r.selected_parent);append64(mut b,t.bits.to_u64())
        b.push(if t.fallback{1u8}else{0u8})
        append64(mut b,t.removed);append64(mut b,t.measured_ms);append64(mut b,t.expected_ms)
        append64(mut b,t.average_be.len());for x in t.average_be{b.push(x)}
        append64(mut b,t.target_be.len());for x in t.target_be{b.push(x)}
        append64(mut b,r.past_median_time);append64(mut b,r.own_record.daa_score);append64(mut b,r.own_record.blue_score)
        append_rows(mut b,r.difficulty_window);append_rows(mut b,r.median_window)
        for x in r.header_id{b.push(x)}
        for x in std.crypto.sha256(b){out.push(x)}
    }
    bytes(std.crypto.sha256(out))
}
'''
def fixture_fn(name,rows):
 return f'fn {name}()->Vec<kaspa.archive_authority.HeaderInput>{{\n    let f:Vec<kaspa.archive_authority.HeaderInput>=[]\n'+''.join(f'    f.push(input_row({lit(bytes.fromhex(h["hash"]))},{lit(hb(h))}))\n' for h in rows)+'    f\n}\n'
def fixture_test(name,rows,code,result,pow_row=None):
 c=max(h['timestamp'] for h in rows)
 pin=make_pin(rows,code);i=len(rows)-1;r=result[-1]
 extra=''
 if pow_row is not None:
  pe=POW_ROWS[pow_row-1];h=rows[pow_row]
  assert pe['id']==h['hash']
  pre=hashlib.blake2b(hb(h,True),digest_size=32,key=b'BlockHash').digest()
  extra=f'''
    let .Ok(proof)=fixed_proof(a,f[{pow_row}]) else{{assert false;return}}
    assert proof.row=={pow_row} && proof.header_id==f[{pow_row}].id
    assert proof.pow_le=={arr(bytes.fromhex(pe['evaluated_pow_le']))}
    assert proof.pre_pow=={arr(pre)} && proof.block_level=={pe['block_level']}
    assert !proof.meets_declared_target && !proof.live_admission_allowed
'''
 return f'''test "{name} canonical archive DAA PMT and header-context transcript" {{
    let f={name}()
    let expected:Vec<u8>={arr(pin)}
    let .Ok(a)=open_checked_archive({profile(code)},f,expected,{c}) else{{assert false;return}}
    assert checked_count(a)=={len(rows)} && committed_pin(a)==expected
    assert report_digest(a)=={arr(numeric_digest(result))}
    let .Ok(r)=report_for(a,f[{i}]) else{{assert false;return}}
    assert r.numeric_target.bits=={r['bits']} && r.past_median_time=={r['pmt']}
    assert r.replay_clock_ms=={c} && r.selected_parent=={r['sp']}
    assert report_at(a,{len(rows)}) is .None
    assert r.pow_skipped_by_archive && !r.live_admission_allowed && !r.historical_wallclock_verified{extra}
}}
'''
vm=[COMMON];native=['namespace kaspa.archive_header_context\n'];receipt={}
for name,sizes,code in [('custom',(36,221),1),('goref1060',(12,266),2),('goref5000',(12,512),2)]:
 auth=OLD['fixtures'][name+'_full'];source=ROOT/auth['source'];assert hashlib.sha256(source.read_bytes()).hexdigest()==auth['source_sha256']
 with gzip.open(source,'rt') as z:
  conf=json.loads(next(z));rows=[json.loads(next(z))['header'] for _ in range(sizes[1])]
 assert conf['skip_proof_of_work'] and conf['crescendo_activation']==0
 assert conf['min_difficulty_window_size']==(16 if code==1 else 150)
 assert all(h['pruningPoint']==rows[0]['hash'] for h in rows[1:])
 assert make_pin(rows,code).hex()==auth['pin']
 for lane,suffix,size in [(vm,'small',sizes[0]),(native,'full',sizes[1])]:
  fn=name+'_'+suffix;rs=rows[:size];res=expected_numeric(rs,auth['results'][:size],code)
  lane.append(fixture_fn(fn,rs))
  # Separate single fixed proof diagnostic: expected numerical witness from
  # prior independently generated immutable oracle, no nonce search.
  lane.append(fixture_test(fn,rs,code,res,34 if name=='custom' and suffix=='small' else 212 if name=='custom' and suffix=='full' else None))
  receipt[fn]=dict(source=auth['source'],source_sha256=auth['source_sha256'],profile=code,pin=make_pin(rs,code).hex(),rows=size,
      transcript=numeric_digest(res).hex(),retarget=sum(not r['fallback'] for r in res),numeric=res)
  print(fn,size,'nonfallback',receipt[fn]['retarget'],'last bits',res[-1]['bits'],'pmt',res[-1]['pmt'])
 if name=='custom':base=rows[:11];retarget=rows[:35];rt_ances=auth['results'][:35]
vm.append(fixture_fn('negative_base',base))
# Original tip row10 fallback; changing own declared bits preserves its
# current GHOSTDAG cumulative work and DAA (its own target affects descendants).
base_num=expected_numeric(base,OLD['fixtures']['custom_full']['results'][:11],1)
cases=[
 ('false_fallback_bits','bits',base[-1]['bits']-1,f'UnexpectedDifficulty(10,{base[-1]["bits"]},{base[-1]["bits"]-1})'),
 ('false_median_time','timestamp',base_num[-1]['pmt'],f'TimeTooOld(10,{base_num[-1]["pmt"]},{base_num[-1]["pmt"]})'),
 ('wrong_header_version','version',1,'Isolation(10,.Rejected(.WrongBlockVersion(1,2)))'),
 ('future_header','timestamp',max(h['timestamp'] for h in base)+16001,
  f'Isolation(10,.Rejected(.TimeTooFarIntoTheFuture({max(h["timestamp"] for h in base)+16001},{max(h["timestamp"] for h in base)+16000})))')
]
for name,key,val,err in cases:
 h=copy.deepcopy(base[-1]);h[key]=val;h['hash']=hash_header(h).hex();r=base[:-1]+[h]
 vm.append(f'''test "independently recommitted false context {name}" {{
    let f=negative_base();f[10]=input_row({lit(bytes.fromhex(h['hash']))},{lit(hb(h))})
    let pin:Vec<u8>={arr(make_pin(r,1))}
    assert kaspa.archive_authority.open_archive(.CustomPruning,f,pin) is .Ok(_)
    assert open_checked_archive(.CustomPruning,f,pin,{max(h['timestamp'] for h in base)}) is .Err(.{err})
}}
''')
# Actual nonfallback row34: independently recommit parent fallback bits
# despite the actual window requiring a changed target.
rv=expected_numeric(retarget,rt_ances,1);row=34;sp=rt_ances[row]['sp']
assert not rv[row]['fallback'] and retarget[sp]['bits']!=retarget[row]['bits']
h=copy.deepcopy(retarget[-1]);h['bits']=retarget[sp]['bits'];h['hash']=hash_header(h).hex()
r=retarget[:-1]+[h]
vm.append(fixture_fn('retarget_prefix',retarget))
vm.append(f'''test "actual retarget transition cannot be replaced by inherited fallback" {{
    let f=retarget_prefix();f[34]=input_row({lit(bytes.fromhex(h['hash']))},{lit(hb(h))})
    let pin:Vec<u8>={arr(make_pin(r,1))}
    assert open_checked_archive(.CustomPruning,f,pin,{max(h['timestamp'] for h in retarget)}) is .Err(.UnexpectedDifficulty(34,{rv[row]['bits']},{h['bits']}))
}}
''')
sources=['consensus/src/pipeline/header_processor/pre_ghostdag_validation.rs','consensus/src/pipeline/header_processor/pre_pow_validation.rs',
         'consensus/src/pipeline/header_processor/post_pow_validation.rs','consensus/src/processes/difficulty.rs','consensus/src/processes/past_median_time.rs']
copies={**{f+'.blood':'archive-ancestry-authority/'+f+'.blood' for f in ['authority','coloring','header','parse','hash','work']},
        'windows.blood':'archive-context-windows/windows.blood','pow.blood':'pow-validation/pow.blood',
        'target.blood':'pow-validation/target.blood','isolation.blood':'block-validation/isolation.blood'}
for f,s in copies.items():assert (HERE/f).read_bytes()==(HERE.parent/s).read_bytes(),(f,s)
r=dict(pin=PIN,prior_ancestry_oracle_sha256=hashlib.sha256(PREV.read_bytes()).hexdigest(),prior_pow_oracle_sha256=hashlib.sha256(POW_PREV.read_bytes()).hexdigest(),
       sources={s:hashlib.sha256((ROOT/s).read_bytes()).hexdigest() for s in sources},
       copies={f:dict(source='blood-port/'+s,sha256=hashlib.sha256((HERE/f).read_bytes()).hexdigest()) for f,s in copies.items()},fixtures=receipt)
out={'oracle_tests.blood':'\n'.join(vm),'native_full_tests.blood':'\n'.join(native),
     'source-receipt.json':json.dumps(r,separators=(',',':'),sort_keys=True)+'\n'}
pa=argparse.ArgumentParser();pa.add_argument('--check',action='store_true');opt=pa.parse_args()
for f,s in out.items():
 if opt.check:assert (HERE/f).read_text()==s,f
 else:(HERE/f).write_text(s)
