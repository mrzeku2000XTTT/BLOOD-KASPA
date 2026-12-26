// Independent public BIP340 verification using the system OpenSSL EC/BN
// primitives. No secret operands, signing, key derivation, or network.
use std::ffi::c_void;
type P=*mut c_void;
#[link(name="crypto")]
unsafe extern "C"{
 fn BN_CTX_new()->P;fn BN_CTX_free(p:P);
 fn BN_new()->P;fn BN_free(p:P);fn BN_bin2bn(p:*const u8,n:i32,a:P)->P;
 fn BN_cmp(a:P,b:P)->i32;fn BN_is_bit_set(a:P,n:i32)->i32;
 fn BN_set_word(a:P,w:u64)->i32;fn BN_nnmod(r:P,a:P,m:P,c:P)->i32;fn BN_mod_sub(r:P,a:P,b:P,m:P,c:P)->i32;
 fn EC_GROUP_new_by_curve_name(n:i32)->P;fn EC_GROUP_free(g:P);
 fn EC_GROUP_get_order(g:P,n:P,c:P)->i32;fn EC_GROUP_get_curve(g:P,p:P,a:P,b:P,c:P)->i32;
 fn EC_POINT_new(g:P)->P;fn EC_POINT_free(p:P);
 fn EC_POINT_set_compressed_coordinates(g:P,p:P,x:P,y:i32,c:P)->i32;
 fn EC_POINT_mul(g:P,r:P,n:P,q:P,m:P,c:P)->i32;
 fn EC_POINT_is_at_infinity(g:P,p:P)->i32;
 fn EC_POINT_get_affine_coordinates(g:P,p:P,x:P,y:P,c:P)->i32;
 fn SHA256(p:*const u8,n:usize,d:*mut u8)->*mut u8;
}
struct Owned(P,unsafe extern "C" fn(P));impl Drop for Owned{fn drop(&mut self){unsafe{(self.1)(self.0)}}}
fn own(p:P,f:unsafe extern "C" fn(P))->Owned{assert!(!p.is_null());Owned(p,f)}
fn bn()->Owned{unsafe{own(BN_new(),BN_free)}}
fn from(b:&[u8])->Owned{unsafe{own(BN_bin2bn(b.as_ptr(),b.len()as i32,std::ptr::null_mut()),BN_free)}}
fn sha(b:&[u8])->[u8;32]{let mut o=[0;32];unsafe{assert!(!SHA256(b.as_ptr(),b.len(),o.as_mut_ptr()).is_null())};o}
pub fn verify(key:&[u8],msg:&[u8],sig:&[u8])->bool{
 if key.len()!=32||msg.len()!=32||sig.len()!=64{return false}
 unsafe{
 let c=own(BN_CTX_new(),BN_CTX_free);let g=own(EC_GROUP_new_by_curve_name(714),EC_GROUP_free);
 let n=bn();let prime=bn();let a=bn();let b=bn();
 assert_eq!(EC_GROUP_get_order(g.0,n.0,c.0),1);assert_eq!(EC_GROUP_get_curve(g.0,prime.0,a.0,b.0,c.0),1);
 let x=from(key);let rx=from(&sig[..32]);let s=from(&sig[32..]);if BN_cmp(x.0,prime.0)>=0||BN_cmp(rx.0,prime.0)>=0||BN_cmp(s.0,n.0)>=0{return false}
 let pubkey=own(EC_POINT_new(g.0),EC_POINT_free);if EC_POINT_set_compressed_coordinates(g.0,pubkey.0,x.0,0,c.0)!=1{return false}
 let h=sha(b"BIP0340/challenge");let e=from(&sha(&[h.as_slice(),h.as_slice(),&sig[..32],key,msg].concat()));let em=bn();let z=bn();let neg=bn();
 assert_eq!(BN_nnmod(em.0,e.0,n.0,c.0),1);assert_eq!(BN_set_word(z.0,0),1);assert_eq!(BN_mod_sub(neg.0,z.0,em.0,n.0,c.0),1);
 let q=own(EC_POINT_new(g.0),EC_POINT_free);assert_eq!(EC_POINT_mul(g.0,q.0,s.0,pubkey.0,neg.0,c.0),1);
 if EC_POINT_is_at_infinity(g.0,q.0)!=0{return false}
 let qx=bn();let qy=bn();assert_eq!(EC_POINT_get_affine_coordinates(g.0,q.0,qx.0,qy.0,c.0),1);
 BN_cmp(qx.0,rx.0)==0&&BN_is_bit_set(qy.0,0)==0
 }
}
