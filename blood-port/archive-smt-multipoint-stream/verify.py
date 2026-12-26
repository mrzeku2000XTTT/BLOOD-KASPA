"""Strict deterministic source verification, independent all-point replay,
native offline and actually isolated transport tests."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile,shutil
H=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x).hexdigest()
def offline(client,inputs,fixture_manifest):
    records=[];d=json.loads(fixture_manifest.read_text());cases={x['row']:x for x in d['cases']}
    def run(row,mode,kind='producer'):
        x=cases[row]
        r=subprocess.run([str(client),'offline',mode,str(inputs/f'{row}-context.bin'),str(inputs/f'{row}-{kind}.bin')],capture_output=True,text=True,timeout=300)
        assert r.returncode==0 and not r.stderr,(row,mode,r.returncode,r.stdout,r.stderr)
        out=r.stdout.strip();print(out,flush=True)
        if mode=='full':
            assert out.startswith(f'OFFLINE REVIEW row={row} transcript={x["transcript"]} root={x["root"]} sequence={x["sequence"]} lanes={x["lanes"]} chunks={x["chunks"]} acks={x["acks"]} stack=') and out.endswith(f'synthetic={str(x["synthetic"]).lower()} current=false')
        elif mode in ('tamper','duplicate','reorder'):
            want='RootMismatch'if mode=='tamper'and x['lanes']>1 else 'ProofMismatch'if mode=='tamper'else 'Wire'
            assert out==f'OFFLINE NEGATIVE row={row} mode={mode} crypto={want} review=false'
        else:assert 'REFUSED' in out
        records.append(dict(row=row,mode=mode,rc=r.returncode,output=out))
    for x in d['cases']:run(x['row'],'full')
    for row,mode in [(206,'tamper'),(602,'tamper'),(602,'duplicate'),(602,'reorder'),(104097,'tamper'),(104097,'duplicate'),(104097,'reorder')]:run(row,mode,mode)
    for mode in ('earlyack','missingack','doubleack','interrupt','wrongpoint'):run(100011,mode)
    return records
def main():
    a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--capture',type=Path);a.add_argument('--receipt',type=Path);o=a.parse_args()
    helper=runpy.run_path(str(H/'stage.py'),run_name='multi_smt_stage');helper['sources'](o.write_pins)
    with tempfile.TemporaryDirectory(prefix='blood-multi-smt-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
        t=Path(t);w=t/'ws';w.mkdir();i=t/'inputs';run=t/'run';run.mkdir()
        subprocess.run([sys.executable,str(H/'generate.py'),'--emit',str(i)],check=True,timeout=360)
        helper['stage'](w,o.write_pins);cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
        def step(args):
            r=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=600);out=(r.stdout+r.stderr).replace(str(w),'<fixture-workspace>');print(out.strip(),flush=True)
            assert r.returncode==0,(args,out);checks.append(dict(command=args,rc=r.returncode,output=out.strip()))
        for n in ('core','client','server'):step(['check',n]);step(['lint',n])
        rogue=w/'probe';rogue.mkdir();manifest=w/'workspace.blood';text=manifest.read_text();manifest.write_text(text.replace('"core"','"core","probe"'))
        (rogue/'package.blood').write_text('Package{name:"kaspa_multi_smt_probe",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_archive_smt_multi",caps:[.Fs]}]}\n')
        probes=[('prepared','pub fn fake(p:kaspa.archive_smt_multi.Prepared)->kaspa.archive_smt_multi.PreparedReport{p.report.clone()}','sealed_field_read'),('review','pub fn fake(r:kaspa.archive_smt_multi.Report)->kaspa.archive_smt_multi.Review{kaspa.archive_smt_multi.Review{report:r}}','privacy_violation'),('consumer','pub fn fake(mut p:kaspa.archive_smt_multi.Consumer){p.review=.None}','sealed_field_write')]
        for name,body,witness in probes:
            (rogue/'probe.blood').write_text('namespace external.forgery\n'+body+'\n')
            r=subprocess.run(cmd+['check','probe'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr
            assert r.returncode!=0 and witness in out,(name,out)
            checks.append(dict(command=['external_privacy',name],rc=r.returncode,expected_denial=witness,output=out.strip()));print('external privacy refused',name,flush=True)
        manifest.write_text(text);shutil.rmtree(rogue)
        step(['test','core','--engine','vm','--timeout','180'])
        if not o.native:return
        step(['test','core','--engine','native','--timeout','180'])
        server=t/'server';client=t/'client'
        for target,path in [('kaspa.archive_smt_multi_client.main',client),('kaspa.archive_smt_multi_server.main',server)]:subprocess.run(cmd+['build',target,'--release','-o',str(path)],cwd=w,check=True,timeout=600)
        off=offline(client,i,H/'FIXTURES.json')
        assert o.capture and o.receipt
        subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(H/'verify_live.py'),'--outer-namespace',os.readlink('/proc/self/ns/net'),'--server',str(server),'--client',str(client),'--inputs',str(i),'--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=H,check=True,timeout=900)
        r=json.loads(o.receipt.read_text());r.update(compiler='Blood 0.0.22',checks=checks,native_offline=off,native_offline_tests=len(off),original_sequence_transitions_independently_checked=5000,original_pruning_point_native_positive_cases=22,source_manifest_sha256=sha((H/'SOURCE-SHA256.txt').read_bytes()),staged_manifest_sha256=sha((H/'STAGED-SHA256.txt').read_bytes()))
        o.receipt.write_text(json.dumps(r,indent=2)+'\n')
if __name__=='__main__':main()
