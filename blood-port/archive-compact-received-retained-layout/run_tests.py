"""Extend exact frozen isolated transport stage with retained proof modules."""
from pathlib import Path
import hashlib,json,os,runpy,shutil,subprocess,sys,tempfile
H=Path(__file__).resolve().parent;P=H.parent;NETWORK=P/'archive-complete-ibd-loopback'
engine=sys.argv[2];exe=str(Path(sys.argv[1]).resolve());assert engine in ('check','vm','native','privacy')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='blood-compact-received-layout-',dir=os.environ.get('TMPDIR') or H.parent.parent) as t:
    w=Path(t)/'ws';w.mkdir()
    v=runpy.run_path(str(NETWORK/'stage.py'),run_name='frozen_complete_stage')
    v['sources'](False);v['stage'](w,False)
    manifest=w/'workspace.blood';members=json.loads(manifest.read_text().split('members:',1)[1].split(',toolchain:',1)[0])
    for n in ('server','client'):
        members.remove(n);shutil.rmtree(w/n)
    adapter=w/'adapter'
    pins={P/'archive-retained-header-context/retained.blood':'9a3d42cfceac1b4371fc5546a4c554c7a77f852ecfc7ed327dd99bc8444e5936',
          P/'archive-observed-trusted-retained-context/observed.blood':'176ecd2a35cca42f72def846a137e287757dbf2a3e304283336bfce71ce343c8',
          P/'archive-retained-ghostdag-context/ghostdag.blood':'6603cc06f575c42f9f672f863029860271d8b8a68b7d2cb3038b430ce133410d'}
    for p,expected in pins.items():
        assert sha(p)==expected,p
        shutil.copyfile(p,adapter/p.name)
    # Frozen network stage already includes exact window, cover, builder,
    # compact projection and peer header sources and both wire profiles.
    assert sha(adapter/'windows.blood')=='bc29bf134f276d3b8159060f1226a2eac67c590eab599ec7ea7dc1b0498414f7'
    for name in ('layout.blood','expected.blood','layout_controls_tests.blood'):
        shutil.copyfile(H/name,adapter/name)
    # Separate downstream package avoids cycle with the transport's own
    # dependency on the scalable proof package.
    j=w/'joint';j.mkdir();members.append('joint')
    for name in ('package.blood','joint.blood','joint_expected.blood'):shutil.copyfile(H/name,j/name)
    if engine=='native':
        subprocess.run([sys.executable,str(H/'generate.py'),'--emit',str(w)],check=True)
        shutil.copyfile(H/'joint_native_tests.blood',j/'joint_native_tests.blood')
        # Generated small expected binary digest created by independent oracle.
        shutil.move(w/'observed_expected.blood',j/'observed_expected.blood')
    if engine=='privacy':
        rogue=w/'rogue';rogue.mkdir();members.append('rogue')
        (rogue/'package.blood').write_text('Package{name:"rogue",src:".",caps:[],deps:[Dep{name:"kaspa_archive_received_layout"},Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n')
        attempts=[
            ('joint literal','namespace external.forgery\npub fn fake(r:kaspa.archive_received_layout.Report)->kaspa.archive_received_layout.Review{kaspa.archive_received_layout.Review{report:r}}\n','privacy_violation'),
            ('layout literal','namespace external.forgery\npub fn fake(r:kaspa.scalable_proof.ReceivedLayoutReport)->kaspa.scalable_proof.ReceivedLayout{kaspa.scalable_proof.ReceivedLayout{report:r}}\n','privacy_violation'),
            ('layout mutation','namespace external.forgery\npub fn fake(mut x:kaspa.scalable_proof.ReceivedLayout,r:kaspa.scalable_proof.ReceivedLayoutReport){x.report=r}\n','sealed_field_write: report'),
        ]
    manifest.write_text('Workspace{members:'+json.dumps(members)+',toolchain:"0.0.22"}\n')
    tmp=Path(t)/'tmp';tmp.mkdir()
    env=dict(os.environ,TMPDIR=str(tmp),BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1')
    if engine=='privacy':
        for kind,code,witness in attempts:
            (rogue/'probe.blood').write_text(code)
            r=subprocess.run([exe,'check','rogue'],cwd=w,env=env,capture_output=True,text=True)
            out=r.stdout+r.stderr;print(out);assert r.returncode!=0 and witness in out,(kind,out)
        print('verified',len(attempts),'external privacy refusals');sys.exit(0)
    subprocess.run([exe,'check'],cwd=w,env=env,check=True)
    for pkg in ('adapter','joint'):subprocess.run([exe,'lint',pkg],cwd=w,env=env,check=True)
    if engine=='vm':subprocess.run([exe,'test','adapter','--engine','vm','--timeout','180'],cwd=w,env=env,check=True)
    if engine=='native':subprocess.run([exe,'test','joint','--engine','native','--timeout','600'],cwd=w,env=env,check=True)
