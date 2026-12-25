"""Stage unchanged core/profile/read-only wallet RPC source in a small offline workspace."""
from pathlib import Path
import os, shutil, subprocess, sys, tempfile
here=Path(__file__).resolve().parent
if len(sys.argv)!=3 or sys.argv[2] not in ('vm','native'): raise SystemExit('usage: python run_tests.py BLOOD {vm|native}')
exe=str(Path(sys.argv[1]).resolve())
with tempfile.TemporaryDirectory(prefix='tn14-isolation-') as d:
    dst=Path(d)
    def stage(subdir,dirname,files):
        target=dst/dirname;target.mkdir()
        for name in files: shutil.copyfile(here.parent/subdir/name,target/name)
        return target
    stage('core-workspace/header','header',['package.blood','hash.blood','header.blood','parse.blood'])
    stage('core-workspace/address','address',['package.blood','address.blood'])
    stage('tn14-profile-lab','profile',['package.blood','profile.blood'])
    rpc=stage('wallet-rpc-readonly','rpc',['protocol.blood'])
    (rpc/'package.blood').write_text('Package {name:"kaspa_wallet_rpc_identity_subset",src:".",caps:[],deps:[Dep{name:"kaspa_address"}]}\n')
    target=dst/'isolation';target.mkdir()
    for p in here.glob('*.blood'): shutil.copyfile(p,target/p.name)
    (dst/'workspace.blood').write_text('Workspace {members:["header","profile","address","rpc","isolation"],toolchain:"0.0.22"}\n')
    env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(dst/'cache'),BLOOD_TOOLCHAIN_AUTO='0')
    for args in [['check','isolation'],['test','isolation','--engine',sys.argv[2],'--timeout','120']]:
        subprocess.run([exe,*args],cwd=dst,env=env,check=True)
    if sys.argv[2]=='native':
        import json
        app=dst/'network-inspect'
        subprocess.run([exe,'build','isolation','-o',str(app)],cwd=dst,env=env,check=True)
        outputs=[]
        for suffix,pq,version,p2p in [(10,'never',2,16211),(14,'always',3,16811)]:
            r=subprocess.run([str(app),'--testnet',f'--netsuffix={suffix}',f'--pq={pq}','--network-inspect'],cwd=dst,env=env,capture_output=True,text=True,check=True)
            v=json.loads(r.stdout)
            assert v=={'mode':'offline-network-plan','network':f'testnet-{suffix}','dataLeaf':f'kaspa-testnet-{suffix}','ordinaryVersion':version,'defaultP2pPort':p2p,'selectedByAddressOrRpcPort':False,'syncProven':False,'balance':None},v
            outputs.append(v)
        for args in [[],['--testnet'],['--testnet','--netsuffix=14','--pq=never','--network-inspect'],['--testnet','--rpc=16210','--pq=always','--network-inspect'],['--testnet','--netsuffix=14','--pq=always','--network-inspect','--unexpected']]:
            r=subprocess.run([str(app),*args],cwd=dst,env=env,capture_output=True,text=True)
            assert r.returncode==2 and not r.stdout,r
        print('native CLI subprocess smoke: 2 exact plans, 5 refusals',json.dumps(outputs,separators=(',',':')),flush=True)
