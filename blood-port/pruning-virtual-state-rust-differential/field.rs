// Public-only modular field adapter. The original MuHash methods,
// element builders, keyed hashing and ChaCha conversion execute verbatim;
// BN modular operations replace the upstream U3072 limb implementation.
use std::{ffi::c_void,ops::{MulAssign,DivAssign}};
type P=*mut c_void;
#[link(name="crypto")]unsafe extern "C"{
 fn BN_CTX_new()->P;fn BN_CTX_free(x:P);fn BN_new()->P;fn BN_free(x:P);
 fn BN_lebin2bn(x:*const u8,n:i32,r:P)->P;fn BN_bn2lebinpad(x:P,b:*mut u8,n:i32)->i32;
 fn BN_mod_mul(r:P,a:P,b:P,m:P,c:P)->i32;fn BN_mod_inverse(r:P,a:P,n:P,c:P)->P;
}
struct Owned(P,unsafe extern "C" fn(P));impl Drop for Owned{fn drop(&mut self){unsafe{(self.1)(self.0)}}}
fn own(p:P,f:unsafe extern "C" fn(P))->Owned{assert!(!p.is_null());Owned(p,f)}
fn bn(b:&[u8])->Owned{unsafe{own(BN_lebin2bn(b.as_ptr(),b.len()as i32,std::ptr::null_mut()),BN_free)}}
#[derive(Clone,Copy,Debug,Eq,PartialEq)]pub struct U3072([u8;384]);
impl U3072{
 pub fn one()->Self{let mut b=[0;384];b[0]=1;Self(b)}
 pub fn from_le_bytes(b:[u8;384])->Self{Self(b)}
 pub fn to_le_bytes(self)->[u8;384]{self.0}
 fn prime()->[u8;384]{let mut p=[255;384];let q=(0u64).wrapping_sub(1103717).to_le_bytes();p[..8].copy_from_slice(&q);p}
 pub fn is_overflow(&self)->bool{self.0.iter().rev().cmp(Self::prime().iter().rev())!=std::cmp::Ordering::Less}
 fn operate(&self,b:Self,div:bool)->Self{
  if div&&b.0==[0;384]{return Self([0;384])}
  unsafe{
   let c=own(BN_CTX_new(),BN_CTX_free);let a=bn(&self.0);let rhs=bn(&b.0);let p=bn(&Self::prime());let r=own(BN_new(),BN_free);
   let inv=if div{Some(own(BN_mod_inverse(std::ptr::null_mut(),rhs.0,p.0,c.0),BN_free))}else{None};
   let bb=inv.as_ref().map(|x|x.0).unwrap_or(rhs.0);assert_eq!(BN_mod_mul(r.0,a.0,bb,p.0,c.0),1);
   let mut buf=[0;384];assert_eq!(BN_bn2lebinpad(r.0,buf.as_mut_ptr(),384),384);Self(buf)
  }
 }
}
impl MulAssign for U3072{fn mul_assign(&mut self,b:Self){*self=self.operate(b,false)}}
impl DivAssign for U3072{fn div_assign(&mut self,b:Self){*self=self.operate(b,true)}}
