#!/usr/bin/env python3
from pathlib import Path
import json,sys
H=Path(__file__).resolve().parent;cases=json.loads(Path(sys.argv[1]).read_text())['cases']
lines=['namespace kaspa.virtual_record','priv fn dec_hex(s:[u8])->Vec<u8>{let b:Vec<u8>=[];for i in 0..s.len()/2{let a=s[2*i];let c=s[2*i+1];let x=if a<58{a-48}else{a-87};let y=if c<58{c-48}else{c-87};b.push(x*16+y)};move b}']
for i,x in enumerate(cases):
 key='[28u8]' if x['legacy']else'[28u8,1]'
 lines+=['test "exact original source-derived typed row '+x['name']+'"{',f' let b=dec_hex(b"{x["raw"]}");let .Ok(d)=decode({key},b) else{{assert false;return}}',
 f' assert d.diff_offset=={x["diff_offset"]}&&d.diff_bytes=={x["diff_bytes"]}&&d.seq_offset=={x["seq_offset"]}&&d.seq_bytes=={x["seq_bytes"]}&&d.digest_count=={x["digest_count"]}&&d.state.seq==dec_hex(b"{x["seq_commit"]}")',
 f' assert encode_current(d.state)==.Ok(dec_hex(b"{x["projected"]}"))',
 f' let .Ok(round)=decode([28u8,1],dec_hex(b"{x["projected"]}")) else{{assert false;return}};assert round.state.seq==d.state.seq',
 f' assert decode({key},b[0..b.len()-1]) is .Err;let extra=b.clone();extra.push(0);assert decode({key},extra) is .Err(.Trailing)','}']
cur=cases[3];raw=cur['raw'];off=cur['seq_offset']
lines+=['test "current multi digest, duplicate map and value bounds refuse"{',f' let raw=dec_hex(b"{raw}");let .Ok(d)=decode([28u8,1],raw) else{{assert false;return}}',
 f' let invalid:Vec<u8>=[];invalid.push_bytes(raw[0..{off}]);invalid.push_bytes([2u8,0,0,0,0,0,0,0]);invalid.push_bytes(raw[{off+8}..{off+40}]);invalid.push_bytes(Vec.filled(32,1u8));invalid.push_bytes(raw[{off+40}..raw.len()]);assert decode([28u8,1],invalid) is .Err(.Value)',
 ' let corrupt=raw.clone();for i in 0..32{corrupt[290+i]=corrupt[256+i]};assert decode([28u8,1],corrupt) is .Err(.Duplicate)',
 ' let s=d.state.clone();s.ghost.anticone.push(s.ghost.anticone[0].clone());assert encode_current(s) is .Err(.Duplicate)','}']
text='\n'.join(lines)+'\n'
p=H/'vector_tests.blood'
if '--check'in sys.argv:assert p.read_text()==text
else:p.write_text(text)
print('5 full reference rows + strict refusal fixture')
