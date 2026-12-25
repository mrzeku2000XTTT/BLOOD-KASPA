# Current TN10 node intake and authority gate

This is the first unified **current TN10** orchestration layer around the
existing actual verified header frontier, block queue, body decoder,
partial-window checkpoint and pruning comparison code. It does not claim
that missing history has been recovered. It is deliberately read-only and
does not own a storage writer, network peer, or general accepted-status
constructor.

- prepare(bundle,input,plan) accepts actual opaque fixed-target-proof bundle
  and sealed matching frontier plan. Rebind every visible row, fixed proof,
  candidate header and plan pin; visibility never elevates header status.
- refresh accepts only a monotone reveal plan from same immutable verified
  input/bundle. Hidden rows are not staged. It never turns observed ancestry
  into authenticated predecessor authority.
- offer_canonical / offer_wire use the existing canonical transaction or
  protobuf decoder, actual block-admission queue and exact body-isolation
  rule against original candidate header root. No external note_trusted or
  complete anchor supplied; actual isolated body remains WaitingHeaders.
  Wrong-root candidate can be replaced; already accepted body cannot be
  overwritten (duplicate exact bytes idempotent). Up to 64 staged bodies,
  1MiB each or 16MiB aggregate prototype limits.
- canonical_body exposes read-only original canonical evidence for a
  separate actual transaction-witness adapter. All input references are
  exact per transaction ordinal/input index, not fabricated UTXO rows.
  selected_commitments exposes visible conditional selected-parent header's
  declared UTXO/sequence values, not an authenticated state.
- attach_window and attach_predecessor_window bind current sealed partial
  window checkpoints to same full bundle pin, exact candidate/conditional
  parent identities and source row. Neither can import a current cache.
  attach_pruning_comparison records the genuine earlier MLS comparison
  assessment. Even original TN10 genesis comparison cannot authorize
  the distant partial current history.
- report and prepare_write expose actual local waiting reasons and concrete
  missing dependencies, including predecessor statuses, adopted processing
  pruning point, authenticated DAA/PMT windows, full contextual header and
  clock evidence, rooted accepted-past state/accepted merge bodies,
  contextual tx signatures/mass/finality, exact rewards, authenticated
  parent sequence lanes, both recomputed commitments, and current durable
  state/write authority. No supplied booleans or arbitrary snapshot
  content hashes clear these barriers. Evaluation of a WriteBlocked
  report is not a successful write. No Fs capability.

Actual public test: 251 original TN10 headers checked for declared-target
non-skip PoW; same capture first ten exact bodies (29 transactions, 103 input
references, 55 distinct outpoints). All ten original bodies pass actual
isolation, none has complete authenticated predecessor/accepted state.
Even in full relative visibility there are 42 external unresolved
references; zero current live admissions and zero writable candidates.
This is distinct from the earlier skipped-PoW Custom450 archival replay
and does not accept archival typed storage witnesses as current TN10.

A real positive path still needs an authenticated current predecessor-history
and processing-pruning-state producer, complete current sampled windows,
root-authenticated accepted-past UTXO and sequence lane state, validated
accepted merge transactions, reward/contextual checks and a current node
transactional writer. Current sibling APIs intentionally stop before that
authority. These are hard engineering blockers, not merely unavailable UI.

Run generate.py --check and test.sh with Blood 0.0.22 plus staged Clang19.
Source capture batch SHA256
e04a16f1c021b0aea8b1fb1935755080934c8472da41fb7ec081b44e089b364e;
bundle pin
f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1.
Upstream Rusty Kaspa v2.3.0 commit
2607c4629fe3eddad4e957247c6955358fc96e04.
