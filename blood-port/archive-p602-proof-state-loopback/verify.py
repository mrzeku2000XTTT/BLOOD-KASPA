"""Strict source pin, native compilation, explicit privacy and actual isolated
p602 same-stream peer proof+body-state crypto review."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--capture',type=Path);a.add_argument('--receipt',type=Path);a.add_argument('--multi-input',type=Path);o=a.parse_args()
    helper=runpy.run_path(str(H/'stage.py'),run_name='p602_strict_stage');helper['sources'](o.write_pins)
    with tempfile.TemporaryDirectory(prefix='blood-p602-bundle-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
        t=Path(t);w=t/'ws';w.mkdir();i=t/'inputs';run=t/'run';run.mkdir()
        args=[sys.executable,str(H/'generate.py'),'--emit',str(i)]
        if o.multi_input:args+=['--multi-input',str(o.multi_input)]
        subprocess.run(args,check=True,timeout=600);helper['stage'](w,o.write_pins)
        cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
        def step(args):
            r=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(r.stdout+r.stderr).replace(str(w),'<fixture-workspace>');print(out.strip(),flush=True)
            assert r.returncode==0,(args,out);checks.append(dict(command=args,rc=r.returncode,output=out.strip()))
        for n in ('common','client','server'):step(['check',n]);step(['lint',n])
        rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"common"','"common","probe"'))
        (rogue/'package.blood').write_text('Package{name:"kaspa_p602_probe",src:".",caps:[],deps:[Dep{name:"kaspa_archive_p602_bundle"}]}\n')
        probes=[('prepared','pub fn fake(p:kaspa.archive_p602_bundle.Prepared)->Vec<Vec<u8>>{p.headers.clone()}','sealed_field_read'),('review','pub fn fake(r:kaspa.archive_p602_bundle.Report)->kaspa.archive_p602_bundle.Review{kaspa.archive_p602_bundle.Review{report:r}}','privacy_violation'),('consumer','pub fn fake(mut p:kaspa.archive_p602_bundle.Consumer){p.review=.None}','sealed_field_write')]
        for name,body,witness in probes:
            (rogue/'probe.blood').write_text('namespace external.forgery\n'+body+'\n')
            r=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr
            assert r.returncode!=0 and witness in out,(name,out)
            checks.append(dict(command=['external_privacy',name],rc=r.returncode,expected_denial=witness,output=out.strip()));print('external privacy refused',name,flush=True)
        manifest.write_text(text);shutil.rmtree(rogue)
        step(['test','common','--engine','vm','--timeout','180'])
        if not o.native:return
        step(['test','common','--engine','native','--timeout','180'])
        server=t/'server';client=t/'client'
        for target,path in [('kaspa.archive_p602_client.main',client),('kaspa.archive_p602_server.main',server)]:subprocess.run(cmd+['build',target,'--release','-o',str(path)],cwd=w,check=True,timeout=600)
        assert o.capture and o.receipt
        subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(H/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--server',str(server),'--client',str(client),'--inputs',str(i),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=H,check=True,timeout=900)
        r=json.loads(o.receipt.read_text());r.update(compiler='Blood 0.0.22',checks=checks,source_manifest_sha256=sha((H/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((H/'STAGED-SHA256.txt').read_bytes()),fixture_manifest_sha256=sha((H/'FIXTURES.json').read_bytes()))
        o.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()
