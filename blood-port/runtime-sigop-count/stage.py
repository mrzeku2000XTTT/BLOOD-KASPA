"""Reuse exact verified script interpreter; add private meter mode ONLY for
read-only runtime sigop count; ordinary committed mode unchanged."""
from pathlib import Path
import hashlib,runpy,sys,shutil
H=Path(__file__).resolve().parent;P=H.parent/'script-budget-policy'
def one(s,a,b):
 assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
def stage(d):
 d=Path(d)
 assert hashlib.sha256((P/'STAGED-SHA256.txt').read_bytes()).hexdigest()=='aa010442b188677e8f0977f1fdc1a25e508b659e2e49533b31fd7c946bcd66fc'
 runpy.run_path(str(P/'stage.py'),run_name='prior_budget')['stage'](d)
 for l in (P/'STAGED-SHA256.txt').read_text().splitlines():
  h,n=l.split('  ');assert hashlib.sha256((d/n).read_bytes()).hexdigest()==h,n
 out=d/'runtime';out.mkdir()
 for f in ('package.blood','count.blood','tests.blood'):shutil.copyfile(H/f,out/f)
 s=one((d/'budget/vm_overlay.blood').read_text(),'namespace kaspa.script_budget_vm','namespace kaspa.runtime_sigop')
 sig='''priv fn run_checked(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],ctx:kaspa.v1_context.V1Context,
    c:kaspa.covenant.Context,input:u64,archive:Option<kaspa.archive_seq_accessor.Accessor>)->Result<Execution,Error>{'''
 s=one(s,sig,sig+'''
    run_count_mode(tx,view,ctx,c,input,archive,false)
}
priv fn run_count_mode(tx:kaspa.validation.Tx,view:[kaspa.context_validation.UtxoEntry],ctx:kaspa.v1_context.V1Context,
    c:kaspa.covenant.Context,input:u64,archive:Option<kaspa.archive_seq_accessor.Accessor>,estimation:bool)->Result<Execution,Error>{''')
 s=one(s,'let s=new_state(allowance,archive)','let s=new_state(if estimation{std.u64.MAX}else{allowance},archive)')
 (out/'vm_overlay.blood').write_text(s)
 # Exact previously inspected public fixtures. Only copy fixture constructors,
 # no signature generation and no private historical data.
 p=H.parent/'general-script-execution/public_program_tests.blood';a=p.read_bytes()
 assert hashlib.sha256(a).hexdigest()=='7ad5ca59340fce647c4efc00a892a3ab1690bcfdf668dfd2d2e4392445e2630a'
 a=a.decode();parts=[]
 for name in ('upstream_legacy_schnorr','legacy_multisig','stack_digest_budget_678','stack_digest_budget_679'):
  i=a.index('fn '+name+'_tx()');j=a.index('fn '+name+'_view()',i)
  k=a.index('\n',a.index('}',a.index('covenant_id:',j))) # view is single line
  # include exact tx and view function lines
  parts.append(a[i:k]+'\n')
 (out/'public_fixtures.blood').write_text('namespace kaspa.runtime_sigop\n'+'\n'.join(parts))
 w=d/'workspace.blood';w.write_text(one(w.read_text(),'members:[','members:["runtime",'))
if __name__=='__main__':stage(Path(sys.argv[1]))
