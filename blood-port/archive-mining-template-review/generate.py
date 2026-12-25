#!/usr/bin/env python3
"""Independent original Go-reference receipt for an archived template-like
block; derive real fee rewards and canonical header/body. No new PoW,
nonce search, miner data, signature generation, live RPC or submission."""
from pathlib import Path
import hashlib,gzip,json,struct,sys,runpy,copy,argparse,re
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def read(p,want=None):
    b=p.read_bytes()
    if want:assert sha(b)==want,p
    return b
def put(path,t,check):
    if check:assert path.read_text()==t,path
    else:path.write_text(t)
def arr(b):return '['+','.join(str(x)for x in b)+']'
def hx(b):return 'from_hex(b"'+b.hex()+'")'
def main():
    a=argparse.ArgumentParser();a.add_argument('--check',action='store_true');o=a.parse_args()
    refs={x:sha(read(R/x))for x in ['mining/src/block_template/builder.rs','mining/src/block_template/policy.rs','mining/src/template_limits_tests.rs',
        'consensus/src/pipeline/virtual_processor/processor.rs','consensus/src/pipeline/virtual_processor/utxo_validation.rs','consensus/src/processes/coinbase.rs',
        'consensus/core/src/block.rs','consensus/core/src/merkle.rs','consensus/core/src/constants.rs','consensus/core/src/hashing/header.rs','consensus/core/src/hashing/tx.rs']}
    receipt=json.loads(read(P/'archive-continuous-pruning-advance/source-receipt.json','4762984fef597e4da727ad6e9030e847af9e81b4b75e97a8fe5c67ad210ccdce'))
    archive=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
    assert sha(archive.read_bytes())==receipt['source_sha256']=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
    with gzip.open(archive,'rt') as f:conf=json.loads(next(f));rows=[json.loads(next(f))for _ in range(658)]
    assert conf['skip_proof_of_work'] and conf['block_mass_limits']==dict(storage=500000,compute=500000,transient=1000000) and conf['block_lane_limits']==dict(lanes_per_block=50,gas_per_lane=1000000000)
    oracle=runpy.run_path(str(P/'historical-transaction-replay-later/generate_vectors.py'),run_name='mining_fixture_oracle')
    body,hb,full,tid,txhash=(oracle[k]for k in ('body','hb','full','tid','txhash'))
    # Independent actual existing public signatures and full previous state
    # root per step through row645; no new transaction or proof generation.
    steps,states,order,stats=oracle['replay']('Custom450',rows,645,645,{645},None)
    s=steps[645];h=rows[645]['header'];f=receipt['frames'][645-321]
    assert s['merges']==f['merges']==[644,641,643,642] and s['root'].hex()==f['root']==h['utxoCommitment']
    assert s['row_count']==1073 and s['accepted']==4 and s['declined']==0 and s['fees']==6
    merge_fees=[x['fees']for x in s['sources']];candidate_fees=[x['fee']for x in s['own']]
    selected=rows[s['selected']]['header'];assert f['selected']==644
    cb=rows[645]['transactions'][0];oldp=bytes.fromhex(cb['payload']);bl,sub,ver,size=struct.unpack_from('<QQHB',oldp)
    assert conf['deflationary_phase_daa_score']==conf['crescendo_activation']==0 and conf['blockrate']['target_time_per_block']==1000
    table=re.search(r'const SUBSIDY_BY_MONTH_TABLE: \[u64; 426\] = \[(.*?)\];', (R/'consensus/src/processes/coinbase.rs').read_text(),re.S)
    subsidy=int(re.findall(r'\d+',table[1])[h['daaScore']//2629800]);assert sub==subsidy==44000000000 and bl==h['blueScore']
    # Construct independent exact coinbase outputs from actual prior source
    # payload scripts and independently reconstructed accepted fees.
    outputs=[]
    for row,fee in zip(s['merges'],merge_fees):
        p=bytes.fromhex(rows[row]['transactions'][0]['payload']);b,sub,ver,size=struct.unpack_from('<QQHB',p)
        assert sub==subsidy
        outputs.append(dict(value=sub+fee,scriptPublicKey=ver.to_bytes(2,'big').hex()+p[19:19+size].hex(),covenant=None))
    assert [x['value']for x in outputs]==[44000000000+v for v in merge_fees]
    new_cb=dict(version=1,inputs=[],outputs=outputs,lockTime=0,subnetworkId='01'+'00'*19,gas=0,
        payload=(struct.pack('<QQ',h['blueScore'],subsidy)+oldp[16:]).hex(),storageMass=0)
    assert full(new_cb)==full(cb) and tid(new_cb)==tid(cb) and txhash(new_cb)==txhash(cb)
    txs=[new_cb]+rows[645]['transactions'][1:]
    merkle=body['merkle']([txhash(t)for t in txs]);assert merkle.hex()==h['hashMerkleRoot']
    frozen=max(f['pmt']+1,h['timestamp']);assert h['nonce']==0 and frozen==h['timestamp'] and h['version']==2
    new_header=copy.deepcopy(h);new_header.update(hashMerkleRoot=merkle.hex(),acceptedIdMerkleRoot=f['sequence'],utxoCommitment=s['root'].hex(),timestamp=frozen,bits=f['bits'],nonce=0,daaScore=f['daa'])
    pre=hb(new_header);assert pre==hb(h) and body['blake'](pre,b'BlockHash').hex()==h['hash'] # original identity only
    # Original source transaction masses, separate from accepted mergeset.
    orig_masses=body['sums'](txs)
    assert orig_masses==[s['own'][0]['compute'],s['own'][0]['transient'],s['own'][0]['storage']]
    def inspection(row):
        b=rows[row];h=b['header'];f=receipt['frames'][row-321];sp=rows[f['selected']]['header'];tt=b['transactions']
        assert body['merkle']([txhash(t)for t in tt]).hex()==h['hashMerkleRoot'] and body['blake'](hb(h),b'BlockHash').hex()==h['hash']
        return dict(row=row,id=h['hash'],parent=sp['hash'],parent_row=f['selected'],parent_timestamp=sp['timestamp'],parent_daa=sp['daaScore'],pmt=f['pmt'],timestamp=h['timestamp'],bits=f['bits'],daa=f['daa'],blue_score=h['blueScore'],blue_work=h['blueWork'],
               root=f['root'],sequence=f['sequence'],merkle=h['hashMerkleRoot'],pruning=h['pruningPoint'],parents=len(h['parentsByLevel']),count=f['count'],tx_count=len(tt),masses=body['sums'](tt))
    inspections=[inspection(row)for row in (641,645,657)]
    result=dict(reference_sha256=refs,archive_sha256=receipt['source_sha256'],prior_receipt_sha256=sha(read(P/'archive-continuous-pruning-advance/source-receipt.json')),
       prior_fixture_sha256='7a70093d3473148bee33e39a199eb6b0971bc00e7f93c691ff760d6bdd63b951',
       independent_signature_and_root_oracle=stats,inspections=inspections,source_row=645,source_nonce=0,own_fees=candidate_fees,mergeset_fees=merge_fees,coinbase_values=[x['value']for x in outputs],
       original_contextual_mergeset_masses=s['masses'],original_body_masses=orig_masses,canonical_header=pre.hex(),canonical_transactions=[full(t).hex()for t in txs],
       ids=[tid(t).hex()for t in txs],full_hashes=[txhash(t).hex()for t in txs],no_pow_search=True,archive_only=True)
    put(H/'fixture-manifest.json',json.dumps(result,indent=2)+'\n',o.check)
    lines=['namespace kaspa.archive_template','priv fn from_hex(s:[u8])->Vec<u8>{let b:Vec<u8>=[];for i in 0..s.len()/2{let a=s[2*i];let c=s[2*i+1];b.push((if a>=97{a-87}else{a-48})*16+(if c>=97{c-87}else{c-48}))};move b}',
      'test "vm new current template authority is unavailable" {assert request_current_template() is .Err(.UnavailableCurrent)}',
      'test "native exact original archival nonce-zero template reconstruction and tamper tests" {',
      '    let .Some(seed)=kaspa.genesis_bootstrap.bootstrap(.Devnet) else{assert false;return}',
      '    let .Ok(headers)=kaspa.archive_pruning.open_original(kaspa.archive_pruning.full_source()) else{assert false;return}',
      '    let src=kaspa.archive_advance.fixture()',
      '    let .Ok(p)=kaspa.archive_advance.replay(seed,src,headers) else{assert false;return}']
    for q in inspections:
        lines += [f'    let .Ok(original)=inspect_original(p,{q["row"]},src[{q["row"]-1}]) else{{assert false;return}}','    let e=evidence(original)',
          f'    assert e.row=={q["row"]} && e.id=={hx(bytes.fromhex(q["id"]))} && e.selected_parent=={hx(bytes.fromhex(q["parent"]))} && e.selected_row=={q["parent_row"]}',
          f'    assert e.selected_timestamp=={q["parent_timestamp"]} && e.selected_daa=={q["parent_daa"]} && e.pmt=={q["pmt"]} && e.timestamp=={q["timestamp"]}',
          f'    assert e.bits=={q["bits"]} && e.daa=={q["daa"]} && e.blue_score=={q["blue_score"]} && e.blue_work=={hx(bytes.fromhex(q["blue_work"]))}',
          f'    assert e.utxo_root=={hx(bytes.fromhex(q["root"]))} && e.accepted_sequence=={hx(bytes.fromhex(q["sequence"]))} && e.merkle_root=={hx(bytes.fromhex(q["merkle"]))}',
          f'    assert e.pruning_point=={hx(bytes.fromhex(q["pruning"]))} && e.parent_levels=={q["parents"]} && e.state_rows=={q["count"]} && e.transactions=={q["tx_count"]}',
          f'    assert e.own_body_masses.compute=={q["masses"][0]} && e.own_body_masses.transient=={q["masses"][1]} && e.own_body_masses.storage_commitment=={q["masses"][2]}',
          '    assert e.native_archival_context && e.skip_pow_archive && !e.live_admission_allowed && e.source_nonce==0 && e.header_version==2']
    lines += ['    let .Ok(t)=construct_original645(p,src[644]) else{assert false;return}','    let r=receipt(t)',
      f'    assert r.coinbase_values=={arr(result["coinbase_values"])} && r.candidate_fees=={arr(candidate_fees)} && r.mergeset_fees=={arr(merge_fees)}',
      f'    assert r.coinbase_id=={hx(tid(new_cb))} && r.coinbase_full_hash=={hx(txhash(new_cb))}',
      f'    assert r.canonical_header=={hx(pre)} && r.canonical_header==src[644].header_preimage',
      f'    assert r.canonical_transactions==[{",".join(hx(full(t))for t in txs)}]',
      f'    assert r.ids==[{",".join(hx(tid(t))for t in txs)}] && r.full_hashes==[{",".join(hx(txhash(t))for t in txs)}]',
      '    assert r.construction_matches_original && r.template_nonce==0 && !r.performed_pow_search && !r.has_red_reward && !r.live_admission_allowed',
      '    assert validate_review(t,r.canonical_header,r.canonical_transactions) is .Ok',
      '    let wrong=r.canonical_header.clone();wrong[wrong.len()-1]^=1;assert validate_review(t,wrong,r.canonical_transactions) is .Err(.OriginalMismatch)',
      '    let tx=r.canonical_transactions.clone();tx[0][0]^=1;assert validate_review(t,r.canonical_header,tx) is .Err(.OriginalMismatch)',
      '    let tx=r.canonical_transactions.clone();let v=tx[0].clone();tx[0]=tx[1].clone();tx[1]=v;assert validate_review(t,r.canonical_header,tx) is .Err(.OriginalMismatch)',
      '    let source=src[644].clone();source.header_preimage[0]^=1;assert construct_original645(p,source) is .Err(.Header)',
      '    let source=src[644].clone();source.body_wire[0]^=1;assert construct_original645(p,source) is .Err(.Body)',
      '    assert inspect_original(p,645,src[656]) is .Err(.Context) && construct_original645(p,src[656]) is .Err(.Context)',
      '    assert inspect_original(p,658,src[656]) is .Err(.Scope) && request_current_template() is .Err(.UnavailableCurrent)','}']
    put(H/'tests.blood','\n'.join(lines)+'\n',o.check)
    print('Exact original template row645, separate candidate fees',candidate_fees,'mergeset fees',merge_fees,'body masses',orig_masses,'header bytes',len(pre),flush=True)
if __name__=='__main__':main()
