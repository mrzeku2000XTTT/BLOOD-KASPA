from pathlib import Path
import json,argparse
H=Path(__file__).resolve().parent;v=lambda a:'['+','.join(map(str,a))+']';h=lambda a:v(bytes.fromhex(a));v2=lambda a:'['+','.join(v(x)for x in a)+']';G=['PostPowOnly','BlueScore','BlueWork','TimeTooOld','MergeSize','BoundedRed','IndirectParents'];opt=lambda x:'.None'if x==65534 else '.Some('+str(x)+')'
def emit(write=False):
 f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));s=['namespace kaspa.archive_virtual_selection',f'priv fn fixed_proof_pin()->Vec<u8>{{{h(f["proof_wire_sha256"])}}}',f'priv fn ordered_levels_pin()->Vec<u8>{{{h(r["levels_sha256"])}}}','priv struct PostCase{row:u64,cut:u64,old:u64,point:u64,mode:u64,gate:PostGate,timestamp:u64,pmt:u64,window:bool,mr:Option<u64>,fin:Option<u64>,samples:Vec<u64>,expected:Vec<Vec<u64>>,claimed:Vec<Vec<u64>>}','priv fn post_cases()->Vec<PostCase>{[']
 for x in r['cases']:s.append(f'PostCase{{row:{x["row"]},cut:{x["cutoff"]},old:{x["old"]},point:{x["point"]},mode:{x["mode"]},gate:.{G[x["gate"]]},timestamp:{x["timestamp"]},pmt:{x["pmt"]},window:{str(x["window_set"]).lower()},mr:{opt(x["merge_root"])},fin:{opt(x["finality"])},samples:{v(x["samples"])},expected:{v2(x["expected"])},claimed:{v2(x["claimed"])}}},')
 s+= [']}'];t='\n'.join(s)+'\n';p=H/'vectors.blood';p.write_text(t)if write else None
 if not write:assert p.read_text()==t
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');emit(p.parse_args().write)
