#!/usr/bin/env python3
"""Adapt exact independent original p206 ordinary oracle to p602->657.
Original canonical bodies only on producer / local ancestor supplement;
no generated substitute for actually received transcript."""
from pathlib import Path
import hashlib
H=Path(__file__).resolve().parent;P=H.parent
p=P/'archive-ibd-witness-loopback/generate.py';assert hashlib.sha256(p.read_bytes()).hexdigest()=='5cae40d5e2f572f28ff5242c0ceaa3aa7bbe69300b558347140d96974a726aac'
s=p.read_text()
def sub(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
sub('LOW=206;HIGH=320;HIST_SINK=1199;ROUTE=77;CHUNK=24;ACOUNT=1200','LOW=602;HIGH=657;HIST_SINK=1199;ROUTE=78;CHUNK=24;ACOUNT=1200')
sub('assert len(chain)==42','assert len(chain)==20')
sub('len(order)==115 and len(set(order))==115','len(order)==55 and len(set(order))==55')
sub('assert len(events)==139, len(events)','assert len(events)==70,len(events)')
sub('history=[0,206]','history=[0,206,402,602]')
sub('header_chunks=[24,24,24,24,19],body_batches=[99,16]','header_chunks=[24,24,7],body_batches=[55]')
sub("    pin_text='namespace kaspa.archive_ibd_wire\\n'","""    # Exact local original body complement, prior to the authenticated point.
    # The received range covers every original row603..657, no overlap.
    assert sorted(order)==list(range(603,658)) and past[LOW]==set(range(603))
    local=b'KBLOC602'+le(602)
    for i in range(1,603):
        txs=rows[i]['transactions'];fulls=[hashlib.blake2b(txpre(t),key=b'TransactionHash',digest_size=32).digest()for t in txs]
        assert merkle(fulls)==h(hs[i]['hashMerkleRoot'])
        b=smt.pack('BlockBodyMessage',' '.join('transactions {'+encode_tx(t)+'}'for t in txs),pro)
        assert 0<len(b)<65536;local+=le(i)+le(len(b))+b
    prior=P/'archive-p602-proof-state-loopback/ACTUAL-P602-BUNDLE.json'
    captured=json.loads(prior.read_text())
    assert sha(prior.read_bytes()).hex()=='1b732109a64d0a67a89e417efc702074c3a4d9b08255afe0a8caf8079a995d2b' and captured['cases'][0]['review'] and captured['cases'][0]['events']==263
    prior_pin=h('bf4c02ce46d1562b36bd55c38a1588352cb9f1c283004c876ab62ca2fe085aeb')
    prior_events=[dict(direction='recv'if d else 'send',wire_bytes=len(h(w)),wire_sha256=sha(h(w)).hex())for d,w in captured['cases'][0]['actual']]
    combined=prior_events+events;assert len(combined)==333
    record=b'KBP6ORD1'+prior_pin+plan_pin+ids[LOW]+ids[HIGH]+le(len(combined))
    for e in combined:record+=bytes([e['direction']=='recv'])+le(e['wire_bytes'])+h(e['wire_sha256'])
    composite=sha(record)
    receipt.update(local_pin=sha(local).hex(),local_bytes=len(local),local_rows=602,prior_snapshot_transcript=prior_pin.hex(),prior_capture_sha=sha(prior.read_bytes()).hex(),combined_events=333,combined_pin=composite.hex(),point_root=hs[LOW]['utxoCommitment'],point_sequence=hs[LOW]['acceptedIdMerkleRoot'],high_root=hs[HIGH]['utxoCommitment'],high_sequence=hs[HIGH]['acceptedIdMerkleRoot'])
    pin_text='namespace kaspa.archive_p602_ordinary\\n'""")
sub("('plan_sha',plan_pin)])","('plan_sha',plan_pin),('local_sha',sha(local)),('combined_sha',composite)])")
sub("(o.emit/'producer-bodies.bin').write_bytes(bodyfile)","(o.emit/'producer-bodies.bin').write_bytes(bodyfile);(o.emit/'local602.bin').write_bytes(local)")
sub("actual selected chain42 incl p206; 115 identified range headers/bodies; 5 locator responses, five 24/24/24/24/19 chunks, 99+16 bodies; 139 application frames","actual selected chain20 incl p602; 55 identified range headers/bodies; three locator responses, 24/24/7 chunks,55 bodies; 70 application frames")
exec(compile(s,str(p),'exec'),{'__file__':str(H/'generate.py'),'__name__':'__main__'})
