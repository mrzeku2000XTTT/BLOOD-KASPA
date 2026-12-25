import pathlib,sys,subprocess,hashlib,json,shutil
D=pathlib.Path(__file__).resolve().parent;R=D.parent/'next-tn10-relay-orphan-progression';d=pathlib.Path(sys.argv[1])
subprocess.run([sys.executable,str(R/'recovery_stage.py'),str(d)],check=True)
assert hashlib.sha256((d/'RECOVERED-STAGE.json').read_bytes()).hexdigest()=='5b056afd0dcc4314908c7743ccabe1dc39af54379934744602445c6560fb7b5b'
for name in ['tests.blood','vectors.blood']:(d/'orphan'/name).unlink()
p=d/'workspace.blood';p.write_text(p.read_text().replace('"orphan"],','"orphan","txrelay"],'))
out=d/'txrelay';out.mkdir()
for f in D.glob('*.blood'):shutil.copyfile(f,out/f.name)
pins={str(f.relative_to(d)):hashlib.sha256(f.read_bytes()).hexdigest()for f in sorted(d.rglob('*.blood'))}
(d/'TXRELAY-STAGE.json').write_text(json.dumps(pins,indent=2)+'\n')
print('tx relay staged',len(pins),'sources')
