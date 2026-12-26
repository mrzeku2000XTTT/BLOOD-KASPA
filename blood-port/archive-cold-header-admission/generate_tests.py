from pathlib import Path
import json,argparse
H=Path(__file__).resolve().parent;v=lambda x:'['+','.join(map(str,x))+']';b=lambda x:str(bool(x)).lower();opt=lambda x:' .None' if x==65535 else f'.Some({x})'
G=['Dependency','KnownInvalid','KnownHeader','KnownBody','Version','Future','NoParents','TooManyParents','OriginParent','InvalidPow','MissingParents','InvalidParent','ParentRelation','MissingReachability','MissingRelativeAnchor','WrongElection','PruningViolation','Daa','Bits','BlueScore','BlueWork','TimeTooOld','MergeSize','BoundedRed','IndirectParents','ArchiveReviewOnly']
def emit(write):
 f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));s=['namespace kaspa.archive_virtual_selection','priv struct ColdCase{row:u64,cut:u64,old:u64,point:u64,strict:bool,own:u64,status:Vec<u64>,pending:u64,body:bool,clock:u64,omit:u64,version:u64,daa:u64,bits:u64,score:u64,gate:AdmissionGate,proof:bool,pow:Option<Vec<u8>>,target:bool,level:Option<u64>,missing:u64,ghost:bool,expected_daa:Option<u64>,expected_bits:Option<u32>,post:bool,invalid:bool,forward:bool,samples:Vec<u64>}','priv fn cold_cases()->Vec<ColdCase>{[']
 for x in r['archive_cases']:
  gate=14 if x['case']==21 else x['gate']
  ds=x['samples'] if x['post_reached'] and x['case']!=21 else []
  pow=".None" if not x["proof_evaluated"] else ".Some("+v(bytes.fromhex(f["archive_case_pow"][x["case"]]))+")"
  s.append('ColdCase{'+','.join(f'{k}:{x[k]}' for k in ('row','cut','old','point','own','pending','clock','omit','version','daa','bits','score','missing'))+f',strict:{b(x["strict"])},status:{v(x["status"])},body:{b(x["body"])},gate:.{G[gate]},proof:{b(x["proof_evaluated"])},pow:{pow},target:{b(x["target_passed"])},level:{opt(x["level"])},ghost:{b(x["ghostdag"] and x["case"]!=21)},expected_daa:{".Some("+str(x["expected_daa"])+")" if x["expected_daa"] and x["case"]!=21 else ".None"},expected_bits:{".Some("+str(x["expected_bits"])+")" if x["expected_bits"] and x["case"]!=21 else ".None"},post:{b(x["post_reached"] and x["case"]!=21)},invalid:{b(x["would_invalid"])},forward:{b(x["body_forward"])},samples:{v(ds)}'+'},')
 s+= [']}','priv fn current_levels_expected()->Vec<u64>{'+v([x['level']for x in r['current_cases']])+'}','priv fn current_count_expected()->Vec<u64>{'+v([x['missing']for x in r['current_cases']])+'}','priv fn current_wire_pin()->Vec<u8>{'+v(bytes.fromhex(f['current_wire_sha256']))+'}','priv fn current_pow_pin()->Vec<u8>{'+v(bytes.fromhex(f['current_pow_transcript_sha256']))+'}']
 t='\n'.join(s)+'\n';p=H/'vectors.blood';p.write_text(t)if write else None
 if not write:assert p.read_text()==t
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');emit(p.parse_args().write)
