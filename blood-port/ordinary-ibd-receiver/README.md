# Ordinary IBD receiver for the final range header

This opt-in workspace addresses the receiver side of the [range reported on PR #4](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/4). It preserves the checked-in peer snapshots, Ivy's separate sender work and the historical verification receipts. Existing consumers keep their old behavior until they adopt the staged receiver.

## Why a 1,025th header is possible

At [Rusty Kaspa v2.3.0](https://github.com/kaspanet/rusty-kaspa/tree/2607c4629fe3eddad4e957247c6955358fc96e04), the [ordinary request handler](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/protocol/flows/src/v10/request_headers.rs#L40-L88) uses a 1,024-entry budget for the Custom450 fixture. The [range routine](https://github.com/kaspanet/rusty-kaspa/blob/2607c4629fe3eddad4e957247c6955358fc96e04/consensus/src/processes/sync/mod.rs#L91-L110) checks the next merge set against that budget before filtering ancestors. It then appends the highest reached block. The byte-based chunker can carry all 1,025 headers in a single message.

The frozen receiver rejects this message before issuing RequestNextHeaders. The candidate selects a bounded 1,025-header decoder only in the ordinary Headers phase. The generic decoder and antipast retain 1,024. The pruning code and shared constant are unchanged. Both paths reuse the same parser, 20 MiB wire and canonical limits, and expanded-parent checks. The session still caps total headers at 4,096.

## Run locally

Use Python 3.10+, protoc, Blood 0.0.22 and Clang 19. From this directory, provide a checkout at the pinned Rust commit or a corpus root containing the exact archive and four pinned source files listed in fixture.py.

```sh
python3 -B verify.py --reference /path/to/rusty-kaspa
```

To retain the candidate workspace without generating the large archive-specific tests, pass a new directory outside the frozen source tree.

```sh
python3 -B stage.py /tmp/ordinary-ibd
cd /tmp/ordinary-ibd
blood check
blood test session --engine vm
```

The verifier stages two fresh temporary workspaces. It runs the 18 prior session tests plus three small guards on the VM. It adds six large cases for the native release run. In the comparison test, the original must refuse 1,025 headers without an ACK. The candidate must accept the same message on versions 10 and 11, acknowledge both batches, reach HeaderGate only after DoneHeaders and refuse unvalidated advancement.

## Evidence and limits

The Python model checks all 1,200 header IDs, reconstructs the selected path from archive rows 0 through 1,199 and uses the existing independent header serializer with the official protobuf schema. Its merge-set ordering relies on this specific retained prefix and its blue scores. The Rust sender is not executed. Both native runs consume identical generated wire bytes.

| Range | Headers | Encoded bytes |
| --- | ---: | ---: |
| 0 to 1,026 | 1,025 | 443,807 |
| 1,026 to 1,199 | 173 | 74,597 |

The candidate checks every ordered header ID and Merkle root. SHA-256 of the concatenated 1,198 pairs is `739b7f8ee594a2b799e6d772cec67ff70b4edefc1710c9b9ce7619e714501eff`. Additional checks cover 1,024, 1,026, a truncated last record, duplicate chunks, premature delivery, wrong route, exact timeout, antipast and an over-budget session with a synthetic starting count.

The four initial large tests hit the default VM's 64 MiB allocation limit. All six large cases run on native only. Custom450 skips proof of work. This exercise covers structural transport and state-machine behavior only. It opens no network connection, does not validate current consensus and cannot authorize state changes.
