#!/usr/bin/env python3
"""Copy only pinned previously verified *source* from prior native wallet stage.
No corpus, no archive store copies, no source checkout or previous stage changes."""
from pathlib import Path
import hashlib,json,sys,shutil
h=Path(__file__).resolve().parent
old,reducer,bridge,order,scan,out=map(Path,sys.argv[1:])
m=json.loads((h/'stage-pins.json').read_text())
def pinned(p,w):
 b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==w,p;return b
def rep(s,a,b):
 assert s.count(a)==1,a;return s.replace(a,b)
out.mkdir(parents=True,exist_ok=False)
for name,w in m['source_hashes'].items():
 p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(pinned(old/name,w))
w=out/'wallet-cli'
# Retain exact old entrypoint paths and checks; add one more read-only command.
p=w/'entry.blood';s=p.read_text()
s=rep(s,'args.len()>=6&&args[0]=="archive-watch-events"','args.len()>=6&&(args[0]=="archive-watch-events"||args[0]=="archive-watch-reconcile")')
s=rep(s,'let z=projection(a,b,addresses);','let z=if args[0]=="archive-watch-events"{projection(a,b,addresses)}else{reconcile_projection(a,b,addresses)};')
s=rep(s,r'[more, max 15]\nOnly reads',r'[more, max 15]\narchive-watch-reconcile <before prefix> <4996|5000> <after prefix> <4996|5000> <devnet-address> [more, max 15]\nOnly reads')
p.write_text(s)
# Share exact old event reconciliation pipeline across both commands.
p=w/'events.blood';s=p.read_text()
a='priv fn projection(old:EventSnapshot,now:EventSnapshot,addresses:[str])->Result<str,Error>{'
s=rep(s,a,'''priv struct CheckedEvents{events:Vec<Event>,before:kaspa.wallet_readonly.Balance,after:kaspa.wallet_readonly.Balance}
priv fn checked_events(old:EventSnapshot,now:EventSnapshot,addresses:[str])->Result<CheckedEvents,Error>{''')
s=rep(s,'    let es="["','''    .Ok(CheckedEvents{events:move events,before:before,after:after})
}
priv fn projection(old:EventSnapshot,now:EventSnapshot,addresses:[str])->Result<str,Error>{
    let c=checked_events(old,now,addresses)?
    let a=old.snapshot;let b=now.snapshot
    let ad=kaspa.wallet_readonly.snapshot_daa(a);let bd=kaspa.wallet_readonly.snapshot_daa(b)
    let events=c.events;let before=c.before;let after=c.after
    let es="["''')
p.write_text(s)
p=w/'package.blood';p.write_text(rep(p.read_text(),'deps:[','deps:[Dep{name:"kaspa_wallet_notification_reducer"},Dep{name:"kaspa_wallet_archive_notification_bridge"},'))
shutil.copyfile(h/'reconcile.blood',w/'reconcile.blood')
shutil.copyfile(h/"reconcile_tests.blood",w/"reconcile_tests.blood")
# Same full original wallet-readonly-context already linked by CLI. Point
# reducer/bridge manifests to it instead of staging a duplicate namespace.
r=out/'wallet-notify';r.mkdir();b=out/'wallet-bridge';b.mkdir()
def package(source,dest,want):
 s=pinned(source,want).decode()
 dest.write_text(rep(s,'kaspa_wallet_maturity_core','kaspa_wallet_readonly_context'))
package(reducer/'reducer/package.blood',r/'package.blood','ad0650b8aa17c6eae555359dc7f03d926fbcf1f3cbdb510491907c6bf7ba3c67')
package(bridge/'bridge/package.blood',b/'package.blood','66fb307751f84643aa5e17893daacc6f0f534118c368e974b4b5a866ddde6153')
for src,dest,want in [
 (reducer/'reducer/reducer.blood',r/'reducer.blood','714b11ca01597185e1ed4faad877a1675cb2d0e4964958048f98311f0c4f3f1a'),
 (bridge/'bridge/bridge.blood',b/'bridge.blood','1e5e79013c480c683e4795d8f98217331d1b4074d28efda9207f65f37a51fa86'),
 (order/'overlay/ordering.blood',b/'ordering.blood','547c22f2dcbd9dec1976ef76a779476183a3dabb3f1a77fb5c82f47d2062b9d9'),
 (scan/'reducer-overlay/scan.blood',r/'scan.blood','e39eea1732c1519990cfeab4f659174490a7c681cb5e7b04ceb8d5c7a660b648'),
 (scan/'bridge-overlay/scan_guard.blood',b/'scan_guard.blood','c322b9684d759fa77607beaca2d3caa33e948f3d8f932646916e6b65a71db95a')]:
 dest.write_bytes(pinned(src,want))
(out/'workspace.blood').write_text('Workspace {members:'+json.dumps(m['members']+['wallet-notify','wallet-bridge'],separators=(',',':'))+',toolchain:"0.0.22"}\n')
print(len(m['source_hashes']),'exact prior source files checked; seven pinned reducer/bridge/order/scan sources; one shared maturity package')
