#!/usr/bin/env python3
"""Build separate archive-witness server/client and perform actual isolated transfer."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent;P=D.parent;M=P/'tn10-multiroute-context-acquisition';ST=P/'tn10-native-catalog-extension';G=P/'peer-grpc-transport';DUAL=P/'node-genesis-dual-service'
sys.dont_write_bytecode=True
def load(n,p):
    spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);sys.modules[n]=m;spec.loader.exec_module(m);return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def provenance(write=False):
    files=[M/x for x in ('multiroute.blood','test.sh','package.blood','source-receipt.json','generate.py','native_fixture_tests.blood','native_full_tests.blood','verification.log','README.md')]+[ST/x for x in ('generate.py','fixture-manifest.json')]
    files += [P/'tn10-dependency-context-driver/driver.blood',P/'tn10-dependency-context-driver/source-receipt.json',P/'full-window-history-authority/authority.blood',P/'full-window-history-authority/source-receipt.json',P/'tn10-sync-progress-store/progress.blood',P/'tn10-sync-progress-store/disk.blood',P/'tn10-sync-progress-store/oracle.json',P/'tn10-frontier-relay-intake/intake.blood',P/'tn10-frontier-relay-intake/source-receipt.json',P/'tn10-window-acquisition/acquisition.blood',P/'tn10-window-acquisition/source-receipt.json',P/'tn10-header-bundle-context/source-receipt.json',P/'tn10-header-bundle-context/public-header-bundle.json.gz',P/'cli-replay/public-tn10-same-block/vectors.json',P/'cli-replay/public-tn10-same-block/source.json',G/'GIT-BLOBS.txt',G/'SNAPSHOTS.sha256',G/'pkg/grpc/server.blood',DUAL/'PACKAGE-SHA256.txt',DUAL/'grpc-handler-accessors.blood',DUAL/'VERIFICATION.json',P/'peer-rust-reference-loopback/isolation.py',P/'peer-grpc-independent-loopback/verify_independent.py',P.parent/'protocol/p2p/proto/p2p.proto',P.parent/'protocol/p2p/proto/messages.proto']
    lines=''.join(f'{sha(f)}  {os.path.relpath(f,D)}\n' for f in sorted(set(files)));p=D/'SOURCE-SHA256.txt'
    if write:p.write_text(lines)
    else:assert p.read_text()==lines
    for line in (DUAL/'PACKAGE-SHA256.txt').read_text().splitlines():
        h,path=line.split('  ');assert sha(DUAL/path)==h
    v=load('prior_dual',DUAL/'verify_dual.py');v.provenance(False)
    print(len(set(files)),'exact archived/context source pins plus inherited official gRPC and relay receipts',flush=True)
def stage(root,protoc,write):
    # Exact reviewed multi-route staging prefix, retaining only production
    # driver/multiroute code. NO previous test response fixture functions in
    # the client dependency tree. Server fixture package is separate.
    src=(M/'test.sh').read_text();a=src.index('mkdir -p "$scratch/"');b=src.index('export BLOOD_OFFLINE=1',a)
    script='#!/usr/bin/env bash\nset -euo pipefail\nhere="$1"\nscratch="$2"\nset -- native\n'+src[a:b]
    subprocess.run(['bash','-c',script,'archive-stage',str(M),str(root)],check=True,timeout=180,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
    ws=root/'workspace.blood';members=json.loads(ws.read_text().split('members: ',1)[1].split(',toolchain:',1)[0]);
    for f in (root/'multiroute').glob('*.blood'):
        if f.name not in ('multiroute.blood','package.blood'):f.unlink()
    def folder(n):d=root/n;d.mkdir();members.append(n);return d
    for name,files in [('peer-handshake',('package.blood','policy.blood','wire.blood','exchange.blood')),('p2p-codec',('package.blood','keepalive.blood'))]:
        local=folder(name)
        for n in files:
            orig=P/name/n;snapshot=P/'peer-message-stream/deps'/name/n;assert orig.read_bytes()==snapshot.read_bytes();shutil.copyfile(orig,local/n)
    shutil.copytree(G/'pkg',root/'pkg',ignore=shutil.ignore_patterns('.blood','__pycache__'));shutil.copyfile(G/'LICENSE',root/'LICENSE');members+=['pkg/grpc','pkg/http','pkg/proto','pkg/schedule','pkg/tls','pkg/tls/io','pkg/verify']
    h=root/'pkg/grpc/server.blood';assert h.read_bytes()==(G/'pkg/grpc/server.blood').read_bytes();h.write_bytes(h.read_bytes()+b'\n'+(DUAL/'grpc-handler-accessors.blood').read_bytes())
    for n in ('common','server','client'):
        shutil.copytree(D/n,root/n,ignore=shutil.ignore_patterns('__pycache__','.blood'));members.append(n)
    ws.write_text('Workspace { members: '+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
    args=[sys.executable,str(D/'generate.py'),'--protoc',protoc,'--stage',str(root)]
    if write:args+=['--write-manifest']
    subprocess.run(args,check=True,timeout=240,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1'))
    files=sorted(f for f in root.rglob('*') if f.is_file() and (f.suffix=='.blood' or f.name=='LICENSE'))
    lines=''.join(f'{sha(f)}  {f.relative_to(root)}\n' for f in files);f=D/'STAGED-SHA256.txt'
    if write:f.write_text(lines)
    else:assert f.read_text()==lines
    print(len(files),'exact staged sources, full response payloads only server package',flush=True)

def main():
    a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'));a.add_argument('--write-pins',action='store_true');a.add_argument('--check-only',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--receipt',type=Path);x=a.parse_args()
    if x.native and not x.receipt:a.error('--native requires receipt')
    provenance(x.write_pins);env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
    with tempfile.TemporaryDirectory(prefix='tn10-archive-witness-') as tmp:
        b=Path(tmp);root=b/'ws';root.mkdir();stage(root,str(Path(x.protoc).resolve()),x.write_pins)
        cmd=[str(x.blood.resolve(strict=True)),'--db',str(b/'db')];steps=[['check','server'],['lint','server'],['check','client'],['lint','client']]
        if not x.check_only:steps += [['test','server','--engine','vm','-k','vm exact','--timeout','180'],['test','client','--engine','vm','--timeout','180']]
        if x.native:steps += [['test','server','--engine','native','--release','--timeout','180'],['test','client','--engine','native','--release','--timeout','180']]
        results=[]
        for t in steps:
            r=subprocess.run(cmd+t,cwd=root,env=env,capture_output=True,text=True,timeout=480);print(r.stdout+r.stderr,end='',flush=True);r.check_returncode();results.append(dict(command=t,rc=r.returncode,output=(r.stdout+r.stderr).strip()))
        if not x.native:return
        se=b/'archive-server';cl=b/'archive-client'
        for entry,target in [('kaspa.archive_witness_server.main',se),('kaspa.archive_witness_client.main',cl)]:subprocess.run(cmd+['build',entry,'--release','-o',str(target)],cwd=root,env=env,check=True,timeout=650)
        # Verify binary and client/shared production sources do not contain
        # any exact original archive response bodies or their hex fixtures.
        source=(root/'server/response_fixtures.blood').read_text();import re
        body=[bytes.fromhex(x) for x in re.findall(r'unhex\(b"([0-9a-f]+)"\)',source)]
        assert len(body)==8
        cb=cl.read_bytes();assert all(x not in cb and x.hex().encode() not in cb for x in body)
        # The exact server fixture bodies should be present in its code as
        # hex source/decoded bytes. Check normal generated staging, not rely
        # on compiler representation for proof of runtime network path.
        assert all(x.hex() in source for x in body)
        out=b/'live.json';outer=os.readlink('/proc/self/ns/net')
        subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(D/'verify_live.py'),str(se),str(cl),outer,str(out)],env=env,check=True,timeout=480)
        r=json.loads(out.read_text());r['compiler']=subprocess.check_output([cmd[0],'--version'],env=env,text=True).strip();r['unit_check_lint']=results;r['client_binary_no_exact_archived_response_bytes_or_hex']=True;r['source_manifest_sha256']=sha(D/'SOURCE-SHA256.txt');r['staged_manifest_sha256']=sha(D/'STAGED-SHA256.txt');x.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()
