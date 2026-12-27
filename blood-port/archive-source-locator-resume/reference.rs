mod original {
use std::{time::Duration,collections::VecDeque,fmt::{Display,Formatter},future::Future,task::{Poll,Context,Waker},pin::pin};
#[derive(Clone,Copy,Debug,PartialEq,Eq)]struct Hash(usize);
impl Display for Hash{fn fmt(&self,f:&mut Formatter<'_>)->std::fmt::Result{write!(f,"{}",self.0)}}
#[derive(Debug)]enum ProtocolError{Other(&'static str),OtherOwned(String)}
#[derive(Clone,Copy)]enum BlockStatus{StatusInvalid,StatusHeaderOnly}
struct ConsensusProxy{known:usize}
impl ConsensusProxy{async fn async_get_block_status(&self,h:Hash)->Option<BlockStatus>{if h.0<self.known{Some(BlockStatus::StatusHeaderOnly)}else{None}}}
struct ChainNegotiationOutput{syncer_virtual_selected_parent:Hash,highest_known_syncer_chain_hash:Option<Hash>,syncer_pruning_point:Hash}
struct Config;impl Config{fn bps(&self)->i32{10}}
struct FlowContext{config:Config}
struct IbdFlow{router:&'static str,ctx:FlowContext,replies:VecDeque<Vec<Hash>>,trace:Vec<(Option<Hash>,Option<Hash>,Duration)>}
macro_rules! debug{($($s:tt)*)=>{{let _=format_args!($($s)*);}}}macro_rules! warn{($($s:tt)*)=>{{let _=format_args!($($s)*);}}}
const DEFAULT_TIMEOUT:Duration=Duration::from_secs(120);
impl IbdFlow{
pub(super) async fn negotiate_missing_syncer_chain_segment(
        &mut self,
        consensus: &ConsensusProxy,
    ) -> Result<ChainNegotiationOutput, ProtocolError> {
        /*
            Algorithm:
                Request full selected chain block locator from syncer
                Find the highest block which we know
                Repeat the locator step over the new range until finding max(past(syncee) \cap chain(syncer))
        */

        // None hashes indicate that the full chain is queried
        let mut locator_hashes = self.get_syncer_chain_block_locator(None, None, DEFAULT_TIMEOUT).await?;
        if locator_hashes.is_empty() {
            return Err(ProtocolError::Other("Expecting initial syncer chain block locator to contain at least one element"));
        }
        let mut syncer_pruning_point = *locator_hashes.last().unwrap();

        debug!(
            "IBD chain negotiation with peer {} started and received {} hashes ({}, {})",
            self.router,
            locator_hashes.len(),
            locator_hashes[0],
            locator_hashes.last().unwrap()
        );

        let mut syncer_virtual_selected_parent = locator_hashes[0]; // Syncer sink (virtual selected parent)
        let highest_known_syncer_chain_hash: Option<Hash>;
        let mut negotiation_restart_counter = 0;
        let mut negotiation_zoom_counts = 0;
        let mut initial_locator_len = locator_hashes.len();
        loop {
            let mut lowest_unknown_syncer_chain_hash: Option<Hash> = None;
            let mut current_highest_known_syncer_chain_hash: Option<Hash> = None;
            for &syncer_chain_hash in locator_hashes.iter() {
                match consensus.async_get_block_status(syncer_chain_hash).await {
                    None => {
                        // Log the unknown block and continue to the next iteration
                        lowest_unknown_syncer_chain_hash = Some(syncer_chain_hash);
                    }
                    Some(BlockStatus::StatusInvalid) => {
                        return Err(ProtocolError::OtherOwned(format!("sent invalid chain block {}", syncer_chain_hash)));
                    }
                    Some(_) => {
                        current_highest_known_syncer_chain_hash = Some(syncer_chain_hash);
                        break;
                    }
                }
            }
            // No unknown blocks, break. Note this can only happen in the first iteration
            if lowest_unknown_syncer_chain_hash.is_none() {
                highest_known_syncer_chain_hash = current_highest_known_syncer_chain_hash;
                break;
            }
            // No shared block, break
            if current_highest_known_syncer_chain_hash.is_none() {
                highest_known_syncer_chain_hash = None;
                break;
            }
            // No point in zooming further
            if locator_hashes.len() == 1 {
                highest_known_syncer_chain_hash = current_highest_known_syncer_chain_hash;
                break;
            }
            // Zoom in
            locator_hashes = self
                .get_syncer_chain_block_locator(
                    current_highest_known_syncer_chain_hash,
                    lowest_unknown_syncer_chain_hash, // Note: both passed hashes are some
                    Duration::from_secs(10),          // We use a short timeout here to prevent a long spam negotiation
                )
                .await?;
            if !locator_hashes.is_empty() {
                if locator_hashes.first().copied() != lowest_unknown_syncer_chain_hash
                    || locator_hashes.last().copied() != current_highest_known_syncer_chain_hash
                {
                    return Err(ProtocolError::Other("Expecting the high and low hashes to match the locator bounds"));
                }
                #[allow(clippy::arithmetic_side_effects, reason = "ARITH-SAFETY(COUNTER)")]
                {
                    negotiation_zoom_counts += 1;
                }
                debug!(
                    "IBD chain negotiation with peer {} zoomed in ({}) and received {} hashes ({}, {})",
                    self.router,
                    negotiation_zoom_counts,
                    locator_hashes.len(),
                    locator_hashes[0],
                    locator_hashes.last().unwrap()
                );

                if locator_hashes.len() == 2 {
                    // We found our search target
                    highest_known_syncer_chain_hash = current_highest_known_syncer_chain_hash;
                    break;
                }

                #[allow(clippy::arithmetic_side_effects, reason = "ARITH-SAFETY(LENGTH)")]
                if negotiation_zoom_counts > initial_locator_len * 2 {
                    // Since the zoom-in always queries two consecutive entries in the previous locator, it is
                    // expected to decrease in size at least every two iterations
                    return Err(ProtocolError::OtherOwned(format!(
                        "IBD chain negotiation: Number of zoom-in steps {} exceeded the upper bound of 2*{}",
                        negotiation_zoom_counts, initial_locator_len
                    )));
                }
            } else {
                // Empty locator signals a restart due to chain changes
                negotiation_zoom_counts = 0;
                #[allow(
                    clippy::arithmetic_side_effects,
                    reason = "The i32 counter starts at zero and returns immediately after exceeding 32, so it reaches at most 33."
                )]
                {
                    negotiation_restart_counter += 1;
                }
                if negotiation_restart_counter > 32 {
                    return Err(ProtocolError::OtherOwned(format!(
                        "IBD chain negotiation with syncer {} exceeded restart limit {}",
                        self.router, negotiation_restart_counter
                    )));
                }
                if negotiation_restart_counter > self.ctx.config.bps() {
                    // bps is just an intuitive threshold here
                    warn!("IBD chain negotiation with syncer {} restarted {} times", self.router, negotiation_restart_counter);
                } else {
                    debug!("IBD chain negotiation with syncer {} restarted {} times", self.router, negotiation_restart_counter);
                }

                // An empty locator signals that the syncer chain was modified and no longer contains one of
                // the queried hashes, so we restart the search. We use a shorter timeout here to avoid a timeout attack
                locator_hashes = self.get_syncer_chain_block_locator(None, None, Duration::from_secs(10)).await?;
                if locator_hashes.is_empty() {
                    return Err(ProtocolError::Other("Expecting initial syncer chain block locator to contain at least one element"));
                }

                debug!(
                    "IBD chain negotiation with peer {} restarted ({}) and received {} hashes ({}, {})",
                    self.router,
                    negotiation_restart_counter,
                    locator_hashes.len(),
                    locator_hashes[0],
                    locator_hashes.last().unwrap()
                );

                initial_locator_len = locator_hashes.len();
                // Reset syncer's virtual selected parent
                syncer_virtual_selected_parent = locator_hashes[0];
                syncer_pruning_point = *locator_hashes.last().unwrap();
            }
        }

        debug!("Found highest known syncer chain block {:?} from peer {}", highest_known_syncer_chain_hash, self.router);
        Ok(ChainNegotiationOutput { syncer_virtual_selected_parent, highest_known_syncer_chain_hash, syncer_pruning_point })
    }

async fn get_syncer_chain_block_locator(&mut self,l:Option<Hash>,h:Option<Hash>,timeout:Duration)->Result<Vec<Hash>,ProtocolError>{
 self.trace.push((l,h,timeout));
 let r=self.replies.pop_front().ok_or(ProtocolError::Other("missing fixture reply"))?;
 if r.len()>64{return Err(ProtocolError::Other("length cap"))}
 Ok(r)
}
}
fn block_on<F:Future>(f:F)->F::Output{let mut p=pin!(f);let mut cx=Context::from_waker(Waker::noop());match p.as_mut().poll(&mut cx){Poll::Ready(r)=>r,Poll::Pending=>panic!("unexpected pending")}}
fn key(x:Option<Hash>)->String{x.map(|h|h.0.to_string()).unwrap_or("-".into())}
fn run(name:&str,n:usize,rows:Vec<Vec<usize>>){
 let mut flow=IbdFlow{router:"offline",ctx:FlowContext{config:Config},replies:rows.into_iter().map(|r|r.into_iter().map(Hash).collect()).collect(),trace:vec![]};
 let r=block_on(flow.negotiate_missing_syncer_chain_segment(&ConsensusProxy{known:n}));
 print!("{}|",name);
 for (l,h,t) in flow.trace{print!("{},{},{};",key(l),key(h),t.as_secs())}
 match r{Ok(x)=>println!("|OK|{}|{}|{}",x.syncer_virtual_selected_parent.0,key(x.highest_known_syncer_chain_hash),x.syncer_pruning_point.0),Err(e)=>println!("|ERR|{:?}",e)}
 assert!(flow.replies.is_empty());
}
pub fn run_main(){
run("small_restart",25,vec![vec![29, 27, 23, 11, 0],vec![],vec![35, 30, 24, 14, 0],vec![30, 27, 24],vec![27, 24]]);
run("small_direct",25,vec![vec![35, 30, 24, 14, 0],vec![30, 27, 24],vec![27, 24]]);
run("stale_zoom",25,vec![vec![29, 27, 23, 11, 0],vec![],vec![35, 30, 24, 14, 0],vec![27, 24, 23]]);
run("restart_limit",25,vec![vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![],vec![29, 27, 23, 11, 0],vec![]]);
run("already_known",25,vec![vec![24, 23, 17, 6, 0]]);
run("wrong_anchor",25,vec![vec![29, 27, 23],vec![27, 24, 23],vec![27, 24]]);
run("large_restart",212,vec![vec![219, 215, 211, 206],vec![],vec![220, 215, 211, 206],vec![215, 213, 211],vec![213, 211]]);
run("large_direct",212,vec![vec![220, 215, 211, 206],vec![215, 213, 211],vec![213, 211]]);
}
}
fn main(){original::run_main()}
