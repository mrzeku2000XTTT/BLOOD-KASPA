# Blood native TN10 node lifecycle and checkpoint query

Actual native executable joining the existing Blood verified configured
genesis bootstrap, startup lifecycle, current recorded-evidence
coordinator, durable sync/catalog recovery, and existing read-only
checkpoint query. Pinned Rusty Kaspa 2.3.0
`2607c4629fe3eddad4e957247c6955358fc96e04`, Blood 0.0.22.

This is an **offline node assembly** milestone, not a synced Kaspa node.
No public listener, live peer transmission, current block admission,
active current UTXO state, mining, keys, signing or fund transfer is
available. The configured local one-block genesis state is independently
verified; this cannot manufacture current predecessor/accepted-past
history. The read-only query uses the actual pure native genesis P2P
protocol in-process to independently confirm configured bytes.
The main entry itself has no network capability.

## Commands

Use a fresh existing **private directory** and a dedicated prefix.
Keep exactly one lifecycle writer for a prefix, including when recovering
after an interruption. There is no claim of an inter-process exclusion
lock; the dirty marker prevents a normal clean-start command from
silently taking over a previous unfinished lifecycle.

```sh
blood-tn10-node --help
blood-tn10-node --offline-node init /private/dir/node
blood-tn10-node --offline-node status /private/dir/node
blood-tn10-node --offline-node ingest-recorded-evidence /private/dir/node
blood-tn10-node --offline-node query /private/dir/node row 2
blood-tn10-node --offline-node query /private/dir/node hash <64 hex>
blood-tn10-node --offline-node query /private/dir/node routes
blood-tn10-node --offline-node query /private/dir/node parents 0 64
blood-tn10-node --offline-node run /private/dir/node
# If and only if the prior process is confirmed stopped:
blood-tn10-node --offline-node recover /private/dir/node --prior-process-stopped
```

- `init` creates/verifies exact configured genesis image and lifecycle
  seal through actual startup module, reports initial status, and
  closes cleanly. Existing lifecycle refuses.
- `status` invokes the actual read-only startup verifier and the
  actual opaque recovery query. It never repairs or mutates any file.
- `ingest-recorded-evidence` explicitly populates an otherwise empty
  current evidence store: begin a clean verified lifecycle, use the
  original fixed header8, exact complete body8, original routed
  response for row7, independent [7,8] expanded pin, historical route
  retirement, exact row6 response on new route, and independent [6,7,8]
  expanded pin. Every actual storage generation and immutable candidate
  catalog digest is compared to the prior independent known-answer
  oracle, then the lifecycle cleanly closes. It refuses existing
  progress so it cannot overwrite or silently replace it. This is
  recorded original public evidence processing, not sending a request
  or claiming a live response from this run.
- `run` requires a clean prior marker, opens the actual durable
  startup lifecycle, validates the linked query and prints one started
  JSON object. The process waits for standard-input EOF, closes through
  actual startup API, and prints a stopped JSON object. A real
  SIGKILL leaves the verified open marker. On an already dirty state
  a normal run refuses without mutation.
- `recover ... --prior-process-stopped` is the explicit single-writer
  unclean recovery path, not automatic process takeover. It calls the
  actual startup recovery module, validates original source pins,
  configured genesis image and prior lifecycle, reconciles only the
  authenticated pending durable intent if applicable, then starts and
  shuts down on EOF just as run. Read-only status never performs this
  reconciliation. An already clean marker directs the operator to run.
- `query ... row|routes|parents|missing-inputs|hash` reopens exact verified
  state with no writes. For candidate rows both existing startup
  local predecessor index and existing checkpoint query are checked
  against the same opaque recovered source and exact blocked status.
  `hash` takes exactly 64 hexadecimal characters, either case, and no
  prefix or whitespace. It resolves that id through the existing startup
  `candidate` owner, binds the returned index with the existing `row`
  result, and emits the existing candidate JSON. Genesis-only,
  malformed, unknown, foreign, and detached lookups refuse. This is a
  historical CLI convenience. It is not a GetBlock RPC and it is not
  consensus parity. The pinned Rusty Kaspa 2.3.0 reference named for this
  scope is `service.rs` GetBlock lines 524-532, which reads a typed
  `request.hash`, and `hashes` `lib.rs` lines 157-165, which is a fixed
  decode, at `2607c4629fe3eddad4e957247c6955358fc96e04`. Those files were
  not re-fetched for this patch. `kaspa.nodecli.decode_hex`
  is the existing strict ASCII decoder, but that package depends on
  header, proof-of-work, and ghostdag, so this package does not import it.
  No existing startup or row function body was modified. Fresh runtime
  compatibility remains unverified.
  For this small partial pool the original251 transaction diagnostics
  are not present; missing-inputs refuses with unavailable scope
  rather than claiming no missing inputs. The separate larger
  blood-tn10-query fixed-source diagnosis remains supported.
  Page sizes are bounded 1..64.

Persistent artifacts comprise exact original genesis image, lifecycle
seal, actual immutable durable sync generation/intent and candidate
evidence catalog. They do not contain any accepted current UTXO state
or active peer session. Routes 403/404 in the final recorded-evidence
ingest are historical-only unresolved evidence requests, not transmit
authorizations or resumed sessions.

## Reproducible exact source

The fresh clean checkout intentionally stores large original transaction
body/receipt files as bounded verified ASCII checkpoint chunks. Before
running fixture generation manually, call
`python3 ../tn10-transaction-evidence/materialize.py`.
The test script performs this prerequisite automatically. It validates
plain and compressed lengths and SHA256s; refuses overwrite of any
existing differing files, and requires no network.

The restored public-body-source.json must have SHA256
`14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801`
and source-receipt.json SHA256
`c2b3ec3f8c4ff9859b320cc19c610d17fb1e5d5ac6795d50b709c58f16808dc8`.
Do not commit raw materialized files.

`generate.py --check` binds the independently recorded isolated
reference genesis capture pin/proof pin/image, three exact original
header source sets, independently computed lifecycle seals, and
previously verified progress/candidate digests. Fixture source is
derived from exact verified original sources in temporary workspace.
`test.sh` stages actual previous startup and query source libraries
(no second executable main), verifies with pinned native toolchain,
VM and native tests, builds the unified native Linux x86-64 executable,
and independently exercises startup/recovery/status as separate
processes. A separate test-only progress crash driver produces a
real original candidate-ahead cross-store interruption so production
recovery is tested against actual storage boundary. The production
executable does not include the fault-injection driver or any process
kill command. Set `OUTPUT_BIN=/your/private/path/blood-tn10-node`
to retain the binary.
