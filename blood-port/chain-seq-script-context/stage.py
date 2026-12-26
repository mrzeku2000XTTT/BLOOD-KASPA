"""Exact source overlay, not a new unaudited copy of the prior interpreter."""
from pathlib import Path
import hashlib,shutil,re,sys
HERE=Path(__file__).resolve().parent
B=HERE.parent
P=B/'general-script-execution'
A=B/'archive-pruning-finality-authority'
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def read_pinned(p,h):
 x=p.read_bytes();assert hashlib.sha256(x).hexdigest()==h,p;return x.decode()
def stage(dest,full=False):
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=True);assert not list(dest.iterdir())
 maps={'cov':('covenant-context','package covenant'),'v1':('script-v1-context','package v1_context'),'context':('transaction-context-validation','package contextual'),'isolation':('transaction-validation','package validation'),'mass':('storage-mass','package mass'),'digest':('script-crypto','package hash_ops sighash'),'verification':('signature-verification','package verify'),'sigcontext':('script-signature-context','package context'),'script':('script-validation','package script'),'authority':('archive-pruning-finality-authority','package authority header parse hash work source')}
 for folder,(src,files) in maps.items():
  d=dest/folder;d.mkdir()
  for f in files.split():shutil.copyfile(B/src/(f+'.blood'),d/(f+'.blood'))
 out=dest/'exec';out.mkdir()
 for f in ('accessor.blood','package.blood','tests.blood','vectors.blood'):shutil.copyfile(HERE/f,out/f)
 s=read_pinned(P/'general.blood','46604bdb2d86a38a4868a7de4497eae3d9aaad603ff2de35d1309c0731a6e9cf')
 s=one(s,'namespace kaspa.general_script','namespace kaspa.chain_seq_script')
 s=one(s,'ChainAccessorUnavailable,ZkUnsupported','ChainAccessorUnavailable,Chain(kaspa.archive_seq_accessor.Error),ZkUnsupported')
 s=one(s,'operations:u64,sigops:u64\n}', 'operations:u64,sigops:u64,archive:Option<kaspa.archive_seq_accessor.Accessor>\n}')
 s=one(s,'c==0xcd||c==0xce||c==0xd7','c==0xcd||c==0xce||c==0xd4||c==0xd7')
 s=one(s,'    if c==0xd4{return .Err(.ChainAccessorUnavailable)}\n','')
 s=one(s,'    if !active(s) {return .Ok(0)}\n','''    if !active(s) {return .Ok(0)}
    if c==0xd4{
        if s.archive is .None{return .Err(.ChainAccessorUnavailable)}
        if s.stack.len()==0{return .Err(.InvalidStackOperation(1,0))}
        let h=pop(mut s.stack)?
        let .Some(a)=s.archive else{return .Err(.ChainAccessorUnavailable)}
        let r=kaspa.archive_seq_accessor.lookup(a,h)
        if r is .Err(e){return .Err(.Chain(e))}
        let .Ok(root)=move r else{return .Err(.LabLimit)}
        s.stack.push(move root)
        return .Ok(32)
    }
''')
 s=one(s,'fn new_state(limit:u64)->State {State{stack:[],alt:[],cond:[],used:0,limit:limit,operations:0,sigops:0}}','fn new_state(limit:u64,archive:Option<kaspa.archive_seq_accessor.Accessor>)->State {State{stack:[],alt:[],cond:[],used:0,limit:limit,operations:0,sigops:0,archive:archive.clone()}}')
 s=one(s,'c:kaspa.covenant.Context,input:u64)->Result<Execution,Error>{','c:kaspa.covenant.Context,input:u64,archive:Option<kaspa.archive_seq_accessor.Accessor>)->Result<Execution,Error>{')
 s=one(s,'let s=new_state(allowance)','let s=new_state(allowance,archive)')
 s=one(s,'run_checked(tx,view,ctx,c,input)\n}', 'run_checked(tx,view,ctx,c,input,.None)\n}')
 s=one(s,'results.push(run_checked(tx,view,ctx,c,input)?)','results.push(run_checked(tx,view,ctx,c,input,.None)?)')
 s=re.sub(r'(?m)^fn ', 'priv fn ', s)
 s+='''

// The archive header accessor is independent of caller-supplied UTXO and
// activation context. This is only bounded script diagnosis, NOT admission.
pub fn diagnose_archive_input(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],ctx:kaspa.v1_context.V1Context,input:u64,archive:kaspa.archive_seq_accessor.Accessor)->Result<Execution,Error>{
    let checked=check_general(tx,view,ctx)
    if checked is .Err(e){return .Err(e)}
    let .Ok(c)=checked else{return .Err(.LabLimit)}
    run_checked(tx,view,ctx,c,input,.Some(archive.clone()))
}
'''
 (out/'general_overlay.blood').write_text(s)
 # Exact public original signed witness regression; no signing.
 prior=read_pinned(P/'public_program_tests.blood','7ad5ca59340fce647c4efc00a892a3ab1690bcfdf668dfd2d2e4392445e2630a')
 start=prior.index('fn upstream_legacy_schnorr_tx()');end=prior.index('fn upstream_legacy_wrong_key_tx()',start)
 legacy=prior[start:end]
 (out/'legacy.blood').write_text('namespace kaspa.chain_seq_script\n'+legacy)
 # Original exact public header fixture bytes already independently pinned;
 # expose only source records, never test helper authority construction.
 small=read_pinned(A/'oracle_tests.blood','b7791ecb32a2819f033bd25610257590d88606c62b297e3379b9ce030a662316')
 small=small[small.index('fn small_chunk0()'):small.index('test "original canonical prefix"')]
 small=one(small,'fn small_source()', 'pub fn small_source()')
 (dest/'authority/small_fixture.blood').write_text('namespace kaspa.archive_pruning\n'+small)
 if full:
  import subprocess
  subprocess.run([sys.executable,str(A/'materialize.py')],cwd=A,check=True)
  raw=read_pinned(A/'native_full_tests.blood','145b1d8f71a65a37e0692210cde8f077e9a202bb21a2d8bac00a0da8c36a0f08')
  raw=raw[raw.index('fn full_chunk0()'):raw.index('test "native actual non-genesis pruning history"')]
  raw=one(raw,'fn full_source()', 'pub fn full_source()')
  (dest/'authority/full_fixture.blood').write_text('namespace kaspa.archive_pruning\n'+raw)
  shutil.copyfile(HERE/'full-tests.blood.native',out/'full_tests.blood')
 (dest/'workspace.blood').write_text('Workspace {members:['+','.join('"'+m+'"' for m in ['exec',*maps])+'],toolchain:"0.0.22"}\n')
if __name__=='__main__':stage(Path(sys.argv[1]),'--full' in sys.argv[2:])
