#!/usr/bin/env python3
"""Stage exact previous journal+singleton policy on private source copies."""
from pathlib import Path
import sys,hashlib,shutil
H=Path(__file__).resolve().parent;P,S=(Path(x).resolve()for x in sys.argv[1:3]);S.mkdir(mode=0o700)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for l in (H/'UPSTREAM-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert sha(P/n)==z,n
for n in ('utxo-persistence','storage-journal','versioned-singleton-item','app'):
 q=S/n;q.mkdir();src=H if n=='app' else P/n
 for f in src.glob('*.blood'):
  shutil.copyfile(f,q/f.name)
f=S/'utxo-persistence/codec.blood';s=f.read_text()
assert s.count('KBP10DB!')==2 and s.count('key.len() == 2 && key[1] == 1 && row.value.len() > 0')==1
s=s.replace('KBP10DB!','KBSGLDB1').replace('key.len() == 2 && key[1] == 1 && row.value.len() > 0','(key.len() == 1 || (key.len() == 2 && key[1] == 1)) && row.value.len() > 0')
s+='\npub fn singleton_rows(s:Snapshot)->Vec<Row>{s.rows.clone()}\n';f.write_text(s)
# No second parser. Retain exact previous replay loop, with one optional
# captured verified image. Still validates the complete WAL including
# all frames after the selected historical revision before returning it.
f=S/'storage-journal/journal.blood';s=f.read_text()
def one(a,b):global s;assert s.count(a)==1,a;s=s.replace(a,b)
n='pub fn replay(checkpoint: kaspa.persist.Snapshot, wal: [u8]) -> Result<Replay,Error> {'
one(n,'''pub struct HistoryReplay{pub current:Replay,pub selected:Option<kaspa.persist.Snapshot>}
pub fn replay(checkpoint: kaspa.persist.Snapshot, wal: [u8]) -> Result<Replay,Error> {
    let r=replay_inner(checkpoint,wal,.None)?
    .Ok(move r.current)
}
pub fn replay_at(checkpoint:kaspa.persist.Snapshot,wal:[u8],revision:u64)->Result<HistoryReplay,Error>{
    if kaspa.persist.revision(checkpoint)!=0{return .Err(.WrongCheckpoint)}
    replay_inner(checkpoint,wal,.Some(revision))
}
priv fn replay_inner(checkpoint: kaspa.persist.Snapshot, wal: [u8], wanted:Option<u64>) -> Result<HistoryReplay,Error> {''')
one('    let current = checkpoint.clone()','    let current = checkpoint.clone()\n    let selected:Option<kaspa.persist.Snapshot>=if wanted==.Some(checkpoint_rev){.Some(checkpoint.clone())}else{.None}')
one('            current = move next','            if wanted==.Some(frame.to){selected=.Some(next.clone())}\n            current = move next')
one('    .Ok(Replay { snapshot: move current, frames: frames,\n         valid_bytes: HEADER_BYTES+2*pos, incomplete_tail: truncated || unpacked.trailing })','    .Ok(HistoryReplay{current:Replay { snapshot: move current, frames: frames,\n         valid_bytes: HEADER_BYTES+2*pos, incomplete_tail: truncated || unpacked.trailing },selected:move selected})')
f.write_text(s)
if '--crash-probe' in sys.argv[3:]:
 p=S/'storage-journal/disk.blood';s=p.read_text();a='std.sys.Fs.sync(fd,std.os.SyncMode.Stable)?'
 assert s.count(a)==1
 p.write_text(s.replace(a,a+'\n'+(H/'barrier.blood.part').read_text()))
 p=S/'app/owner.blood';t=p.read_text();a=' if (try std.sys.Fs.write_durable(f.wal,complete,std.os.SyncMode.Stable)) is .Err'
 assert t.count(a)==1
 p.write_text(t.replace(a,(H/'quarantine-barrier.blood.part').read_text()+'\n'+a))
(S/'workspace.blood').write_text('Workspace{members:["utxo-persistence","storage-journal","versioned-singleton-item","app"],toolchain:"0.0.22"}\n')
ledger=''.join(f'{sha(p)}  {p.relative_to(S)}\n'for p in sorted(S.rglob('*.blood')))
pin=H/('PROBE-STAGED-SHA256.txt'if '--crash-probe'in sys.argv[3:]else'STAGED-SHA256.txt')
if pin.exists():assert ledger==pin.read_text()
(S/'staged.sha256').write_text(ledger)
print('exact staged Blood sources',len(ledger.splitlines()))
