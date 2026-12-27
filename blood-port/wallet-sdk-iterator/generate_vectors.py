#!/usr/bin/env python3
"""Generate source-derived deterministic checks from a queue model independent of the Blood code."""
from collections import deque
import random,json,hashlib,sys
from pathlib import Path
H=Path(__file__).resolve().parent
rows=lambda seq:'['+','.join(map(str,seq))+']'
def parts(id):
    # Seeds 1-4, 9-12 ... share outpoint; marker and covenant flag deliberately differ.
    key=(id-1)//4
    return ((key//3),key%3,id%4==0)
def intake(s,p):
    return [deque(),deque(),deque(p),deque(s),{parts(i)[:2] for i in p}]
def poll(x):
    for idx,q in enumerate(x[:4]):
        while q:
            r=q.popleft();a,b,c=parts(r)
            if not c and (idx!=3 or (a,b) not in x[4]):return r
    return 0
def case(s,p,ops):
    x=intake(s,p);exp=[];lines=[f'let x=intake(seq({rows(s)}),seq({rows(p)}))']
    for op,v in ops:
        if op=='stash':
            lines.append(f'stash(mut x,seq({rows(v)}))');x[0].extend(v)
        elif op=='stage':
            lines.append(f'start_stage(mut x,seq({rows(v)}))');x[1]=deque(v)
        else:
            got=[poll(x) for _ in range(v)];exp+=got;lines.append(f'assert trace(mut x,{v})=={rows(got)}')
    return lines,exp
cases=[('interleaved all queues and identity',
        [1,2,5,9,13,17,24,25,33],[3,8,9,10],
        [('stash',[4,34,35]),('stage',[16,31,29]),('poll',1),('stash',[36,32]),('poll',12),('stage',[13]),('stash',[41]),('poll',5)]),
       ('late stash and stage after exhaustion',[],[],[('poll',3),('stage',[4,8,12]),('poll',1),('stash',[2,1]),('poll',1),('stage',[19,29]),('stage',[23]),('poll',6)]),
       ('priority covenant suppresses same source outpoint',[3,7,15],[4,8,12],[('poll',8)]),
       ('priority duplicates are preserved but excluded from source',[1,2,3,9,10,11,13],[1,1,3],[('poll',12)]),
       ('same ID different index or last hash byte',[3,5,9,13,17,21,25,29,33,37,41,45],[2,14,30],[('poll',16)])]
for seed in range(20):
    r=random.Random(0xB100D+seed)
    def entries(n):return [r.randrange(1,61) for _ in range(n)]
    s,p=entries(14),entries(7)
    ops=[('stash',entries(4)),('stage',entries(5)),('poll',3),('stash',entries(3)),('poll',4),
         ('stage',entries(3)),('poll',10),('stage',entries(2)),('poll',18),('poll',2)]
    cases.append((f'deterministic schedule {seed}',s,p,ops))
code=['''namespace kaspa.wallet_iterator
priv fn row(i:u64)->kaspa.utxostate.Record{
    let k=(i-1)/4;let id:Vec<u8>=[0u8;32].to_vec()
    id[31]=(k/3).to_u8()
    kaspa.utxostate.Record{tx_id:move id,index:(k%3).to_u32(),amount:i,script_version:0,script:[32,172],daa_score:i+100,coinbase:false,
        covenant_id:if i%4==0{.Some([7u8;32].to_vec())}else{.None}}
}
priv fn seq(ids:[u64])->Vec<kaspa.utxostate.Record>{
    let v:Vec<kaspa.utxostate.Record>=[];for i in ids{v.push(row(i))};move v
}
priv fn trace(mut c:Intake,n:u64)->Vec<u64>{
    let v:Vec<u64>=[];for i in 0..n{let _=i;let item=poll(mut c);if item is .Some(r){v.push(r.amount)}else{v.push(0)}}
    move v
}
test "mature snapshot is owned and preserves given order, including covenants" {
    let a=seq([8,3,1]);let c=snapshot(a);a[0].amount=88;a[1].tx_id[31]=255;a.push(row(99))
    let .Some(one)=next_row(mut c) else{assert false;return}
    let .Some(two)=next_row(mut c) else{assert false;return}
    let .Some(three)=next_row(mut c) else{assert false;return}
    assert one.amount==8&&one.covenant_id.is_some()&&two.amount==3&&two.tx_id[31]==0&&three.amount==1
    assert next_row(mut c) is .None
    assert next_row(mut c) is .None
}
test "all four source lanes return complete original records and never edit caller data" {
    let s=seq([7]);let p=seq([11]);let a=seq([15]);let b=seq([19])
    let x=intake(s,p);stash(mut x,a);start_stage(mut x,b)
    for i in [15u64,19u64,11u64,7u64]{
        let .Some(r)=poll(mut x) else{assert false;return};let c=row(i)
        assert r.tx_id==c.tx_id&&r.index==c.index&&r.amount==c.amount&&r.daa_score==c.daa_score&&r.script==c.script
    }
    assert poll(mut x) is .None
    assert s[0].amount==7&&p[0].amount==11&&a[0].amount==15&&b[0].amount==19
}
''']
records=[]
for name,s,p,ops in cases:
    lines,exp=case(s,p,ops);code+=['test "'+name+'" {\n    '+'\n    '.join(lines)+'\n}'];records.append(dict(name=name,source=s,priority=p,operations=ops,poll_results=exp))
out='\n'.join(code)+'\n'
records_out=json.dumps(dict(cases=records,polls=sum(len(r['poll_results'])for r in records)),separators=(',',':'))+'\n'
for path,expected in [(H/'iterator/iterator_tests.blood',out),(H/'trace-reference.json',records_out)]:
    if '--check' in sys.argv:
        assert path.read_text()==expected,path
    else:path.write_text(expected)
print(len(records),'traces,',sum(len(x['poll_results'])for x in records),'poll results')
