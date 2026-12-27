#!/usr/bin/env python3
"""Inject the event projection into the pinned native read-only wallet CLI workspace only."""
from pathlib import Path
from hashlib import sha256
import sys,shutil
h=Path(__file__).resolve().parent
p=Path(sys.argv[1]).resolve()
def read(n,w):
 b=(p/n).read_bytes();assert sha256(b).hexdigest()==w,n;return b.decode()
def rep(text,a,b):
 assert text.count(a)==1,a;return text.replace(a,b)
entry=read('entry.blood','09068f8dba248d41f455b671b8ea022d5b53fc1c927e464bbb0c67b43f5ad716')
wallet=read('wallet_cli.blood','8cd0e7ce21846b3af53e509bc5e6293313b6753832e48e8582935f9ecbad8f43')
# Reuse the exact checked prior root binding; no parallel acceptance function.
a='pub fn bind_archive(b:kaspa.historical_indexed.Bound,block:kaspa.historical_indexed.ArchiveBlock,\n    active:kaspa.archive_indexed_disk.Active,addresses:[str])->Result<Archive,Error>{'
wallet=rep(wallet,a,'''priv struct VerifiedArchive{bound:kaspa.historical_indexed.Bound,state:kaspa.utxo_availability.FullState}
priv fn verify_archive(b:kaspa.historical_indexed.Bound,block:kaspa.historical_indexed.ArchiveBlock,
    active:kaspa.archive_indexed_disk.Active)->Result<VerifiedArchive,Error>{''')
a='''    let .Ok(s)=kaspa.utxo_availability.from_archive(verified) else{return .Err(.Binding)}
    let .Ok(v)=kaspa.wallet_readonly.archive_snapshot(verified,s,addresses,.Devnet,kaspa.wallet_readonly.parameters(.Devnet)) else{return .Err(.Watch)}'''
wallet=rep(wallet,a,'''    let .Ok(s)=kaspa.utxo_availability.from_archive(verified) else{return .Err(.Binding)}
    .Ok(VerifiedArchive{bound:move verified,state:move s})
}
pub fn bind_archive(b:kaspa.historical_indexed.Bound,block:kaspa.historical_indexed.ArchiveBlock,
    active:kaspa.archive_indexed_disk.Active,addresses:[str])->Result<Archive,Error>{
    let v=verify_archive(b,block,active)?
    let m=kaspa.archive_indexed_disk.marker(active)
    let .Ok(snapshot)=kaspa.wallet_readonly.archive_snapshot(v.bound,v.state,addresses,.Devnet,kaspa.wallet_readonly.parameters(.Devnet)) else{return .Err(.Watch)}''')
wallet=rep(wallet,'kaspa.wallet_readonly.live_balance_allowed(v)','kaspa.wallet_readonly.live_balance_allowed(snapshot)')
wallet=rep(wallet,'Archive{state:move v,block_id:kaspa.historical_indexed.block_id(verified),','Archive{state:move snapshot,block_id:kaspa.historical_indexed.block_id(v.bound),')
entry=rep(entry,r'[more addresses, max 16]\nOnly reads',r'[more addresses, max 16]\narchive-watch-events <before prefix> <4996|5000> <after prefix> <4996|5000> <devnet-address> [more, max 15]\nOnly reads')
entry=rep(entry,'    if args.len()>=4&&args[0]=="archive-balance"{','''    if args.len()>=6&&args[0]=="archive-watch-events"{
        let old:u64=if args[2]=="4996"{4996}else if args[2]=="5000"{5000}else{return err(.WrongArchiveRow)}
        let now:u64=if args[4]=="4996"{4996}else if args[4]=="5000"{5000}else{return err(.WrongArchiveRow)}
        let addresses=args[5..args.len()]
        let x=event_snapshot(args[1],old,addresses);if x is .Err(e){return err(e)}
        let .Ok(a)=x else{return err(.Binding)}
        let y=event_snapshot(args[3],now,addresses);if y is .Err(e){return err(e)}
        let .Ok(b)=y else{return err(.Binding)}
        let z=projection(a,b,addresses);if z is .Err(e){return err(e)}
        let .Ok(result)=z else{return err(.Binding)}
        return emit(result,0)
    }
    if args.len()>=4&&args[0]=="archive-balance"{''')
(p/'entry.blood').write_text(entry)
(p/'wallet_cli.blood').write_text(wallet)
for n in ('events.blood','events_tests.blood'):shutil.copyfile(h/n,p/n)
