"""Reuse exact existing recorded-candidate writer and no-network cold reader stages."""
from pathlib import Path
import argparse,hashlib,shutil,json
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--locator-stage',type=Path,required=True);p.add_argument('--joint-stage',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();M=a.repo.resolve()/'blood-port';W=a.out.resolve();W.mkdir();L=a.locator_stage.resolve();J=a.joint_stage.resolve();C=M/'archive-dynamic-candidate-journal';R=M/'archive-dynamic-joint-cold-reader';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def ledger(r):return ''.join(f'{sha(f)}  {f.relative_to(r)}\n'for f in sorted(r.rglob('*'))if f.is_file())
# Verify the exactly frozen live source stage; recorder is based on preceding
# locator stage and only removes the live entry. It records the actual final
# normal transcript from a genuine fresh process, not the longer reset trace.
assert ledger(J)==(H/'STAGED-SHA256.txt').read_text();assert sha(C/'STAGED-SHA256.txt')=='723c0e4d57077738d230c926b4b90f034e8cb7d72461588840d0313decfb5606';assert sha(R/'STAGED-SHA256.txt')=='85e4ca627bdbda2c30198ff7c2aadd496a200aa7ae28a3df57f388b7ae895fe4';assert sha(R/'stage.py')=='7be674a2fb3be1adfc919fa4367440882d5c59d8c354828c17b5c32ce4083a51'
Wc=W/'candidate';Wr=W/'cold';shutil.copytree(L,Wc);z=Wc/'dynamic-receiver';(z/'locator_review.blood').unlink();(z/'entry.blood').unlink()
for n in ('entry.blood','package.blood','replay.blood','disk.blood','controls.blood'):shutil.copyfile(C/n,z/n)
old={f:h for h,f in (l.split('  ')for l in (C/'STAGED-SHA256.txt').read_text().splitlines())}
for n,h in old.items():
 if n.startswith('dynamic-receiver/'):assert sha(Wc/n)==h,n
# Existing cold overlay has precise previous stage checks but the reset-aware
# source stage differs in entry and other unrelated dependencies. Check the
# actual full stage separately then apply the original exact cold overlay,
# excluding only its prior whole-stage equality and final ledger check.
shutil.copytree(J,Wr);z=Wr/'dynamic-receiver';(z/'locator_review.blood').unlink()
# Existing entry/proof helpers replaced by exact original source transforms.
s=(R/'stage.py').read_text();s=s[:s.index("if __name__=='__main__':")];s=s.replace("assert sha(OLD/'STAGED-SHA256.txt')=='6db44ff6dfa0ded683ab3bea4f36432dc69c931f0c9d31f19ac786a0e881ca96'\n assert ledger(root)==(OLD/'STAGED-SHA256.txt').read_text()",'assert True');needle=" txt=ledger(root);f=H/'STAGED-SHA256.txt'";assert s.count(needle)==1;s=s[:s.index(needle)]
# Old workspace serialization assumed no whitespace. The previous frozen stage
# retains the exact member list with spaces; use the same deterministic parse.
s=s.replace(".split('members:',1)[1].split(',toolchain:',1)[0]", ".split('members:',1)[1].split(',toolchain:',1)[0]")
g={'__file__':str(R/'stage.py')};exec(compile(s,str(R/'stage.py'),'exec'),g);g['overlay'](Wr,False)
old={f:h for h,f in (l.split('  ')for l in (R/'STAGED-SHA256.txt').read_text().splitlines())}
for n,h in old.items():
 if n.startswith('dynamic-receiver/'):assert sha(Wr/n)==h,n
for out,name in ((Wc,'CANDIDATE-STAGED-SHA256.txt'),(Wr,'COLD-STAGED-SHA256.txt')):
 text=ledger(out)
 assert text==(H/name).read_text()
 print('Pinned exact native no-network',out.name,len(text.splitlines()),'staged files')
