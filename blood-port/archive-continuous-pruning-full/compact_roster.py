"""Deterministic exact private dispatch chunking of original fixed roster.

Only transforms lookup control structure; every literal row/hash and
selected/child/merge condition copied unchanged and exact order checked.
"""
from pathlib import Path
import re,sys
H=Path(__file__).resolve().parent
s=(H/'archive_roster.blood').read_text()
hr=re.findall(r'^ if row==(\d+)\{return \.Some\(\[[0-9,]+\]\)\}$',s,re.M)
mr=re.findall(r'^ if selected==(\d+)&&child==(\d+)\{return \.Some\(\[[0-9,]*\]\)\}$',s,re.M)
assert list(map(int,hr))==list(range(316,5001))
assert [int(x[1])for x in mr]==list(range(321,5001))
h_lines=[x for x in s.splitlines()if x.startswith(' if row==')]
m_lines=[x for x in s.splitlines()if x.startswith(' if selected==')]
assert len(hr)==len(h_lines) and len(mr)==len(m_lines)
out=['namespace kaspa.fullarchive_transactions']
for label,lines,start,ret,param,arg in [
 ('hash',h_lines,316,'[u8;32]','row:u64','row'),
 ('merges',m_lines,321,'Vec<u64>','selected:u64,child:u64','selected,child')]:
 chunks=[];key='row'if label=='hash'else'child'
 for j in range(0,len(lines),64):
  name=f'{label}_chunk{j//64}'
  rows=lines[j:j+64]
  out += [f'priv fn {name}({param})->Option<{ret}>{{',*rows,' .None','}']
  chunks.append((name,start+j+len(rows)-1))
 fn='expected_hash'if label=='hash'else'expected_merges'
 out += [f'priv fn {fn}(c:Corpus,{param})->Option<{ret}>{{',' if c!=Corpus.Custom450{return .None}']
 for name,last in chunks:out.append(f' if {key}<={last}{{return {name}({arg})}}')
 out+=[' .None','}']
text='\n'.join(out)+'\n'
# Full original literal clauses survive exactly, no substituted expected data.
assert [x for x in text.splitlines()if x.startswith(' if row==')]==h_lines
assert [x for x in text.splitlines()if x.startswith(' if selected==')]==m_lines
dest=Path(sys.argv[1])
if dest.exists():assert dest.read_text()==text,'refuse overwrite'
else:dest.write_text(text)
