import os,pathlib,sys,subprocess,hashlib,json,shutil
D=pathlib.Path(__file__).resolve().parent;P=pathlib.Path(os.environ['BLOOD_RESTORED_PORT_ROOT']);B=D.parent/'next-tn10-ibd-post-body-flow';A=D.parent/'next-tn10-block-serving-progression';d=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(B/'recovery_stage.py'),'--port-root',str(P),'--stage',str(d)],check=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(d/'RECOVERED-STAGE.json')=='4885026ed3a52ff880e25f0963bc1762033743b94fd7f0c8c58c98d8ef2eb485'
for f in ['tests.blood','vectors.blood']:(d/'adapter'/f).unlink()
assert sha(d/'peer-pruning-wire-sync/core/wire.blood')=='59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc'
o=d/'blockserving';o.mkdir()
for f in ['package.blood','serving.blood']:shutil.copyfile(A/f,o/f)
assert sha(o/'serving.blood')=='522972bef3b3c97b17a36a32c72d5124c3d1e10061b0688325644efffa650592'
subprocess.run([sys.executable,str(D/'apply_archive_projection.py'),str(o/'serving.blood'),str(o/'serving.blood')],check=True)
o=d/'ibd';o.mkdir();shutil.copyfile(P/'peer-ibd-session/session/session.blood',o/'session.blood')
assert sha(o/'session.blood')=='2644220e96497a42639d895051bbe432cb6f268d105154fae12a2265b83bdce9'
(o/'package.blood').write_text('Package{name:"kaspa_peer_ibd_session",src:".",caps:[],deps:[Dep{name:"kaspa_peer_block_body_transport"},Dep{name:"kaspa_peer_header_transport"}]}\n')
o=d/'renegotiation';o.mkdir()
for f in D.glob('*.blood'):shutil.copyfile(f,o/f.name)
w=d/'workspace.blood';w.write_text(w.read_text().replace('"adapter"]','"adapter","blockserving","ibd","renegotiation"]'))
pins={str(f.relative_to(d)):sha(f)for f in sorted(d.rglob('*.blood'))}
(d/'RENEGOTIATION-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n');print('renegotiation stage',len(pins),'sources')
