import pathlib,sys,subprocess,hashlib,json,shutil
D=pathlib.Path(__file__).resolve().parent;R=D.parent/'next-tn10-tx-relay-progression';d=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(R/'stage.py'),str(d)],check=True)
p=json.loads((d/'TXRELAY-STAGE.json').read_text());assert p['txrelay/txrelay.blood']=='1bb6d744bfcec3b456e5c237bec6d978d3165d72c3faf57ebc0e754302ada7b5'
for name in ['tests.blood','vectors.blood']:(d/'txrelay'/name).unlink()
w=d/'workspace.blood';w.write_text(w.read_text().replace('"txrelay"],','"txrelay","lifecycle"],'))
out=d/'lifecycle';out.mkdir()
for f in D.glob('*.blood'):shutil.copyfile(f,out/f.name)
pins={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(d.rglob('*.blood'))}
(d/'REQUEST-LIFE-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n')
print('request lifecycle staged',len(pins),'sources')
