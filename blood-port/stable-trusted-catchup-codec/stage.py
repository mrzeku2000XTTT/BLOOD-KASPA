"""Small existing protocol-source stage; regenerate exact pinned public original audit vectors only."""
from pathlib import Path
import argparse,hashlib,json,runpy,shutil,sys
H=Path(__file__).resolve().parent;assert __debug__
p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);p.add_argument('--review-package',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--protoc',required=True);p.add_argument('--grpc-site',type=Path,required=True);a=p.parse_args();M=a.repo.resolve()/'blood-port';U=a.upstream.resolve();R=(a.review_package or M/'stable-trusted-catchup-review').resolve();W=a.out.resolve();T=a.work.resolve();T.mkdir();sha=lambda b:hashlib.sha256(b).hexdigest();hx=bytes.fromhex
assert sha((R/'SOURCE-SHA256.txt').read_bytes())=='e5a156aa104c2c6dd6e73997b5497e733b36a65c86a799a090d284aee0d4805e'
for l in (R/'SOURCE-SHA256.txt').read_text().splitlines():h,n=l.split('  ');assert sha((R/n).read_bytes())==h,n
# Re-run exact pinned primary source audit using original protobuf schema.
argv=sys.argv;sys.argv=[str(R/'verify_audit.py'),'--repo',str(a.repo),'--upstream',str(U),'--work',str(T/'proto'),'--protoc',a.protoc,'--grpc-site',str(a.grpc_site),'--receipt',str(T/'receipt.json')]
v=runpy.run_path(str(R/'verify_audit.py'));sys.argv=argv
assert (T/'receipt.json').read_bytes()==(R/'VERIFICATION.json').read_bytes()
W.mkdir();(W/'catchup').mkdir();(W/'deps').mkdir()
for f in ('codec.blood','tests.blood','package.blood'):shutil.copyfile(H/f,W/'catchup'/f)
source_pins=json.loads((H/'protocol-source-pins.json').read_text())
for n,h in source_pins.items():assert sha((M/n).read_bytes())==h,n
for src,dst in [('peer-message-stream/stream','stream'),('peer-message-stream/deps/grpc-record','deps/grpc-record'),('peer-message-stream/deps/peer-handshake','deps/peer-handshake'),('peer-message-stream/deps/p2p-codec','deps/p2p-codec'),('peer-ibd-session/deps/block-transport','deps/block-transport')]:
 shutil.copytree(M/src,W/dst)
members=['catchup','stream','deps/grpc-record','deps/peer-handshake','deps/p2p-codec','deps/block-transport/body','deps/block-transport/deps/transaction-codec','deps/block-transport/deps/merkle','deps/block-transport/deps/peer-header/transport','deps/block-transport/deps/peer-header/deps/header-parser']
(W/'workspace.blood').write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
report=v['report'];rows=v['rows'];ids=v['ids'];serial=v['serial'];header=v['header'];tx=v['transaction'];env=v['env'];fld=v['fld'];le=v['le'];pin=hx('e5a156aa104c2c6dd6e73997b5497e733b36a65c86a799a090d284aee0d4805e')
arr=lambda b:str(list(b))
s='namespace kaspa.trusted_restore\npriv fn review_source_pin()->Vec<u8>{'+arr(pin)+'}\npriv fn expected(point:u64,tip:u64)->Option<PinPlan>{\n'
hw=[];bw=[]
for c in report['cases']:
 point=c['point'];tip=c['tip'];rs=c['responses'];image=b'KBTRLS01'+pin+le(point)+le(tip)+hx(ids[point])+hx(ids[tip])+le(len(rs));rtext=[]
 for z in rs:
  i=z['row'];fields={k:hx(z[f])for k,f in (('id','block_hash'),('canonical','canonical_header_sha256'),('root','body_merkle_root'),('wire','body57_route0_sha256'))}
  image+=le(i)+b''.join(fields.values());rtext.append('PinRow{row:'+str(i)+','+','.join(k+':'+arr(b)for k,b in fields.items())+'}')
  h=serial(header(rows[i]['header']));body=b''.join(fld(1,serial(tx(t)))for t in rows[i]['transactions']);b0=env(57,body);b77=env(57,body,response=77)
  assert sha(b0)==z['body57_route0_sha256'] and sha(b77)==z['body57_route77_sha256'];hw.append((i,h));bw.append((i,b0,b77))
 s+='if point=='+str(point)+'&&tip=='+str(tip)+'{return .Some(PinPlan{point:'+str(point)+',tip:'+str(tip)+',point_id:'+arr(hx(ids[point]))+',tip_id:'+arr(hx(ids[tip]))+',rows:['+','.join(rtext)+'],request_pin:'+arr(hx(c['request58_route0_sha256']))+',list_pin:'+arr(hx(sha(image)))+'})}\n'
s+='.None\n}\n'
s+='priv fn original_header(row:u64)->Vec<u8>{match row{'+','.join(str(i)+'=>'+arr(b)for i,b in hw)+',_=>[]}}\n'
s+='priv fn original_body(row:u64,routed:bool)->Vec<u8>{match row{'+','.join(str(i)+'=>if routed{'+arr(b77)+'}else{'+arr(b0)+'}'for i,b0,b77 in bw)+',_=>[]}}\n'
(W/'catchup/vectors.blood').write_text(s)
ledger=''.join(f'{sha(f.read_bytes())}  {f.relative_to(W)}\n'for f in sorted(W.rglob('*'))if f.is_file())
f=H/'STAGED-SHA256.txt'
assert f.is_file() and ledger==f.read_text()
print('Exact tiny staged protocol source:',len(ledger.splitlines()),'files; ledger',sha(ledger.encode()),'generated vectors bytes',len(s))
