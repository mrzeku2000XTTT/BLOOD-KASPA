#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,sys,subprocess,struct,re
H=Path(__file__).resolve().parent;P,R,ARCH,OUT,RC=(Path(x).resolve()for x in sys.argv[1:6]);OUT.mkdir(mode=0o700)
h=lambda b:hashlib.sha256(b).hexdigest()
for f,base in [('RUST-SHA256.txt',R),('HEADER-SHA256.txt',P)]:
 for l in (H/f).read_text().splitlines():
  z,n=l.split('  ');assert h((base/n).read_bytes())==z,n
assert subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
r=(R/'consensus/src/model/stores/headers.rs').read_text();registry=(R/'database/src/registry.rs').read_text()
assert re.search(r'HeadersCompact\s*=\s*9\b',registry);assert 'self.compact_headers_access.read(hash)' in r
assert 'header_with_block_level.header.as_ref().into()' in r
assert 'name = "bincode"\nversion = "1.3.3"' in (R/'Cargo.lock').read_text()
def block(key):
 a=r.index(key);b=r.index('{',a)+1;d=1
 while d:d+=(r[b]=='{')-(r[b]=='}');b+=1
 return r[a:b]
decl=block('pub struct CompactHeaderData {');convert=block('impl From<&Header> for CompactHeaderData {')
assert re.findall(r'pub (\w+): (\w+)',decl)==[('daa_score','u64'),('timestamp','u64'),('bits','u32'),('blue_score','u64')]
src='struct Header { daa_score:u64, timestamp:u64, bits:u32, blue_score:u64 }\n'+decl+'\n'+convert+'\n'+'''
fn main(){use std::io::{self,BufRead};for l in io::stdin().lock().lines(){let l=l.unwrap();let n:Vec<u64>=l.split_ascii_whitespace().map(|x|x.parse().unwrap()).collect();let h=Header{daa_score:n[0],timestamp:n[1],bits:n[2]as u32,blue_score:n[3]};let c:CompactHeaderData=(&h).into();let mut out=Vec::new();out.extend(c.daa_score.to_le_bytes());out.extend(c.timestamp.to_le_bytes());out.extend(c.bits.to_le_bytes());out.extend(c.blue_score.to_le_bytes());for b in out{print!("{:02x}",b)}println!();}}
'''
(OUT/'reference.rs').write_text(src);subprocess.run([RC,'--edition=2024','-C','opt-level=1',OUT/'reference.rs','-o',OUT/'reference'],check=True)
d=ARCH.read_bytes();receipt=json.loads((P/'archive-post-elected-header-context/FIXTURES.json').read_text());assert h(d)==receipt['header_pin']=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
assert d[:8]==b'KBPFAU01' and int.from_bytes(d[8:16],'little')==1200
select=(0,211,320,602,603,604,605,606,607,656,657,658,659);anchors={x['row']:x for x in receipt['actual_rows']};p=16;rows=[];inputs=[]
for i in range(1200):
 id=d[p:p+32];n=int.from_bytes(d[p+32:p+40],'little');raw=d[p+40:p+40+n];p+=40+n
 assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==id
 if i not in select:continue
 q=10
 for _ in range(int.from_bytes(raw[2:10],'little')):q+=8+32*int.from_bytes(raw[q:q+8],'little')
 q+=96;timestamp,bits,_,daa,blue=struct.unpack('<QIQQQ',raw[q:q+36])
 if i in anchors:assert anchors[i]['id']==id.hex() and anchors[i]['timestamp']==timestamp
 physical=struct.pack('<QQIQ',daa,timestamp,bits,blue)
 (OUT/f'row-{i}.pre').write_bytes(raw);inputs.append(f'{daa} {timestamp} {bits} {blue}')
 rows.append(dict(row=i,id=id.hex(),source_sha=h(raw),source_size=len(raw),key=(bytes([9])+id).hex(),value=physical.hex(),value_sha=h(physical),daa=daa,timestamp=timestamp,bits=bits,blue=blue))
assert p==len(d) and len(rows)==len(select)
actual=subprocess.check_output([OUT/'reference'],input='\n'.join(inputs)+'\n',text=True).splitlines();assert actual==[x['value'] for x in rows]
z=dict(archive_sha=h(d),archive_records=1200,source_derived_selected_records=13,original_conversion_executed=True,bincode_library_executed=False,records=rows)
print(json.dumps(z,sort_keys=True,indent=2))
