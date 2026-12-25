import pathlib,sys,subprocess,hashlib,json,shutil
D=pathlib.Path(__file__).resolve().parent;L=D.parent/'next-tn10-tx-relay-peer-selection';d=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(L/'stage.py'),str(d)],check=True)
p=json.loads((d/'PEER-SELECTION-STAGE.json').read_text())
assert p['peerselection/peer_selection.blood']=='65f42e3cb9131307db2151109486bbe30e1627e9465f60d8463eb1210d1af055'
for name in ['tests.blood','vectors.blood']:(d/'peerselection'/name).unlink()
w=d/'workspace.blood';w.write_text(w.read_text().replace('"peerselection"],','"peerselection","txserving"],'))
out=d/'txserving';out.mkdir()
for f in D.glob('*.blood'):shutil.copyfile(f,out/f.name)
pins={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(d.rglob('*.blood'))}
(d/'TX-SERVING-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n')
print('tx serving staged',len(pins),'sources')
