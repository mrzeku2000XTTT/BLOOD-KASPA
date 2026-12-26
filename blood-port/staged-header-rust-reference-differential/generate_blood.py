"""Project only actual compiled original result vectors into Blood tests."""
from pathlib import Path
import argparse,hashlib,json,sys
H=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def gen(report,write=False):
 frozen=json.load(open(H/'RUST-REFERENCE.json'));r=json.load(open(report))
 def normalized(x):return {k:v for k,v in x.items()if k!='original_binary_sha256'}
 assert normalized(r)==normalized(frozen),'original result changed'
 assert r['deterministic_original_repeat'] and not r['actual_status'] and not r['actual_staging_commit'] and not r['current_admission']
 assert r['result_sha256']=='c5bb04094635f051f60b5a64658c430ab494fc984987481e5e7389dc420895a7' and r['sample_digest']=='f8e2fb8e2e322199db3225ec75a18165207810facb0066334791d6539e0370b8'
 hx=lambda s:str(list(bytes.fromhex(s)));lo=lambda x:str(x).lower()
 out=['namespace kaspa.archive_staged_headers','priv struct RefCase{high:u64,partial:bool,tip:u64,sink:u64,cutoff:u64,local:u64,proof:u64,history:Vec<u64>,staged_time:u64,local_time:u64,result:Gate,original:Gate}','priv fn reference_cases()->Vec<RefCase>{[']
 for x in r['cases']:
  out.append(f"RefCase{{high:{x['high']},partial:{lo(x['partial'])},tip:{x['header_tip']},sink:{x['sink']},cutoff:{x['cutoff']},local:{x['local_hst']},proof:{x['proof']},history:{x['history']},staged_time:{x['staged_timestamp']},local_time:{x['local_timestamp']},result:.{x['blood_boundary']},original:.{x['result']}}},")
 out.append(']}');out.append('priv fn reference_samples()->Vec<u8>{'+hx(r['sample_digest'])+'}')
 out.append('priv struct RefAnti{high:u64,n:u64,digest:Vec<u8>,refused:bool,returned:Vec<u64>}');out.append('priv fn reference_anti()->Vec<RefAnti>{[')
 for x in r['antipast']:out.append(f"RefAnti{{high:{x['high']},n:{x['complete_count']},digest:{hx(x['complete_digest'])},refused:{lo(x['bounded_refused'])},returned:{x['returned_if_bounded']}}},")
 out.append(']}');out.append('priv struct RefLedger{high:u64,tip:u64,changes:u64,ordinary:u64,overlap:u64,digest:Vec<u8>}');out.append('priv fn reference_ledgers()->Vec<RefLedger>{[')
 for x in r['model']:out.append(f"RefLedger{{high:{x['high']},tip:{x['header_tip']},changes:{x['tip_changes']},ordinary:{x['ordinary']},overlap:{x['overlap']},digest:{hx(x['ledger_sha256'])}}},")
 out.append(']}');out.append('priv fn reference_times()->Vec<(u64,u64,bool)>{[')
 for x in r['timestamp_controls']:out.append(f"({x['current']}u64,{x['staged']}u64,{lo(x['ok'])}),")
 out.append(']}');z='\n'.join(out)+'\n';f=H/'reference_vectors.blood'
 if write:f.write_text(z)
 else:assert f.read_text()==z
 print('exact original Rust vector digest',sha(z.encode()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--report',type=Path,required=True);a.add_argument('--write',action='store_true');x=a.parse_args();gen(x.report,x.write)
