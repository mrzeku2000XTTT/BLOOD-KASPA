#!/usr/bin/env python3
"""Compile exact bounded original Rust methods with only minimal data
adapters. No Cargo/network/daemon code or storage backend. Clap lexical
controls separately use actual original binary with fatal sentinel."""
from pathlib import Path
import argparse,hashlib,json,re,subprocess,os,sys
D=Path(__file__).resolve().parent;U=D.parent.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def extract(src,start,end):
 a=src.index(start);b=src.index(end,a);return src[a:b].rstrip()
def method(src,start):
 a=src.index(start);b=src.index('\n    }',a)+len('\n    }');return src[a:b]
def build(w,rustc):
 w.mkdir();a=(U/'kaspad/src/args.rs').read_text();d=(U/'kaspad/src/daemon.rs').read_text();n=(U/'consensus/core/src/network.rs').read_text();p=(U/'consensus/core/src/config/params.rs').read_text();r=(U/'database/src/db/rocksdb_preset.rs').read_text();t=(U/'notify/src/address/tracker.rs').read_text();m=(U/'kaspad/src/main.rs').read_text()
 methods=[]
 def push(label,text):methods.append((label,text));return text
 prefix='''use std::{fmt,fmt::{Display,Formatter},str::FromStr,path::PathBuf};
#[derive(Copy,Clone,PartialEq,Eq,Debug)]enum NetworkType{Mainnet,Testnet,Devnet,Simnet}
#[derive(Copy,Clone,PartialEq,Eq,Debug)]struct NetworkId{network_type:NetworkType,suffix:Option<u32>}
#[derive(Copy,Clone,Debug)]enum Params{Main,Test,Dev,Sim}
const MAINNET_PARAMS:Params=Params::Main;const TESTNET_PARAMS:Params=Params::Test;const DEVNET_PARAMS:Params=Params::Dev;const SIMNET_PARAMS:Params=Params::Sim;
struct Args{testnet:bool,devnet:bool,simnet:bool,testnet_suffix:u32,connect_peers:Vec<()>,add_peers:Vec<()>,logdir:Option<String>,no_log_files:bool,ram_scale:f64,max_tracked_addresses:usize,rocksdb_preset:Option<String>,rocksdb_cache_size:Option<usize>,rocksdb_wal_dir:Option<String>}
#[derive(Debug)]enum ConfigError{MixedConnectAndAddPeers,MixedLogDirAndNoLogFiles,RamScaleTooLow,RamScaleTooHigh,MaxTrackedAddressesTooHigh(usize)}
type ConfigResult<T>=Result<T,ConfigError>;
#[derive(Copy,Clone,Debug,PartialEq,Eq)]enum RocksDbPreset{Default,Hdd,LowIo}
struct Tracker;
macro_rules! info{($($x:tt)*)=>{()}}
fn exit(_:i32)->!{panic!("original exit guarded")}
'''
 code=prefix
 code+='\nimpl Args{\n'+push('Args::network',method(a,'pub fn network(&self) -> NetworkId'))+'\n}\n'
 code+='\nimpl NetworkType{\n'+'\n'.join(push(x,method(n,'pub fn '+x+'(&self) -> u16'))for x in ('default_rpc_port','default_borsh_rpc_port','default_json_rpc_port'))+'\n}\n'
 code+='\n'+push('NetworkType Display',extract(n,'impl Display for NetworkType {','\n}\n')+'\n}')+'\n'
 code+='\nimpl NetworkId{\n'+'\n'.join(push(x,method(n,y))for x,y in [('new','pub const fn new(network_type: NetworkType)'),('with_suffix','pub const fn with_suffix(network_type: NetworkType, suffix: u32)'),('default_p2p_port','pub fn default_p2p_port(&self) -> u16'),('to_prefixed','pub fn to_prefixed(&self) -> String'),('is_mainnet','pub fn is_mainnet(&self) -> bool')])+'\n}\n'
 code+='\n'+push('NetworkId Display',extract(n,'impl Display for NetworkId {','\n}\n')+'\n}')+'\n'
 code+='\n'+push('Params::from(NetworkId)',extract(p,'impl From<NetworkId> for Params {','\n}\n')+'\n}')+'\n'
 constants='\n'.join(x for x in r.splitlines()if re.match(r'const (LOWIO_CACHE_SIZE|DEFAULT_MEM_BUDGET|LOWIO_MEM_BUDGET|LOWIO_MIN_MEM_BUDGET):',x))
 code+='\n'+push('RocksDB constants',constants)+'\n'+push('RocksDbPreset::from_str',extract(r,'impl FromStr for RocksDbPreset {','\n}\n')+'\n}')+'\n'+push('RocksDbPreset Display',extract(r,'impl std::fmt::Display for RocksDbPreset {','\n}\n')+'\n}')+'\nimpl RocksDbPreset{\n'+push('RocksDbPreset::mem_budget',method(r,'pub fn mem_budget(&self, ram_scale: f64) -> usize'))+'\n}\n'
 c='\n'.join(x.strip()for x in t.splitlines()if re.match(r'\s*const (MAX_ADDRESS_UPPER_BOUND|MAX_ADDRESS_LOWER_BOUND|DEFAULT_MAX_ADDRESSES): usize =',x))
 code+='\nimpl Tracker{\n'+push('Tracker limits',c)+'\n'+push('expand_max_addresses',method(t,'const fn expand_max_addresses(max_addresses: usize) -> usize'))+'\n}\n'
 code+='\n'+push('validate_args',extract(d,'pub fn validate_args(args: &Args) -> ConfigResult<()> {','\n}\n')+'\n}')+'\n'
 code+='\n'+push('configure_rocksdb',extract(d,'fn configure_rocksdb(args: &Args) -> (RocksDbPreset, usize, Option<usize>, Option<PathBuf>) {','\n}\n')+'\n}')+'\n'
 # Exact source arithmetic, only supplied limit replaces fd_budget::limit().
 fd=re.search(r'let fd_total_budget = fd_budget::limit\(\)\s*\.saturating_sub\(args.rpc_max_clients.try_into\(\).unwrap\(\)\)\s*\.saturating_sub\(args.inbound_limit.try_into\(\).unwrap\(\)\)\s*\.saturating_sub\(args.outbound_target.try_into\(\).unwrap\(\)\);\s*assert!\(fd_total_budget > 0\);',m)
 assert fd;piece=push('main FD arithmetic',fd[0]);code+='\nstruct FdArgs{rpc_max_clients:usize,inbound_limit:usize,outbound_target:usize}\nfn fd_arithmetic(limit:i32,args:FdArgs)->i32{'+piece.replace('fd_budget::limit()','limit')+'fd_total_budget}\n'
 retention=re.search(r'let retention_period_milliseconds = \(retention_period_days \* 24.0 \* 60.0 \* 60.0 \* 1000.0\).ceil\(\) as u64;',d);assert retention
 code+='\n'+push('MINIMUM_RETENTION_PERIOD_DAYS',next(x for x in d.splitlines()if x.startswith('const MINIMUM_RETENTION_PERIOD_DAYS:')))+'\nfn retention_ms(retention_period_days:f64)->u64{'+push('retention arithmetic',retention[0])+'retention_period_milliseconds}\n'
 code+='\n'+(D/'reference_tail.rs').read_text()
 src=w/'reference.rs';src.write_text(code);out=w/'reference'
 env=os.environ.copy();subprocess.run([str(rustc),'--edition=2021','-Awarnings','-O',str(src),'-o',str(out)],check=True,timeout=120,env=env)
 pins={'sources':{x:sha((U/x).read_bytes())for x in ('kaspad/src/args.rs','kaspad/src/daemon.rs','kaspad/src/main.rs','consensus/core/src/network.rs','consensus/core/src/config/params.rs','database/src/db/rocksdb_preset.rs','notify/src/address/tracker.rs')},'methods':{k:sha(v.encode())for k,v in methods},'adapter_sha256':sha((D/'reference_tail.rs').read_bytes()),'extracted_source_sha256':sha(src.read_bytes()),'reference_binary_sha256':sha(out.read_bytes())}
 (w/'pins.json').write_text(json.dumps(pins,indent=2)+'\n');print('Compiled',len(methods),'exact bounded original Rust methods/expressions',flush=True);return out
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--work',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);o=a.parse_args();build(o.work,o.rustc)
