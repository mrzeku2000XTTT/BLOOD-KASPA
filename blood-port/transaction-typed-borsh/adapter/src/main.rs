// Source-derived Borsh layout for the pinned Rusty Kaspa types.
// This crate does not compile the original workspace Transaction type.
// Field order follows 2607c4629fe3eddad4e957247c6955358fc96e04.
// See README.md in this directory for the source spans.

use borsh::BorshSerialize;
use borsh_derive::BorshSerialize;
use std::fs;
use std::process::Command;

#[derive(BorshSerialize)]
struct Hash([u8; 32]);

#[derive(BorshSerialize)]
struct SubnetworkId([u8; 20]);

#[derive(BorshSerialize)]
struct SigopCount(u8);

#[derive(BorshSerialize)]
struct ComputeBudget(u16);

#[derive(BorshSerialize)]
enum ComputeCommit {
    SigopCount(SigopCount),
    ComputeBudget(ComputeBudget),
}

#[derive(BorshSerialize)]
struct TransactionOutpoint {
    transaction_id: Hash,
    index: u32,
}

#[derive(BorshSerialize)]
struct TransactionInput {
    previous_outpoint: TransactionOutpoint,
    signature_script: Vec<u8>,
    sequence: u64,
    compute_commit: ComputeCommit,
}

#[derive(BorshSerialize)]
struct ScriptPublicKey {
    version: u16,
    script: Vec<u8>,
}

#[derive(BorshSerialize)]
struct CovenantBinding {
    authorizing_input: u16,
    covenant_id: Hash,
}

#[derive(BorshSerialize)]
struct TransactionOutput {
    value: u64,
    script_public_key: ScriptPublicKey,
    covenant: Option<CovenantBinding>,
}

#[derive(BorshSerialize)]
struct Transaction {
    version: u16,
    inputs: Vec<TransactionInput>,
    outputs: Vec<TransactionOutput>,
    lock_time: u64,
    subnetwork_id: SubnetworkId,
    gas: u64,
    payload: Vec<u8>,
    storage_mass: u64,
    id: Hash,
}

fn hash(bytes: [u8; 32]) -> Hash {
    Hash(bytes)
}

fn zeros32() -> Hash {
    hash([0u8; 32])
}

fn input(id: [u8; 32], index: u32, script: Vec<u8>, sequence: u64, commit: ComputeCommit) -> TransactionInput {
    TransactionInput {
        previous_outpoint: TransactionOutpoint { transaction_id: hash(id), index },
        signature_script: script,
        sequence,
        compute_commit: commit,
    }
}

fn output(value: u64, version: u16, script: Vec<u8>, covenant: Option<CovenantBinding>) -> TransactionOutput {
    TransactionOutput {
        value,
        script_public_key: ScriptPublicKey { version, script },
        covenant,
    }
}

fn tx(
    version: u16,
    inputs: Vec<TransactionInput>,
    outputs: Vec<TransactionOutput>,
    payload: Vec<u8>,
    id: Hash,
) -> Transaction {
    Transaction {
        version,
        inputs,
        outputs,
        lock_time: 8,
        subnetwork_id: SubnetworkId([0u8; 20]),
        gas: 0,
        payload,
        storage_mass: 0,
        id,
    }
}

fn range_bytes(start: u8, end: u8) -> Vec<u8> {
    (start..=end).collect()
}

fn repeat(byte: u8) -> [u8; 32] {
    [byte; 32]
}

fn upstream_v0() -> Transaction {
    let script = vec![
        0x76, 0xa9, 0x21, 0x03, 0x2f, 0x7e, 0x43, 0x0a, 0xa4, 0xc9, 0xd1, 0x59, 0x43, 0x7e, 0x84, 0xb9, 0x75, 0xdc,
        0x76, 0xd9, 0x00, 0x3b, 0xf0, 0x92, 0x2c, 0xf3, 0xaa, 0x45, 0x28, 0x46, 0x4b, 0xab, 0x78, 0x0d, 0xba, 0x5e,
    ];
    let mut payload = Vec::new();
    let mut i = 0u8;
    while payload.len() < 100 {
        payload.push(i);
        i = i.wrapping_add(1);
    }
    let mut fixture = tx(
        0,
        vec![
            input(
                [
                    0x16, 0x5e, 0x38, 0xe8, 0xb3, 0x91, 0x45, 0x95, 0xd9, 0xc6, 0x41, 0xf3, 0xb8, 0xee, 0xc2, 0xf3, 0x46, 0x11,
                    0x89, 0x6b, 0x82, 0x1a, 0x68, 0x3b, 0x7a, 0x4e, 0xde, 0xfe, 0x2c, 0x00, 0x00, 0x00,
                ],
                0xfffffffa,
                range_bytes(0x00, 0x1f),
                2,
                ComputeCommit::SigopCount(SigopCount(3)),
            ),
            input(
                [
                    0x4b, 0xb0, 0x75, 0x35, 0xdf, 0xd5, 0x8e, 0x0b, 0x3c, 0xd6, 0x4f, 0xd7, 0x15, 0x52, 0x80, 0x87, 0x2a, 0x04,
                    0x71, 0xbc, 0xf8, 0x30, 0x95, 0x52, 0x6a, 0xce, 0x0e, 0x38, 0xc6, 0x00, 0x00, 0x00,
                ],
                0xfffffffb,
                range_bytes(0x20, 0x3f),
                4,
                ComputeCommit::SigopCount(SigopCount(5)),
            ),
        ],
        vec![output(6, 0, script.clone(), None), output(7, 0, script, None)],
        payload,
        hash([
            0x32, 0xc8, 0x04, 0x37, 0x93, 0xc1, 0x0e, 0x27, 0x03, 0xf8, 0xcf, 0xc4, 0x44, 0xf9, 0x88, 0x63, 0x30, 0x86, 0xa1,
            0x1d, 0x34, 0xb5, 0xcd, 0x71, 0x80, 0x8d, 0xdb, 0xca, 0x48, 0xd0, 0xdf, 0x42,
        ]),
    );
    fixture.gas = 9;
    fixture
}

fn v0_budget() -> Transaction {
    tx(
        0,
        vec![input(
            repeat(0x11),
            1,
            vec![0xab],
            2,
            ComputeCommit::ComputeBudget(ComputeBudget(256)),
        )],
        Vec::new(),
        Vec::new(),
        zeros32(),
    )
}

fn v1_count() -> Transaction {
    tx(
        1,
        vec![input(repeat(0x11), 1, vec![0xab], 2, ComputeCommit::SigopCount(SigopCount(3)))],
        Vec::new(),
        Vec::new(),
        zeros32(),
    )
}

fn covenant_some() -> Transaction {
    tx(
        0,
        Vec::new(),
        vec![output(
            6,
            0,
            Vec::new(),
            Some(CovenantBinding { authorizing_input: 4, covenant_id: hash(repeat(0x22)) }),
        )],
        Vec::new(),
        zeros32(),
    )
}

fn covenant_none() -> Transaction {
    tx(1, Vec::new(), vec![output(6, 0, Vec::new(), None)], Vec::new(), zeros32())
}

fn encode(value: &impl BorshSerialize) -> Vec<u8> {
    borsh::to_vec(value).expect("borsh encode")
}

fn hex(bytes: &[u8]) -> String {
    const DIGITS: &[u8; 16] = b"0123456789abcdef";
    let mut out = String::with_capacity(bytes.len() * 2);
    for byte in bytes {
        out.push(DIGITS[(byte >> 4) as usize] as char);
        out.push(DIGITS[(byte & 0x0f) as usize] as char);
    }
    out
}

fn checksum(lock: &str, name: &str) -> String {
    let needle = format!("name = \"{name}\"");
    let mut after = false;
    for line in lock.lines() {
        if line.trim() == needle {
            after = true;
        } else if after && line.trim().starts_with("checksum = ") {
            return line.trim().trim_start_matches("checksum = ").trim_matches('"').to_string();
        } else if after && line.trim().starts_with("name = ") {
            after = false;
        }
    }
    String::new()
}

fn rustc_version() -> String {
    let output = Command::new("rustc").arg("--version").output().expect("rustc --version");
    String::from_utf8_lossy(&output.stdout).trim().to_string()
}

fn main() {
    let vectors = [
        ("upstream_v0", encode(&upstream_v0())),
        ("v0_budget", encode(&v0_budget())),
        ("v1_count", encode(&v1_count())),
        ("covenant_some_v0", encode(&covenant_some())),
        ("covenant_none_v1", encode(&covenant_none())),
    ];
    let manifest = env!("CARGO_MANIFEST_DIR");
    let lock = fs::read_to_string(format!("{manifest}/Cargo.lock")).unwrap_or_default();
    let borsh_checksum = checksum(&lock, "borsh");
    let derive_checksum = checksum(&lock, "borsh-derive");
    let toolchain = rustc_version();
    let mut body = String::new();
    body.push_str("{\n");
    body.push_str("  \"adapter\": \"source-derived\",\n");
    body.push_str("  \"pin\": \"2607c4629fe3eddad4e957247c6955358fc96e04\",\n");
    body.push_str("  \"original_workspace_transaction_compiled\": false,\n");
    body.push_str(&format!("  \"toolchain\": \"{toolchain}\",\n"));
    body.push_str(&format!("  \"borsh\": {{\"version\": \"1.8.1\", \"checksum\": \"{borsh_checksum}\"}},\n"));
    body.push_str(&format!(
        "  \"borsh_derive\": {{\"version\": \"1.8.1\", \"checksum\": \"{derive_checksum}\"}},\n"
    ));
    body.push_str("  \"vectors\": [\n");
    for (index, (name, bytes)) in vectors.iter().enumerate() {
        let comma = if index + 1 == vectors.len() { "" } else { "," };
        body.push_str(&format!(
            "    {{\"name\": \"{name}\", \"length\": {}, \"hex\": \"{}\"}}{comma}\n",
            bytes.len(),
            hex(bytes)
        ));
    }
    body.push_str("  ]\n}\n");
    fs::write(format!("{manifest}/receipt.json"), &body).expect("write receipt");
    for (name, bytes) in &vectors {
        println!("{name} {}", bytes.len());
    }
    println!("borsh {borsh_checksum}");
    println!("borsh-derive {derive_checksum}");
    println!("toolchain {toolchain}");
}
