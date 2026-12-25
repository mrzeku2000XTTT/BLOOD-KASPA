include!(env!("RUST_SLICE"));
fn sample(a: u64, b: u64) {
    let x = SmtReadBounds::new(a, b);
    let y = SmtReadBounds::for_pov(a, b);
    println!("{a},{b},{},{},{},{}", x.target_blue_score,x.min_blue_score,y.target_blue_score,y.min_blue_score);
}
fn main() {
    let edges = [0, 1, 2, 3, 255, 65536, 1u64<<32, 1u64<<63, u64::MAX-1, u64::MAX];
    for &a in &edges { for &b in &edges { sample(a,b); } }
    let mut s = 0x4b41535041_u64;
    let mut next = || { s ^= s << 13; s ^= s >> 7; s ^= s << 17; s };
    for _ in 0..64 { sample(next(), next()); }
}
