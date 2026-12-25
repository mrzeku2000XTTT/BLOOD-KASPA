#!/usr/bin/env python3
"""Source-only next overlay after exact frozen q26, in isolated staging."""
import argparse,hashlib,re,shutil
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(p,s):
 a=p.read_bytes();assert sha(a)==s,(p,sha(a));return a.decode()
def one(w,file,package):
 a=[p.parent for p in w.glob('*/package.blood')if(p.parent/file).is_file()and re.search(r'Package\s*\{\s*name\s*:\s*"'+package+'"',p.read_text())]
 assert len(a)==1,a;return a[0]
def overlay(w):
 q=one(w,'qualification.blood','kaspa_historical_consensus_qualification');v=one(w,'archive.blood','kaspa_virtual_diff_archive');h=one(w,'archive_roster.blood','kaspa_historical_indexed_state_replay')
 exact(q/'qualification.blood','8122b59b214af9b72b05d6551b5e95db813ffe740413e3b1201f79d6fc9ecb96')
 exact(q/'reorg.blood','3e8edf2a2b6fd321c178c6c33bdda96652f397cce1763eb8fc490ebee48eb0d0')
 p=v/'archive.blood';s=exact(p,'3a54f65c77ae51d9209930a66fd7a3c8c00d42e88d67cbb075f30e387c9301eb')
 a='pub struct ArchiveReceipt{priv summary:ArchiveSummary}';b='pub struct ArchiveReceipt{priv summary:ArchiveSummary,priv old_forward:kaspa.utxostate.Diff,priv new_forward:kaspa.utxostate.Diff}\npub fn archive_forward_diffs(r:ArchiveReceipt)->(kaspa.utxostate.Diff,kaspa.utxostate.Diff){(r.old_forward.clone(),r.new_forward.clone())}'
 assert s.count(a)==1;s=s.replace(a,b)
 a='chain_change_required_despite_empty_net:true,write_allowed:false}})';b='chain_change_required_despite_empty_net:true,write_allowed:false},old_forward:move od,new_forward:move nd})'
 assert s.count(a)==1;s=s.replace(a,b);p.write_text(s)
 p=h/'archive_roster.blood';s=exact(p,'a9d8abc82e0f8bb2eedfb2863bb96ac2b812981300f834f5bccdf0a4873e29fd')
 ids=['2e25bd38962c8289e6c042a4c6e6e780d4a772924d5cff6edae3d32e7abdbb93','687eb91538baf6f346fca2bda4c4178100c58be60a420f2f2909bc3af524401b','c490e1883e118a260ba4f9a761f6c237156d574199373125315837010d489eb8']
 a='    if row==691{return .Some(';assert s.count(a)==1
 s=s.replace(a,''.join('    if row=='+str(i)+'{return .Some(['+','.join(map(str,bytes.fromhex(h)))+'])}\n'for i,h in zip(range(693,696),ids))+a)
 a='    if c==Corpus.Custom450&&selected==688&&child==691{return .Some([690,687,689])}';assert s.count(a)==1
 s=s.replace(a,'    if c==Corpus.Custom450&&selected==691&&child==695{return .Some([693,694,692])}\n'+a);p.write_text(s)
 p=q/'package.blood';s=p.read_text();assert 'Dep{name:"kaspa_utxo_commitment"}'not in s and s.endswith(']}');p.write_text(s[:-2]+',Dep{name:"kaspa_utxo_commitment"}]}')
 assert not(q/'nonzero.blood').exists();shutil.copyfile(H/'nonzero.blood',q/'nonzero.blood')
 print('exact source-only archived roster expansion',sha((h/'archive_roster.blood').read_bytes()),'retained original private forward diffs',sha((v/'archive.blood').read_bytes()),'nonzero wrapper',sha((q/'nonzero.blood').read_bytes()))
 return q
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('workspace',type=Path);a=p.parse_args();overlay(a.workspace)
