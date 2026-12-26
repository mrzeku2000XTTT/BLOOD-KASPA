#!/usr/bin/env python3
"""Exact source/stage, native independent actor build, isolated actual wire."""
from pathlib import Path
import argparse,hashlib,json,os,runpy,subprocess,sys,tempfile
H=Path(__file__).resolve().parent;sys.dont_write_bytecode=True
sha=lambda x:hashlib.sha256(x).hexdigest()
def main():
    a=argparse.ArgumentParser();a.add_argument('--blood',type=Path,required=True);a.add_argument('--write-pins',action='store_true');a.add_argument('--native',action='store_true');a.add_argument('--capture',type=Path);a.add_argument('--receipt',type=Path)
    o=a.parse_args()
    stage=runpy.run_path(str(H/'stage.py'),run_name='smt_strict_stage');stage['sources'](o.write_pins)
    with tempfile.TemporaryDirectory(prefix='archive-smt-actual-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
        t=Path(t);w=t/'ws';w.mkdir();inputs=t/'inputs';run=t/'run';run.mkdir()
        subprocess.run([sys.executable,str(H/'generate.py'),'--emit',str(inputs)],check=True,timeout=180)
        stage['stage'](w,o.write_pins)
        cmd=[str(o.blood.resolve(strict=True)),'--db',str(t/'db')];checks=[]
        def verify(args):
            r=subprocess.run(cmd+args,cwd=w,capture_output=True,text=True,timeout=360);out=(r.stdout+r.stderr).replace(str(w),'<fixture-workspace>')
            print(out.strip(),flush=True);assert r.returncode==0,(args,out);checks.append(dict(command=args,rc=r.returncode,output=out.strip()))
        for n in ('common','server','client'):verify(['check',n]);verify(['lint',n])
        rogue=w/'rogue';rogue.mkdir();manifest=w/'workspace.blood';original=manifest.read_text()
        (rogue/'package.blood').write_text('Package{name:"archive_smt_rogue",src:".",caps:[],deps:[Dep{name:"kaspa_archive_smt_wire"},Dep{name:"kaspa_scalable_pruning_proof_context"},Dep{name:"kaspa_kip21_smt_proof_stream"}]}\n')
        manifest.write_text(original.replace('"common"','"common","rogue"'))
        probes=[
            ('forged_review','namespace external.forgery\npub fn fake(r:kaspa.archive_smt_wire.ReceiptReport,s:kaspa.scalable_proof.ReceivedSmt)->kaspa.archive_smt_wire.Review{kaspa.archive_smt_wire.Review{report:r,state:s,frames:[]}}\n','privacy_violation'),
            ('forged_anchor','namespace external.forgery\npub fn fake(r:kaspa.scalable_proof.ArchiveSmtTransportAnchorReport,a:kaspa.kip21_smt.Anchor)->kaspa.scalable_proof.ArchiveSmtTransportAnchor{kaspa.scalable_proof.ArchiveSmtTransportAnchor{anchor:a,report:r}}\n','privacy_violation'),
            ('sealed_prepared','namespace external.forgery\npub fn fake(p:kaspa.archive_smt_wire.Prepared)->Vec<u8>{p.data.clone()}\n','sealed_field_read'),
        ]
        for label,code,witness in probes:
            (rogue/'probe.blood').write_text(code)
            r=subprocess.run(cmd+['check','rogue'],cwd=w,capture_output=True,text=True,timeout=180);out=r.stdout+r.stderr
            assert r.returncode!=0 and witness in out,(label,out)
            print('external privacy refused',label,flush=True);checks.append(dict(command=['external_privacy',label],rc=r.returncode,expected_denial=witness,output=out.strip()))
        manifest.write_text(original);__import__('shutil').rmtree(rogue)
        verify(['test','common','--engine','vm','--timeout','180'])
        if not o.native:return
        verify(['test','common','--engine','native','--timeout','180'])
        server=t/'server';client=t/'client'
        for target,out in [('kaspa.archive_smt_server.main',server),('kaspa.archive_smt_client.main',client)]:
            subprocess.run(cmd+['build',target,'--release','-o',str(out)],cwd=w,check=True,timeout=600)
        j=json.load(open(H/'FIXTURES.json'))
        # Consumer binary and inputs exclude complete original reconstructed
        # metadata/lane bytes. The producer-only witness supplies actual wire.
        helper=runpy.run_path(str(H.parent/'archive-ibd-witness-loopback/verify_live.py'),run_name='wire_helper')
        inputs_bytes=[client.read_bytes(),(inputs/'archive.bin').read_bytes(),(inputs/'prior-proof-state.bin').read_bytes()]
        for e in j['events']['full'][1:]:
            raw=bytes.fromhex(e['wire_hex']);_,_,_,payload=helper['envelope'](raw)
            assert all(raw not in x and payload not in x for x in inputs_bytes)
        assert o.receipt and o.capture
        subprocess.run(['unshare','--user','--map-root-user','--net','--pid','--fork','--kill-child=KILL',sys.executable,str(H/'verify_live.py'),
            '--outer-namespace',os.readlink('/proc/self/ns/net'),'--server',str(server),'--client',str(client),'--inputs',str(inputs),
            '--run-root',str(run),'--receipt',str(o.receipt.resolve()),'--capture',str(o.capture.resolve())],cwd=H,check=True,timeout=1200)
        v=json.load(open(o.receipt));v.update(compiler='Blood 0.0.22',checks=checks,source_manifest_sha256=sha((H/'SOURCE-SHA256.txt').read_bytes()),
            staged_manifest_sha256=sha((H/'STAGED-SHA256.txt').read_bytes()),consumer_input_and_binary_exclude_complete_original_smt_wire_and_payload=True)
        o.receipt.write_text(json.dumps(v,indent=2)+'\n')
if __name__=='__main__':main()
