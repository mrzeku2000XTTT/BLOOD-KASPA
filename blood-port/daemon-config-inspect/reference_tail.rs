// Harness only. No daemon startup, file or network access.
// The original functions above operate over equivalent minimal data.
fn flag(v:&str)->bool{match v{"1"=>true,"0"=>false,_=>panic!("flag")}}
fn opt(v:&str)->Option<String>{if v=="-" {None}else{Some(v.to_owned())}}
fn caught<T,F:FnOnce()->T+std::panic::UnwindSafe>(f:F)->Option<T>{std::panic::catch_unwind(f).ok()}
fn main(){
 std::panic::set_hook(Box::new(|_|{}));
 let v:Vec<String>=std::env::args().skip(1).collect();assert_eq!(v.len(),22);
 let tn=flag(&v[0]);let dn=flag(&v[1]);let sn=flag(&v[2]);let suffix:u32=v[3].parse().unwrap();
 let ram:f64=v[4].parse().unwrap();let track:usize=v[5].parse().unwrap();let out:usize=v[6].parse().unwrap();let inp:usize=v[7].parse().unwrap();let rpc:usize=v[8].parse().unwrap();let fd:i32=v[9].parse().unwrap();
 let utxo=flag(&v[10]);let cov=flag(&v[11]);let con=flag(&v[12]);let add=flag(&v[13]);let log=flag(&v[14]);let nolog=flag(&v[15]);let archive=flag(&v[16]);let days=opt(&v[17]).map(|s|s.parse::<f64>().unwrap());let preset=opt(&v[18]);let cache=opt(&v[19]).map(|s|s.parse::<usize>().unwrap());let override_params=flag(&v[20]);let wal=opt(&v[21]);
 // Original parser checks covenant requires UTXO before daemon/main.
 if cov&&!utxo{println!("ERR CovenantRequiresUtxo");return}
 let f=FdArgs{rpc_max_clients:rpc,inbound_limit:inp,outbound_target:out};
 if i32::try_from(rpc).is_err()||i32::try_from(inp).is_err()||i32::try_from(out).is_err(){println!("ERR FdRange");return}
 let Some(remaining)=caught(||fd_arithmetic(fd,f))else{println!("ERR FdBudget");return};
 let ux=if utxo{remaining as u32/10}else{0};
 let a=Args{testnet:tn,devnet:dn,simnet:sn,testnet_suffix:suffix,connect_peers:if con{vec![()]}else{vec![]},add_peers:if add{vec![()]}else{vec![]},logdir:if log{Some("x".to_owned())}else{None},no_log_files:nolog,ram_scale:ram,max_tracked_addresses:track,rocksdb_preset:preset.clone(),rocksdb_cache_size:cache,rocksdb_wal_dir:wal};
 let Some(net)=caught(||a.network())else{println!("ERR NetworkConflict");return};
 if preset.as_ref().is_some_and(|s|s.parse::<RocksDbPreset>().is_err()){println!("ERR InvalidRocksPreset");return}
 let Some((preset,mem,cache,_))=caught(||configure_rocksdb(&a))else{println!("ERR CacheOverflow");return};
 if let Err(e)=validate_args(&a){println!("ERR {}",match e{ConfigError::MixedConnectAndAddPeers=>"MixedConnectAndAddPeers",ConfigError::MixedLogDirAndNoLogFiles=>"MixedLogDirAndNoLogFiles",ConfigError::RamScaleTooLow=>"RamTooLow",ConfigError::RamScaleTooHigh=>"RamTooHigh",ConfigError::MaxTrackedAddressesTooHigh(_)=>"MaxTrackedAddresses"});return}
 if caught(||Params::from(net)).is_none(){println!("ERR UnsupportedTestnetSuffix");return}
 if net.is_mainnet()&&override_params{println!("ERR OverrideMainnet");return}
 let ms=if !archive{if let Some(d)=days{if MINIMUM_RETENTION_PERIOD_DAYS<=d{Some(retention_ms(d))}else{println!("ERR RetentionTooShort");return}}else{None}}else{None};
 println!("OK {} {} {} {} {} {} {} {} {} {} {} {} {} {}",net.network_type,net,net.to_prefixed(),net.suffix.map(|s|s.to_string()).unwrap_or("-".to_owned()),net.default_p2p_port(),net.network_type.default_rpc_port(),net.network_type.default_borsh_rpc_port(),net.network_type.default_json_rpc_port(),remaining,ux,Tracker::MAX_ADDRESS_UPPER_BOUND,Tracker::DEFAULT_MAX_ADDRESSES,mem,cache.map(|x|x.to_string()).unwrap_or("-".to_owned()));
 println!("{} {}",preset,ms.map(|x|x.to_string()).unwrap_or("-".to_owned()));
}
