import pathlib,sys,subprocess,hashlib,json,shutil
D=pathlib.Path(__file__).resolve().parent;L=D.parent/'next-tn10-tx-relay-request-lifecycle';d=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(L/'stage.py'),str(d)],check=True)
p=json.loads((d/'REQUEST-LIFE-STAGE.json').read_text());assert p['lifecycle/lifecycle.blood']=='6a31788ae92372d89c79f7d4322289c099c2cd6f52a88936610fe6bb6e3a7c02'
for name in ['tests.blood','vectors.blood']:(d/'lifecycle'/name).unlink()
w=d/'workspace.blood';w.write_text(w.read_text().replace('"lifecycle"],','"lifecycle","peerselection"],'))
out=d/'peerselection';out.mkdir()
for f in D.glob('*.blood'):shutil.copyfile(f,out/f.name)
pins={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(d.rglob('*.blood'))}
(d/'PEER-SELECTION-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n')
print('peer selection staged',len(pins),'sources')
