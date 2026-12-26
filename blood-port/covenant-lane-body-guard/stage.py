"""Reuse exact verified typed identity and original-body guard source. Only
raw conversion changes, plus separately explicit read-only context review."""
from pathlib import Path
import runpy,sys,hashlib,shutil,re
H=Path(__file__).resolve().parent;B=H.parent
def read(p,h):
 raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==h,p;return raw.decode()
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(d):
 d=Path(d)
 assert hashlib.sha256((B/'user-lane-script-context/STAGED-SHA256.txt').read_bytes()).hexdigest()=='bd972de7cf2f8ebfd0ad70820ed113719d310dd153423a6693426f3b9cef7e7c'
 runpy.run_path(str(B/'user-lane-script-context/stage.py'),run_name='prior_lane')['stage'](d)
 for l in (B/'user-lane-script-context/STAGED-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
 for folder,src,files in [('codec','transaction-codec','package tx blake2 blake3'),('merkle','core-workspace/merkle','package branch tree')]:
  p=d/folder;p.mkdir()
  for f in files.split():shutil.copyfile(B/src/(f+'.blood'),p/(f+'.blood'))
 p=d/'typedhash';p.mkdir()
 s=read(B/'contextual-transaction-acceptance/acceptance.blood','8117f76159dedfb2ea928b250c6e496c2e8f79c1130aa9d7009e80836b4a8b28')
 typ=s[s.index('pub struct Identity '):s.index('@derive(Copy)\npub enum Error')]
 body=s[s.index('priv fn a32('):s.index('priv fn gate(')]
 (p/'identity.blood').write_text('namespace kaspa.tx_acceptance\npub const MAX_CANONICAL_BYTES:u64=1048576\n'+typ+body)
 (p/'package.blood').write_text('Package{name:"kaspa_body_typed_identity",src:".",caps:[],deps:[Dep{name:"kaspa_transaction_validation"},Dep{name:"blood_kaspa_tx_hash_lab"}]}\n')
 out=d/'guard';out.mkdir()
 for f in ('package.blood','typed-parse.blood','review.blood','tests.blood','vectors.blood'):shutil.copyfile(H/f,out/f)
 old=read(B/'core-workspace/body/parse.blood','89fdf2092b964dd90cbde4bc461f1ba27ad14a151fc15251747a09422c995f18')
 cur=old[old.index('@derive(Copy) struct Cursor'):old.index('pub fn parse_full(')]
 (out/'cursor.blood').write_text('namespace kaspa.covenant_lane_body\n'+cur)
 s=read(B/'block-body-validation/body_isolation.blood','2fd647279aa5bd6a57407e3cc6036756b1b38d9885123fc9f10d2b80f18b22fc')
 s=one(s,'namespace kaspa.block_body_validation','namespace kaspa.covenant_lane_body')
 s=s[:s.index('fn as_validation(')]+s[s.index('fn coinbase('):]
 a=s.index('        let .Some(parsed)=kaspa.body.parse_full(raw)')
 b=s.index('\n    }\n    let .Some(root)=',a)
 s=s[:a]+'''        let .Some(tx)=parse_full_typed(raw) else { return .MalformedOrUnsupported }
        let .Some(roundtrip)=kaspa.tx_acceptance.canonical_preimage(tx,true) else { return .MalformedOrUnsupported }
        if roundtrip!=raw { return .MalformedOrUnsupported }
        if tx.inputs.len()>4096-total_inputs { return .MalformedOrUnsupported }
        total_inputs+=tx.inputs.len()
        let .Some(identity)=kaspa.tx_acceptance.identity(tx) else { return .MalformedOrUnsupported }
        for b in identity.full_hash { leaves.push(b) }
        txs.push(Prepared {id:identity.id,tx:move tx})
'''+s[b:]
 # Helpers encapsulated, public validate_body/default_limits unchanged.
 s=re.sub(r'(?m)^fn ', 'priv fn ', s)
 (out/'body_guard.blood').write_text(s)
 w=d/'workspace.blood';w.write_text(one(w.read_text(),'members:[','members:["guard","typedhash","codec","merkle",'))
if __name__=='__main__':stage(Path(sys.argv[1]))
