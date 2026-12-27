#!/usr/bin/env python3
"""Verify exact baseline source ledgers and prepare an overlay plan in memory, no builds/writes."""
from pathlib import Path
import hashlib,sys,json
H=Path(__file__).resolve().parent
JOIN,PKG,COLD,COLDPKG=map(Path,sys.argv[1:])
h=lambda s:hashlib.sha256(s).hexdigest()
checks={}
for root,p,expected in ((JOIN,PKG/'FINAL-STAGE-SHA256.txt','28ad652d4b12b67d2d9cac63c809e1669c05407b10c28418c1ea6495825a1f7b'),(COLD,COLDPKG/'STAGED-SHA256.txt',None)):
 data=p.read_bytes();assert expected is None or h(data)==expected
 count=0
 for l in data.decode().splitlines():
  z,f=l.split('  ');assert h((root/f).read_bytes())==z,f;count+=1
 checks[root.name]=count
p=JOIN/'complete/package.blood';s=p.read_text();assert h(s.encode())=='65aafdcc36bdb88646bded48144f7486f2803751ceba1962be1e19c6252627f2'
needle='Dep{name:"kaspa_archive_complete_ibd"}]}';assert s.count(needle)==1
n=s.replace(needle,'Dep{name:"kaspa_archive_complete_ibd"},Dep{name:"kaspa_header_parser"},Dep{name:"kaspa_public_pow_validation"}]}')
p=H/'full_header_gd_preview.blood';q=p.read_text()
assert '\nnamespace kaspa.archive_complete\n'in q and 'header211_record_preview(j:JoinedHeader211)'in q
assert not any(v in q for v in ['kaspa.persist.Row{','append_commit','std.sys.Fs','StatusHeaderOnly','create_pair'])
z=(H/'candidate_snapshot.blood').read_text()
assert not any(v in z for v in ['kaspa.persist.Row{','append_commit','write_durable','StatusHeaderOnly','create_pair'])
assert 'pub struct CoherentCandidateSnapshot{'in z and 'priv report:ParentScopeRead' in z
assert h((JOIN/'header/header.blood').read_bytes())==h((COLD/'header-parser/header.blood').read_bytes())
print(json.dumps(dict(validated_prior_stage_file_counts=checks,coordinator={'complete/package.blood':h(n.encode()),'complete/full_header_gd_preview.blood':h(q.encode())},storage_owner={'app/candidate_snapshot.blood':h(z.encode())},source_only=True,compiled=False,same_process_combined_stage=False,namespaces_need_explicit_fixture_aliasing=True),sort_keys=True,indent=2))
