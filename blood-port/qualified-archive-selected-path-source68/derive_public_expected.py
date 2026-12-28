"""Derive exact tiny expected source only, from pinned public receipts. No target execution."""
import hashlib,json

def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(raw):return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)

def derive(context,prior):
    require(sha(context)=='f9a979ba652f1972ac7eb6bea7d4c3c2e31a3d79c073c3f14b96fef8165ec1c4' and git(context)=='b14843468c1e985ce5066b7682f455490814dba1','wrong public window receipt')
    require(sha(prior)=='27a7c61a97877f7970dd808e8164bcca378e98c712729c45cfa1755baab24f59' and git(prior)=='d7549912eb520440717e54ba3f4ffee902d56ad6','wrong prior actual native read receipt')
    ctx=json.loads(context);rec=json.loads(prior)
    require(rec['actual_native_processes']==34 and rec['query_disk_mutations']==0 and rec['verified_complete_state_rows']==665,'old read evidence scope')
    rows=ctx['source_rows'][:222]
    frames={x['row']:x for x in ctx['frames'][:222]}
    require(len(rows)==len(frames)==222 and sorted(frames)==list(range(1,223)),'source window bounds')
    genesis=bytes.fromhex(rows[0]['header_preimage'])[18:50]
    ids={0:genesis}
    for i,row in enumerate(rows,start=1):
        require(row['id']==frames[i]['id'],'source/record mismatch')
        ids[i]=bytes.fromhex(row['id'])
    require(all(len(i)==32 for i in ids.values()) and len(set(ids.values()))==223,'identity bounds')
    def path(n):
        reverse=[]
        while n:
            reverse.append(n);parent=frames[n]['window']['selected']
            require(0<=parent<n,'selected parent not strictly earlier')
            n=parent
        return [0]+reverse[::-1]
    def vector(h):
        b=bytes.fromhex(h);require(len(b)==32,'bad fixture identity length')
        return '['+','.join(str(v)+'u8'for v in b)+']'
    fields={'pin':'readIdentity','catalogue':'catalogue','source':'source','snapshot':'snapshot',
            'hash':'blockId','root':'root','sequence':'sequence','path':'path'}
    lines=['// Exact public fixture expectations; generated source only. All new tests UNRUN.','namespace kaspa.archiveindex']
    models=[]
    evidence=rec['read_identities']
    require(len(evidence)==3,'old read identity count')
    for revision,(row,height,w) in enumerate(zip([220,222,221],[71,72,72],evidence)):
        p=path(row);raw=b'KBAPATH1'+len(p).to_bytes(4,'little')+b''.join(ids[i]for i in p)
        require(len(p)==height+1 and p[1]==3 and p[-1]==row,'exact row order and height')
        require(w['revision']==revision and w['row']==row and ids[row].hex()==w['blockId'] and sha(raw)==w['path'],'source/prior actual receipt mismatch')
        require(w['archivalOnly'] and w['skipPow'] and not w['currentAdmissionAllowed'] and not w['currentSpendabilityKnown'],'invalid authority assumption')
        # Recompute informational historical read identity from exact old
        # receipt's field values. Never use this test-only constructor as authority.
        raw_pin=(b'KBAREAD1'+bytes.fromhex(w['catalogue'])+bytes.fromhex(w['source'])+
                 revision.to_bytes(8,'little')+row.to_bytes(4,'little')+
                 bytes.fromhex(w['blockId'])+bytes.fromhex(w['root'])+bytes.fromhex(w['sequence'])+
                 bytes.fromhex(w['path'])+w['utxos'].to_bytes(2,'little')+bytes.fromhex(w['snapshot']))
        require(sha(raw_pin)==w['readIdentity'],'old identity pin formula mismatch')
        args=[f'{k}:{vector(w[v])}'for k,v in fields.items()]
        args += [f'revision:{revision}',f'row:{row}',f'count:{w["utxos"]}']
        lines.append(f'priv fn historical_expected_identity_{revision}()->ReadIdentity{{ReadIdentity{{'+','.join(args)+'}}')
        lines.append(f'priv fn historical_expected_rows_{revision}()->Vec<u64>{{['+','.join(str(n)+'u64'for n in p)+']}')
        models.append({'row':row,'revision':revision,'height':height,'path_digest':w['path'],'read_identity':w['readIdentity'],'source':w['source'],'catalogue':w['catalogue'],'ordered_rows':p})
    a,b,c=evidence
    require(b['root']==c['root'] and b['sequence']==c['sequence'] and b['path']!=c['path'] and b['readIdentity']!=c['readIdentity'],'sibling controls')
    require(a['source']==b['source']==c['source'] and a['catalogue']==b['catalogue']==c['catalogue'],'immutable source identity')
    return ('\n'.join(lines)+'\n').encode(),models
