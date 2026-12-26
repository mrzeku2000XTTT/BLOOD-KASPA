from pathlib import Path
import argparse,json
H=Path(__file__).resolve().parent
v=lambda x:'['+','.join(map(str,x))+']'
def emit(write):
 f=json.load(open(H/'FIXTURES.json'));ref=json.load(open(H/'RUST-REFERENCE.json'));b=lambda x:str(bool(x)).lower();s=['namespace kaspa.archive_virtual_selection','priv fn body_wire_pin()->Vec<u8>{'+v(bytes.fromhex(f['body_wire_sha256']))+'}','priv fn body_wire_size()->u64{'+str(f['body_wire_bytes'])+'}','priv struct BodyCase{row:u64,mode:u64,missing:Vec<u64>,pending:u64,merkle:bool,coinbase:bool,locks:u64,invalid:bool,commit:bool,forward:bool,compute:u64,transient:u64,storage:u64}','priv fn body_cases()->Vec<BodyCase>{[']
 for x,r in zip(f['body_cases'],ref['cases']):
  assert x['row']==r['row'] and x['mode']==r['gate']
  s.append(f'BodyCase{{row:{x["row"]},mode:{x["mode"]},missing:{v(x["missing"])},pending:{x["pending"]},merkle:{b(r["merkle_called"])},coinbase:{b(r["coinbase_called"])},locks:{r["locks_checked"]},invalid:{b(r["would_invalid"])},commit:{b(r["would_commit"])},forward:{b(r["would_forward"])},compute:{r["compute"]},transient:{r["transient"]},storage:{r["storage"]}}},')
 s+= [']}','priv struct StateCase{row:u64,selected:u64,merges:Vec<u64>,root:Vec<u8>,sequence:Vec<u8>,count:u64,accepted:u64,declined:u64,own:u64,fees:u64,masses:[u64;3],reward_values:Vec<u64>}','priv fn state_cases()->Vec<StateCase>{[']
 for x in f['narrow']:s.append('StateCase{'+','.join(f'{k}:{x[k]}'for k in ('row','selected','count','accepted','declined','own','fees'))+f',merges:{v(x["merges"])},root:{v(bytes.fromhex(x["root"]))},sequence:{v(bytes.fromhex(x["sequence"]))},masses:{v(x["masses"])},reward_values:{v(x["reward_values"])}'+'},')
 s+= [']}'];p=H/'vectors.blood';t='\n'.join(s)+'\n';p.write_text(t)if write else None
 if not write:assert p.read_text()==t
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');emit(p.parse_args().write)
