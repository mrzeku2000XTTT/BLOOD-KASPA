#!/usr/bin/env python3
from pathlib import Path
import hashlib,sys,re,shutil
H=Path(__file__).resolve().parent;P=H.parent
def pinned(p,h):
 raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==h,p;return raw.decode()
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
def main():
 root=Path(sys.argv[1]);assert (root/'archive-full-disk').is_dir() and (root/'joint').is_dir()
 dst=root/'full-address';dst.mkdir();shutil.copyfile(H/'package.blood',dst/'package.blood');shutil.copyfile(H/'adapter.blood',dst/'adapter.blood')
 s=pinned(P/'tn10-wallet-index-rpc/archive-index/index.blood','e11139f26f7132f1a49fbc632bf11112da5d97e9c67a88d71de1c70bb8ee0a6d')
 wallet=pinned(P/'wallet-readonly-context/wallet.blood','f2604c08f35e3a8ea6f64ed925864bccad5010cdc08f77b0043667cc29e5944e')
 # Avoid importing the whole older wallet/index dependency graph. Extract
 # exact publicly implemented address/script conversion core and restrict
 # namespace and visibility to this module, same supported templates.
 pure=wallet[wallet.index('pub struct WatchScript'):wallet.index('@derive(Copy,Eq)\npub enum Precision')]
 pure=pure.replace('pub struct WatchScript','priv struct WatchScript').replace('pub fn ','priv fn ').replace('n:Network,','').replace('prefix(n)','"kaspadev"')
 pure=pure.replace('.WrongNetwork','.InvalidAddress').replace('.UnsupportedScript','.InvalidAddress')
 (dst/'address_binding.blood').write_text('namespace kaspa.archive_address_index\n'+pure)
 start=s.index('pub fn bind(b:kaspa.historical_indexed.Bound')
 end=s.index('    let ordered:Vec<OrderedRow>=[];',start)
 s=s[:start]+'''priv fn assemble(row:u64,root:[u8],block:[u8;32],daa:u64,count:u64,raw:[kaspa.utxostate.Record])->Result<Index,Error>{
    if raw.len()>8192||raw.len()!=count||root.len()!=32{return .Err(.Bounds)}
'''+s[end:]
 s=once(s,'let total:u64=0;let daa=kaspa.historical_indexed.daa(b)','let total:u64=0')
 s=once(s,'    .Ok(Index{row:kaspa.historical_indexed.at(b),root:kaspa.historical_indexed.root(b),block:kaspa.historical_indexed.block_id(b),','    let root_copy:Vec<u8>=[];root_copy.push_bytes(root)\n    .Ok(Index{row:row,root:move root_copy,block:block,')
 s=once(s,'kaspa.wallet_readonly.script_for_address(.Devnet,address)','script_for_address(address)')
 s=once(s,'kaspa.wallet_readonly.address_for_script(.Devnet,s.version,s.script)','address_for_script(s.version,s.script)')
 # No direct public generic rows constructor or stale legacy binder; use
 # the same exact sorted index algorithms only through FullIndex authority.
 for name in ['summary','balances','page']:s=once(s,'pub fn '+name+'(','priv fn '+name+'(')
 (dst/'index.blood').write_text(s)
 # Native joint test overlay reuses original full proof and actual storage
 # recovery test intact, adding only address query calls. No prior edits.
 joint=root/'joint'
 pinned(joint/'native_tests.blood','602ef9ae02a2a3ee1b39016b49d5badbf6f30f04c41bda2e73f6f194e5abcce3')
 pinned(joint/'package.blood','d76ba17d85d2cd7ad9e35ebcfac62688c61b8cfcdc6c6f500321ea085478dacf')
 shutil.copyfile(H/'query_tests.blood',joint/'query_tests.blood')
 shutil.copyfile(H/'expected.blood',joint/'expected.blood')
 p=joint/'package.blood';s=p.read_text();s=once(s,'deps:[','deps:[Dep{name:"kaspa_full_archive_address_index",caps:[.Fs]},');p.write_text(s)
 t=joint/'native_tests.blood';s=t.read_text()
 s=once(s,'    let genesis=kaspa.archive_indexed_disk.full_report(active)','    let genesis=kaspa.archive_indexed_disk.full_report(active)\n    let .Some(initial_files)=file_fingerprint(dst,genesis) else{assert false;return}\n    let .Ok(initial_index)=kaspa.archive_address_index.open_full(dst,p,4456) else{assert false;return}\n    assert exact_index(initial_index,4456,0,true,genesis.generation)\n    let .Some(initial_token)=first_token(initial_index) else{assert false;return}\n    let cursor_prev=initial_token.clone()\n    assert file_fingerprint(dst,genesis)==.Some(initial_files)')
 s=once(s,'        assert kaspa.archive_indexed_disk.full_report(oldgen).generation==old.generation','''        assert kaspa.archive_indexed_disk.full_report(oldgen).generation==old.generation
        let .Some(read_files)=file_fingerprint(dst,now) else{assert false;return}
        let .Some(old_files)=file_fingerprint(dst,old) else{assert false;return}
        let .Ok(read)=kaspa.archive_address_index.open_full(dst,p,to) else{assert false;return}
        assert exact_index(read,to,i,true,now.generation)
        assert kaspa.archive_address_index.open_full(dst,p,from) is .Err(.File)
        let .Ok(history)=kaspa.archive_address_index.open_generation(dst,p,from,old.generation) else{assert false;return}
        assert exact_index(history,from,i-1,false,old.generation)
        assert kaspa.archive_address_index.open_generation(dst,p,to,old.generation) is .Err(.File)
        assert kaspa.archive_address_index.full_page(read,[absent_address(),watch_address()],0,std.u64.MAX,3,.Some(cursor_prev)) is .Err(.Cursor)
        let .Some(token)=first_token(read) else{assert false;return};cursor_prev=token.clone()
        if to==4456{assert token==initial_token}
        assert file_fingerprint(dst,now)==.Some(read_files)&&file_fingerprint(dst,old)==.Some(old_files)
''')
 s=once(s,'    assert exact_state(p,initial,4456)','''    assert exact_state(p,initial,4456)
    let .Ok(final_index)=kaspa.archive_address_index.open_full(dst,p,5000) else{assert false;return}
    assert exact_index(final_index,5000,7,true,kaspa.archive_indexed_disk.full_report(final).generation)
    let .Ok(earlier)=kaspa.archive_address_index.open_generation(dst,p,5000,generations[3]) else{assert false;return}
    assert exact_index(earlier,5000,3,false,generations[3])
    assert first_token(final_index)==first_token(earlier)
    let .Ok(oldindex)=kaspa.archive_address_index.open_generation(dst,p,4456,generations[0]) else{assert false;return}
    assert exact_index(oldindex,4456,0,false,generations[0])&&first_token(oldindex)==.Some(initial_token)
    assert kaspa.archive_address_index.open_full(dst,p,4999) is .Err(.WrongAnchor)
    assert kaspa.archive_address_index.open_generation(dst,p,5000,[0u8;32]) is .Err(.File)
''')
 t.write_text(s)
 a=root/'address';a.mkdir()
 for n,h in [('package.blood','ef286b16ed7eafea7aaaa7647835c9cc98e502760aaa07a907c4428fc0ac3695'),('address.blood','5220f39990d86a9534267469d9153c96c230b58088f790c5b3f219c9875be8d9')]:
  f=P/'core-workspace/address'/n;pinned(f,h);shutil.copyfile(f,a/n)
 w=root/'workspace.blood';s=w.read_text();s=once(s,'],toolchain:',',"address","full-address"],toolchain:');w.write_text(s)
 print('Exact previous archive address index and wallet script encoding staged; single full proof + durable reorg with query assertions.',flush=True)
if __name__=='__main__':main()
