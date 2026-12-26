"""Extend exact frozen isolated transport stage with retained proof modules."""
from pathlib import Path
import hashlib,json,os,runpy,shutil,subprocess,sys,tempfile
H=Path(__file__).resolve().parent;P=H.parent;NETWORK=P/'archive-complete-ibd-loopback';L=P/'archive-compact-received-retained-layout'
engine=sys.argv[2];exe=str(Path(sys.argv[1]).resolve());assert engine in ('check','vm','native','privacy')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='blood-received-compact-smt-',dir=os.environ.get('TMPDIR') or H.parent.parent) as t:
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
        shutil.copyfile(L/name,adapter/name)
    # Separate downstream package avoids cycle with the transport's own
    # dependency on the scalable proof package.
    j=w/'joint';j.mkdir();members.append('joint')
    for name in ('package.blood','joint.blood','joint_expected.blood'):shutil.copyfile(L/name,j/name)
    # Extend the exact read-only current wire observer with its original
    # SMT suffix. Keep archived 255-level proof-only projection as staged.
    wire=P/'peer-pruning-wire-sync/core/wire.blood'
    assert sha(wire)=='59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc'
    shutil.copyfile(wire,w/'current-observer'/'wire.blood')
    # Same verified sequence primitives and KIP21 core, pure local stage.
    seq=w/'sequence';seq.mkdir();members.append('sequence')
    dep_pins=json.load(open(H/'source-receipt.json'))['dependencies']
    for name in ('primitive.blood','short_hash.blood','tags.blood'):
        path=P/'sequence-commit'/name;assert sha(path)==dep_pins['sequence-commit/'+name]
        shutil.copyfile(path,seq/name)
    (seq/'package.blood').write_text('Package{name:"kaspa_sequence_commit",src:".",caps:[]}\n')
    smt=w/'smt';smt.mkdir();members.append('smt')
    core=P/'kip21-smt-proof-stream/core/smt.blood'
    assert sha(core)=='76c32a81df0bb7ebe019f372b4c47c6b1345462515b65cef3e741e6ad082a5c0'
    shutil.copyfile(core,smt/'smt.blood')
    (smt/'package.blood').write_text('Package{name:"kaspa_kip21_smt_proof_stream",src:".",caps:[],deps:[Dep{name:"kaspa_sequence_commit"},Dep{name:"kaspa_peer_pruning_wire_sync"},Dep{name:"kaspa_peer_header_transport"},Dep{name:"kaspa_peer_message_stream"}]}\n')
    # Exact prior archive-only snapshot verifier prefix; current gate is
    # deliberately omitted because current geometry isn't staged here.
    sg=P/'current-mls-state-gate/state_gate.blood'
    assert sha(sg)=='3a01b9adc2ae3821b47f7d69c225fa7f38a581ff762d2d14b235604380c84371'
    text=sg.read_text();mark='// Even matching actual opaque root reviews'
    assert text.count(mark)==1
    (adapter/'archive_snapshot_link.blood').write_text(text.split(mark,1)[0])
    for name in ('smt_context.blood','expected.blood','smt_controls_tests.blood'):
        dest='smt_expected.blood'if name=='expected.blood' else name
        shutil.copyfile(H/name,adapter/dest)
    f=adapter/'package.blood';old=f.read_text().strip();assert old.endswith(']}')
    f.write_text(old[:-2]+',Dep{name:"kaspa_kip21_smt_proof_stream"}]}\n')
    sj=w/'smt-joint';sj.mkdir();members.append('smt-joint')
    for name in ('package.blood','joint.blood'):shutil.copyfile(H/name,sj/name)
    if engine=='native':
        subprocess.run([sys.executable,str(H/'generate.py'),'--emit',str(w)],check=True)
        shutil.copyfile(H/'native_tests.blood',sj/'native_tests.blood')
        shutil.move(w/'smt_fixture.blood',sj/'smt_fixture.blood')
        text=(w/'observed_expected.blood').read_text()
        (sj/'observed_expected.blood').write_text(text.replace('namespace kaspa.archive_received_layout','namespace kaspa.archive_received_smt'))
        (w/'observed_expected.blood').unlink()
    if engine=='privacy':
        rogue=w/'rogue';rogue.mkdir();members.append('rogue')
        (rogue/'package.blood').write_text('Package{name:"rogue",src:".",caps:[],deps:[Dep{name:"kaspa_archive_received_smt"},Dep{name:"kaspa_scalable_pruning_proof_context"}]}\n')
        attempts=[
            ('joint literal','namespace external.forgery\npub fn fake(r:kaspa.archive_received_smt.Report,x:kaspa.scalable_proof.ReceivedSmt)->kaspa.archive_received_smt.Review{kaspa.archive_received_smt.Review{report:r,state:x}}\n','privacy_violation'),
            ('SMT literal','namespace external.forgery\npub fn fake(r:kaspa.scalable_proof.ReceivedSmtReport,x:kaspa.scalable_proof.ArchiveStateLink)->kaspa.scalable_proof.ReceivedSmt{kaspa.scalable_proof.ReceivedSmt{report:r,link:x}}\n','privacy_violation'),
            ('SMT mutation','namespace external.forgery\npub fn fake(mut x:kaspa.scalable_proof.ReceivedSmt,r:kaspa.scalable_proof.ReceivedSmtReport){x.report=r}\n','sealed_field_write: report'),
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
    for pkg in ('adapter','joint','smt-joint'):subprocess.run([exe,'lint',pkg],cwd=w,env=env,check=True)
    if engine=='vm':subprocess.run([exe,'test','adapter','--engine','vm','--timeout','180'],cwd=w,env=env,check=True)
    if engine=='native':subprocess.run([exe,'test','smt-joint','--engine','native','--timeout','600'],cwd=w,env=env,check=True)
