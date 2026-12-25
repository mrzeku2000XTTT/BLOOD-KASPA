# Verification receipts
Pinned Blood 0.0.22 / LLVM-clang19, source-only staged combined workspace, offline; independent Python oracle used the supplied original public reference fixture and pre-existing independently generated archive/sync receipts.
- Actual VM 1/1 PASS, no compiler refusals.
- Actual native release 2/2 PASS, no compiler refusals, check clean and zero lint findings.
- Original 251 public captured TN10 headers independently matched all canonical BlockHash identities and original full bundle pin f6ece4c1bf1b9c121d7390515d771ac7d1215948fc8cb8f5697f0d5f1d60cfa1. Native source-bound verification created 251 header evidence records, ten canonical isolated bodies comprising 29 original transactions, and existing partial sync source evidence across seven actual phases.
- 16 physical candidate page catalogs; final occupancy [20,15,14,16,11,15,20,12,20,20,14,19,23,14,9,19]. Seven changed pages on isolated-body staging [0,2,7,8,12,13,15], nine reused; later exact page manifests reused untouched. BTreeMap returns all 251 IDs; six distinct provenance records for row8 after sync6. Final index has 270 distinct evidence, **not 270 admitted blocks**.
- Actual archive predecessor4994→4996→5000 original replay data, then durable archive selection row4996→5000→4996→5000, 6,816/6,820 UTXO rows, exact existing MuHash witnesses and 64-shard journal manifests. Reversal returns archival state only; current TN10 remains unauthorized. Current partial acquisition phases0..6 and exact original route/wire evidence reopened independently, including source pin, checkpoint pin, catalog root, route state and source rebind.
- Independent Python rebuilt every page-manifest and combined-index digest, plus all seven 992-byte KBGLCAT1 receipts. Actual native compared them byte-hash-for-byte and read the previous global selection after the archive/sync/page component pointers had already advanced, then committed each exact successor.
- Wrong archived witness, incomplete current source pool, wrong roster, stale plan, corrupted exact immutable page manifest all refused; after exact page restoration reopen succeeded. Final archive index reconstructed from persisted 6,820 rows. Current admissions=0, current state activation=false.

| Global revision | Archive row | Evidence | SHA256 of selection receipt |
|---:|---:|---:|---|
| 0 | 4996 | 252 | 2ad24c8544fc2aff2f4ee4859f378a40cebb57228bcbe931e746959d8d2c0b80 |
| 1 | 5000 | 263 | aa319ceb428bc9a45de9de5190132236d51b668d28d7bd9175cae71df6b3a31c |
| 2 | 5000 | 264 | 13f101d3c69bc100af14428179d1716f744b991a0e73d24b0127281d84dc54af |
| 3 | 4996 | 266 | a3f8231a22b142a49a5c2189781612bbec8deb4b13d597cf4b0ebc21992c9e3f |
| 4 | 4996 | 266 | 9e524ac56c44649ec34e1cc29462f21ef2129342699976d3fb2baa96a66f530f |
| 5 | 5000 | 267 | 628d1b1e69e21949c477f5f54b29055b59b1fc952357b1a54086d9c416cbe720 |
| 6 | 5000 | 270 | ee29b8e693c926fe36f3c531d3ccb95cea525ab5ee53f9829d504d13ec4bfd85 |

Production and independent-oracle SHA256:
353667d58baa0bcddb40183c3c4a80ab9f4cb071dde1817155b74452fde2e0ec  catalog.blood
0d0af1e3f7d99d15def0489b71a99c27ef6713dda9078d3c9e195da44a54c71c  disk.blood
67a3e3ae2c4fe8c6c5d759aac22556d6517dbcdc550af9ed8272a85ec6752d9f  package.blood
5dbe0795f83f00b919702e3fcb7846cd98f0043d4ba302150b90f0643bd8a48e  oracle.json

Narrow appended read-only generation accessors in three existing packages; no byte formats, write methods, or authority checks changed. Combined checks above compile and invoke each accessor. New production digest:
- archive-indexed-persistent-state/disk.blood 3a9974b639977a30863d433c01934f600f0084881aed866242aeda3d4704ff60
- node-candidate-storage/disk.blood 2f8aa3ae6189c1b7617bc76c7d4dc16452b4a23d9d6f1a9e14855d6ce9af289f
- tn10-sync-progress-store/disk.blood c712c5444a2d9e2c63ea4e1389739d50802a704c4dd08868089b60ef260b09da

## Actual native executable crash / external authority probe
- ./test.sh crash passed: one owned native Blood executable initialized global generation0, then advanced the actual inner archive/sync/page pointers to generation1 while leaving the 992-byte published pointer at generation0. The Python supervisor independently hashed every new inner pointer and the old global receipt, sent SIGKILL to the blocked private child, and checked the exact same bytes remained. Fresh native process independently reconstructed and reopened old immutable component generations, recomputed the same staged successor, then published the exact generation1 marker. A second fresh process independently reopened it, rebuilt 6,820 archival UTXOs, resolved exact 263 candidate-evidence records (zero admissions). All inner pointer bytes and global marker SHA matched independent oracle.
- ./test.sh privacy passed: separate package tried to call private load to bypass the public selection boundary; compiler refused unbound_name (kaspa.node_checkpoint_catalog.load). No public constructor for View/Plan/Roster fields.
- Both scripts compiled all actual dependency sources and reported zero lint findings before native build/external denial.
