// Exact pinned Rust text-method projection; source-only, UNRUN.
// No Borsh, Serde or Kaspa dependency/runtime. Error From glue mirrors
// original thiserror #[from] and is not a new parser implementation.
use std::fmt::{Display, Formatter};
use std::str::FromStr;
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum NetworkTypeError { InvalidNetworkType(String) }
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum NetworkIdError {
    InvalidPrefix(String), InvalidNetworkType(NetworkTypeError), InvalidSuffix(String),
    UnexpectedExtraToken(String), MissingNetworkSuffix(String), NetworkSuffixRequired(String),
    InvalidNetworkId(String)
}
impl From<NetworkTypeError> for NetworkIdError {
    fn from(value: NetworkTypeError)->Self { Self::InvalidNetworkType(value) }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum NetworkType {
    Mainnet,
    Testnet,
    Devnet,
    Simnet,
}

impl NetworkType {
    pub fn default_rpc_port(&self) -> u16 {
        match self {
            NetworkType::Mainnet => 16110,
            NetworkType::Testnet => 16210,
            NetworkType::Simnet => 16510,
            NetworkType::Devnet => 16610,
        }
    }

    pub fn default_borsh_rpc_port(&self) -> u16 {
        match self {
            NetworkType::Mainnet => 17110,
            NetworkType::Testnet => 17210,
            NetworkType::Simnet => 17510,
            NetworkType::Devnet => 17610,
        }
    }

    pub fn default_json_rpc_port(&self) -> u16 {
        match self {
            NetworkType::Mainnet => 18110,
            NetworkType::Testnet => 18210,
            NetworkType::Simnet => 18510,
            NetworkType::Devnet => 18610,
        }
    }

    pub fn iter() -> impl Iterator<Item = Self> {
        static NETWORK_TYPES: [NetworkType; 4] =
            [NetworkType::Mainnet, NetworkType::Testnet, NetworkType::Devnet, NetworkType::Simnet];
        NETWORK_TYPES.iter().copied()
    }
}

impl FromStr for NetworkType {
    type Err = NetworkTypeError;
    fn from_str(network_type: &str) -> Result<Self, Self::Err> {
        match network_type.to_lowercase().as_str() {
            "mainnet" => Ok(NetworkType::Mainnet),
            "testnet" => Ok(NetworkType::Testnet),
            "simnet" => Ok(NetworkType::Simnet),
            "devnet" => Ok(NetworkType::Devnet),
            _ => Err(NetworkTypeError::InvalidNetworkType(network_type.to_string())),
        }
    }
}

impl Display for NetworkType {
    #[inline]
    fn fmt(&self, f: &mut Formatter<'_>) -> core::fmt::Result {
        let s = match self {
            NetworkType::Mainnet => "mainnet",
            NetworkType::Testnet => "testnet",
            NetworkType::Simnet => "simnet",
            NetworkType::Devnet => "devnet",
        };
        f.write_str(s)
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct NetworkId {
    pub network_type: NetworkType,
    pub suffix: Option<u32>,
}

impl NetworkId {
    pub const fn new(network_type: NetworkType) -> Self {
        if !matches!(network_type, NetworkType::Mainnet | NetworkType::Devnet | NetworkType::Simnet) {
            panic!("network suffix required for this network type");
        }

        Self { network_type, suffix: None }
    }

    pub fn try_new(network_type: NetworkType) -> Result<Self, NetworkIdError> {
        if !matches!(network_type, NetworkType::Mainnet | NetworkType::Devnet | NetworkType::Simnet) {
            return Err(NetworkIdError::NetworkSuffixRequired(network_type.to_string()));
        }

        Ok(Self { network_type, suffix: None })
    }

    pub const fn with_suffix(network_type: NetworkType, suffix: u32) -> Self {
        Self { network_type, suffix: Some(suffix) }
    }

    pub fn network_type(&self) -> NetworkType {
        self.network_type
    }

    pub fn is_mainnet(&self) -> bool {
        self.network_type == NetworkType::Mainnet
    }

    pub fn suffix(&self) -> Option<u32> {
        self.suffix
    }

    pub fn default_p2p_port(&self) -> u16 {
        // We define the P2P port on the [`networkId`] type in order to adapt testnet ports according to testnet suffix,
        // hence avoiding repeatedly failing P2P handshakes between nodes on different networks. RPC does not have
        // this reasoning so we keep it on the same port in order to simplify RPC client management (hence [`default_rpc_port`]
        // is defined on the [`NetworkType`] struct
        match self.network_type {
            NetworkType::Mainnet => 16111,
            NetworkType::Testnet => match self.suffix {
                Some(10) => 16211,
                Some(12) => 16311,
                None | Some(_) => 16411,
            },
            NetworkType::Simnet => 16511,
            NetworkType::Devnet => 16611,
        }
    }

    pub fn iter() -> impl Iterator<Item = Self> {
        static NETWORK_IDS: [NetworkId; 4] = [
            NetworkId::new(NetworkType::Mainnet),
            NetworkId::with_suffix(NetworkType::Testnet, 10),
            NetworkId::new(NetworkType::Devnet),
            NetworkId::new(NetworkType::Simnet),
        ];
        NETWORK_IDS.iter().copied()
    }

    /// Returns a textual description of the network prefixed with `kaspa-`
    pub fn to_prefixed(&self) -> String {
        format!("kaspa-{}", self)
    }

    pub fn from_prefixed(prefixed: &str) -> Result<Self, NetworkIdError> {
        if let Some(stripped) = prefixed.strip_prefix("kaspa-") {
            Self::from_str(stripped)
        } else {
            Err(NetworkIdError::InvalidPrefix(prefixed.to_string()))
        }
    }
}

impl FromStr for NetworkId {
    type Err = NetworkIdError;
    fn from_str(network_name: &str) -> Result<Self, Self::Err> {
        let mut parts = network_name.split('-').fuse();
        let network_type = NetworkType::from_str(parts.next().unwrap_or_default())?;
        let suffix = parts.next().map(|x| u32::from_str(x).map_err(|_| NetworkIdError::InvalidSuffix(x.to_string()))).transpose()?;
        // Disallow testnet network without suffix.
        // Lack of suffix makes it impossible to distinguish between
        // multiple testnet networks
        if !matches!(network_type, NetworkType::Mainnet | NetworkType::Devnet | NetworkType::Simnet) && suffix.is_none() {
            return Err(NetworkIdError::MissingNetworkSuffix(network_name.to_string()));
        }
        match parts.next() {
            Some(extra_token) => Err(NetworkIdError::UnexpectedExtraToken(extra_token.to_string())),
            None => Ok(Self { network_type, suffix }),
        }
    }
}

impl Display for NetworkId {
    fn fmt(&self, f: &mut Formatter<'_>) -> core::fmt::Result {
        if let Some(suffix) = self.suffix { write!(f, "{}-{}", self.network_type, suffix) } else { write!(f, "{}", self.network_type) }
    }
}

struct Args { testnet:bool, devnet:bool, simnet:bool, testnet_suffix:u32 }
impl Args {
    pub fn network(&self) -> NetworkId {
        match (self.testnet, self.devnet, self.simnet) {
            (false, false, false) => NetworkId::new(NetworkType::Mainnet),
            (true, false, false) => NetworkId::with_suffix(NetworkType::Testnet, self.testnet_suffix),
            (false, true, false) => NetworkId::new(NetworkType::Devnet),
            (false, false, true) => NetworkId::new(NetworkType::Simnet),
            _ => panic!("only a single net should be activated"),
        }
    }

}
fn hex(s:&str)->String { s.as_bytes().iter().map(|b|format!("{b:02x}")).collect::<Vec<_>>().join("") }
fn emit(i:usize,r:Result<NetworkId,NetworkIdError>) {
 match r {
  Ok(v)=>println!("{i}\tOK\t{}\t{}\t{}\t{}\t{}\t{}\t{}\t{}",
   v.network_type,v.suffix.map(|n|n.to_string()).unwrap_or("-".into()),
   hex(&v.to_string()),hex(&v.to_prefixed()),v.default_p2p_port(),v.network_type.default_rpc_port(),
   v.network_type.default_borsh_rpc_port(),v.network_type.default_json_rpc_port()),
  Err(e)=>{
   let (n,s)=match e {
    NetworkIdError::InvalidPrefix(s)=>("InvalidPrefix",s),
    NetworkIdError::InvalidNetworkType(NetworkTypeError::InvalidNetworkType(s))=>("InvalidNetworkType",s),
    NetworkIdError::InvalidSuffix(s)=>("InvalidSuffix",s),
    NetworkIdError::UnexpectedExtraToken(s)=>("UnexpectedExtraToken",s),
    NetworkIdError::MissingNetworkSuffix(s)=>("MissingNetworkSuffix",s),
    NetworkIdError::NetworkSuffixRequired(s)=>("NetworkSuffixRequired",s),
    NetworkIdError::InvalidNetworkId(s)=>("InvalidNetworkId",s)
   };
   println!("{i}\tERR\t{n}\t{}",hex(&s));
  }
 }
}
fn main() {
 emit(0,NetworkId::from_str(std::str::from_utf8(&[109,97,105,110,110,101,116]).unwrap()));
 emit(1,NetworkId::from_str(std::str::from_utf8(&[77,97,105,110,78,101,116]).unwrap()));
 emit(2,NetworkId::from_str(std::str::from_utf8(&[77,65,73,78,78,69,84]).unwrap()));
 emit(3,NetworkId::from_str(std::str::from_utf8(&[100,101,118,110,101,116]).unwrap()));
 emit(4,NetworkId::from_str(std::str::from_utf8(&[68,101,86,110,69,116]).unwrap()));
 emit(5,NetworkId::from_str(std::str::from_utf8(&[115,105,109,110,101,116]).unwrap()));
 emit(6,NetworkId::from_str(std::str::from_utf8(&[83,73,77,78,69,84]).unwrap()));
 emit(7,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,48]).unwrap()));
 emit(8,NetworkId::from_str(std::str::from_utf8(&[84,101,83,116,78,101,84,45,49,48]).unwrap()));
 emit(9,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43,49,48]).unwrap()));
 emit(10,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,48,48,48,49,48]).unwrap()));
 emit(11,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43,48,48,48,49,48]).unwrap()));
 emit(12,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,50]).unwrap()));
 emit(13,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,52]).unwrap()));
 emit(14,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,48]).unwrap()));
 emit(15,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43,48]).unwrap()));
 emit(16,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,52,50,57,52,57,54,55,50,57,53]).unwrap()));
 emit(17,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43,52,50,57,52,57,54,55,50,57,53]).unwrap()));
 emit(18,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,49,48]).unwrap()));
 emit(19,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,52,50,57,52,57,54,55,50,57,53]).unwrap()));
 emit(20,NetworkId::from_str(std::str::from_utf8(&[109,97,105,110,110,101,116,45,48]).unwrap()));
 emit(21,NetworkId::from_str(std::str::from_utf8(&[77,97,105,110,78,101,116,45,43,48,48,48,49,50]).unwrap()));
 emit(22,NetworkId::from_str(std::str::from_utf8(&[100,101,118,110,101,116,45,52,50,57,52,57,54,55,50,57,53]).unwrap()));
 emit(23,NetworkId::from_str(std::str::from_utf8(&[115,105,109,110,101,116,45,48,48,48,48]).unwrap()));
 emit(24,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,109,97,105,110,110,101,116]).unwrap()));
 emit(25,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,77,65,73,78,110,101,116]).unwrap()));
 emit(26,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,49,48]).unwrap()));
 emit(27,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,84,69,83,84,78,69,84,45,43,49,48]).unwrap()));
 emit(28,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,48,48,48,49,48]).unwrap()));
 emit(29,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,49,50]).unwrap()));
 emit(30,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,49,52]).unwrap()));
 emit(31,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,43,52,50,57,52,57,54,55,50,57,53]).unwrap()));
 emit(32,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,100,101,118,110,101,116]).unwrap()));
 emit(33,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,115,105,109,110,101,116]).unwrap()));
 emit(34,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,115,105,109,110,101,116,45,48]).unwrap()));
 emit(35,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,109,97,105,110,110,101,116,45,43,49,48]).unwrap()));
 emit(36,NetworkId::from_str(std::str::from_utf8(&[]).unwrap()));
 emit(37,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116]).unwrap()));
 emit(38,NetworkId::from_str(std::str::from_utf8(&[84,101,83,116,78,101,84]).unwrap()));
 emit(39,NetworkId::from_str(std::str::from_utf8(&[109,97,105,110,110,101,116,32]).unwrap()));
 emit(40,NetworkId::from_str(std::str::from_utf8(&[32,116,101,115,116,110,101,116,45,49,48]).unwrap()));
 emit(41,NetworkId::from_str(std::str::from_utf8(&[102,111,111,45,49,48]).unwrap()));
 emit(42,NetworkId::from_str(std::str::from_utf8(&[102,111,111,45,97,98,99,45,101,120,116,114,97]).unwrap()));
 emit(43,NetworkId::from_str(std::str::from_utf8(&[45,49,48]).unwrap()));
 emit(44,NetworkId::from_str(std::str::from_utf8(&[45,45,45]).unwrap()));
 emit(45,NetworkId::from_str(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,49,48]).unwrap()));
 emit(46,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45]).unwrap()));
 emit(47,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,45,49,48]).unwrap()));
 emit(48,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43]).unwrap()));
 emit(49,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43,43,49,48]).unwrap()));
 emit(50,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,48,43]).unwrap()));
 emit(51,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43,32,49,48]).unwrap()));
 emit(52,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,32,49,48]).unwrap()));
 emit(53,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,48,32]).unwrap()));
 emit(54,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,48,10]).unwrap()));
 emit(55,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,95,48]).unwrap()));
 emit(56,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,48,120,65]).unwrap()));
 emit(57,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,101,49]).unwrap()));
 emit(58,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,52,50,57,52,57,54,55,50,57,54]).unwrap()));
 emit(59,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43,52,50,57,52,57,54,55,50,57,54]).unwrap()));
 emit(60,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,48,52,50,57,52,57,54,55,50,57,54]).unwrap()));
 emit(61,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,52,50,57,52,57,54,55,50,57,54,45,101,120,116,114,97]).unwrap()));
 emit(62,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,120,45,49,50]).unwrap()));
 emit(63,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,45,101,120,116,114,97]).unwrap()));
 emit(64,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,48,45]).unwrap()));
 emit(65,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,48,45,101,120,116,114,97,45,97,102,116,101,114]).unwrap()));
 emit(66,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,43,49,48,45,45,101,120,116,114,97]).unwrap()));
 emit(67,NetworkId::from_str(std::str::from_utf8(&[109,97,105,110,110,101,116,45,48,45,101,120,116,114,97]).unwrap()));
 emit(68,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,217,160,217,161,217,160]).unwrap()));
 emit(69,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,239,188,145,239,188,144]).unwrap()));
 emit(70,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,194,160,49,48]).unwrap()));
 emit(71,NetworkId::from_str(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,48,0]).unwrap()));
 emit(72,NetworkId::from_str(std::str::from_utf8(&[196,176,97,105,109,110,101,116,45,49,48]).unwrap()));
 emit(73,NetworkId::from_str(std::str::from_utf8(&[197,191,105,109,110,101,116]).unwrap()));
 emit(74,NetworkId::from_str(std::str::from_utf8(&[102,111,111,45,48,45]).unwrap()));
 emit(75,NetworkId::from_prefixed(std::str::from_utf8(&[75,65,83,80,65,45,116,101,115,116,110,101,116,45,49,48]).unwrap()));
 emit(76,NetworkId::from_prefixed(std::str::from_utf8(&[75,97,115,112,97,45,116,101,115,116,110,101,116,45,49,48]).unwrap()));
 emit(77,NetworkId::from_prefixed(std::str::from_utf8(&[116,101,115,116,110,101,116,45,49,48]).unwrap()));
 emit(78,NetworkId::from_prefixed(std::str::from_utf8(&[32,107,97,115,112,97,45,116,101,115,116,110,101,116,45,49,48]).unwrap()));
 emit(79,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97]).unwrap()));
 emit(80,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45]).unwrap()));
 emit(81,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,107,97,115,112,97,45,116,101,115,116,110,101,116,45,49,48]).unwrap()));
 emit(82,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,84,69,83,84,78,69,84]).unwrap()));
 emit(83,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45]).unwrap()));
 emit(84,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,117,110,107,110,111,119,110,45,120,45,109,111,114,101]).unwrap()));
 emit(85,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,52,50,57,52,57,54,55,50,57,54,45,109,111,114,101]).unwrap()));
 emit(86,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,49,48,45]).unwrap()));
 emit(87,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,49,48,45,120,45,121]).unwrap()));
 emit(88,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,45,49,48]).unwrap()));
 emit(89,NetworkId::from_prefixed(std::str::from_utf8(&[107,97,115,112,97,45,116,101,115,116,110,101,116,45,239,188,145,239,188,146]).unwrap()));
 emit(90,NetworkId::try_new(NetworkType::Mainnet));
 emit(91,NetworkId::try_new(NetworkType::Testnet));
 emit(92,NetworkId::try_new(NetworkType::Devnet));
 emit(93,NetworkId::try_new(NetworkType::Simnet));
 emit(94,Ok(NetworkId::with_suffix(NetworkType::Mainnet,0)));
 emit(95,Ok(NetworkId::with_suffix(NetworkType::Devnet,12)));
 emit(96,Ok(NetworkId::with_suffix(NetworkType::Simnet,4294967295)));
 emit(97,Ok(NetworkId::with_suffix(NetworkType::Testnet,10)));
 emit(98,Ok(NetworkId::with_suffix(NetworkType::Testnet,12)));
 emit(99,Ok(NetworkId::with_suffix(NetworkType::Testnet,14)));
 emit(100,Ok(NetworkId::with_suffix(NetworkType::Testnet,0)));
 emit(101,Ok(NetworkId::with_suffix(NetworkType::Testnet,4294967295)));
 emit(102,Ok(NetworkId{network_type:NetworkType::Testnet,suffix:None}));
 emit(103,Ok(Args{testnet:false,devnet:false,simnet:false,testnet_suffix:10}.network()));
 emit(104,Ok(Args{testnet:false,devnet:false,simnet:false,testnet_suffix:4294967295}.network()));
 emit(105,Ok(Args{testnet:true,devnet:false,simnet:false,testnet_suffix:10}.network()));
 emit(106,Ok(Args{testnet:true,devnet:false,simnet:false,testnet_suffix:12}.network()));
 emit(107,Ok(Args{testnet:true,devnet:false,simnet:false,testnet_suffix:14}.network()));
 emit(108,Ok(Args{testnet:true,devnet:false,simnet:false,testnet_suffix:0}.network()));
 emit(109,Ok(Args{testnet:true,devnet:false,simnet:false,testnet_suffix:4294967295}.network()));
 emit(110,Ok(Args{testnet:false,devnet:true,simnet:false,testnet_suffix:12}.network()));
 emit(111,Ok(Args{testnet:false,devnet:false,simnet:true,testnet_suffix:12}.network()));
}
