# TN10 isolated loopback authority regression

Independent regression for the shared native Blood proof client + explicit public captured-frame fixture server. No duplicate native builds, no public peers, no current history/state import, no keys, funds, signing, mining, or remote writes. This is NOT a live ordinary TN10 proof capture. The fixture sends the exact archived configured-genesis proof frames previously obtained from an isolated official Rusty Kaspa v2.3.0 reference; it explicitly identifies itself as a fixture, never the Rust daemon.

The genuine captured 24-row persisted candidate (generation 7), older coherent 19-row candidate (generation 1), immutable public roster and recorded official proof are reused from the exact independently verified prior tests. The original stores are never modified. Each case uses its own disposable state copy; the fixture/network processes run in a fresh loopback-only network/PID namespace using the existing isolation preflight. All state-file digests in each original and disposable copy are checked around each client invocation.

## Cases

1. Correct TN10/v11 fixture, explicit local genesis diagnostic. Requires a real complete 251-chunk stream with the exact known configured genesis and LocalGenesisCannotAdvance, post-transfer generation recheck and no state or sync permissions.
2. The same real captured genesis proof against the genuine candidate's different actual declared pruning point in fixture-current mode. It must be refused at the terminal gate, despite a connection and exact routed proof request. An archived genesis receipt cannot establish a non-genesis pruning point.
3. A fixture advertising the wrong TN14 network and a fixture advertising v10. Each must fail the negotiated handshake before any proof request. A correctly labeled replay fixture must also fail when the consumer explicitly selects official reference mode.
4. A stale valid older sync-active marker alone in the newer store. The native progression must refuse before TCP connection or proof request.
5. A coherent older generation change while the connection is active. Fixture signals completion of handshake before sending the proof response and pauses. The consumer supplied current state is intentionally replaced in its disposable copy by the three genuine older active markers. Post-I/O state reread must refuse the stale generation, even though the exact public proof stream can be received. Only this fixture injection changes its active pointers; no runtime write is permitted. Restore original copied marker bytes afterward.
6. Repeat correct explicit diagnostic on a fresh equivalent copy, proving the other controls have not poisoned the original store.

Neither a successful fixture exchange, a known proof terminal nor an accepted diagnostic decides consensus or establishes a current synchronized node. The current point, target, source/generation, selected history and full weighted pruning proof validation, trusted data, SMT/UTXO import and atomic state adoption remain distinct gates.

## Reproduce

Use the shared verified native combined client and captured-proof fixture executable produced by the independent transport/runtime workers. Supply the actual old and latest persisted test directories and a privately hydrated pinned source tree. Run with an isolated loopback network namespace.

    outer="$(readlink /proc/self/ns/net)"
    unshare --user --map-root-user --net --pid --fork --kill-child=KILL \
      python3 verify.py /path/to/shared-client /path/to/fixture-server \
        /path/to/hydrated/source /path/to/older /path/to/latest \
        /scratch/new-work /scratch/receipt.json \
        --protoc /path/to/protoc --outer "$outer" --delayed

The delayed fixture test uses the native server's explicit HANDSHAKE COMPLETE BEFORE PROOF RESPONSE signal. The script refuses to label mere nonzero exits as an interoperability proof: it checks observed server connections/request counts, exact response identity on success, explicit refusal message and all state digests. The source and executable need to be ready before claiming measured results.

### Fixture-only queue preflight

The independently run first delayed fixture replay hit a real server-side queue limit: the Blood server's per-callback response-action ceiling was 64, while this specific archived proof legitimately has 252 frames. The client returned Bounds (observed even at the 1 MiB runtime cap). The fixture worker isolated this cause and is increasing only the fixture-stage server response queue for exact capture replay, not changing runtime consumer proof budgets. The standalone delayed probe can be run in the same loopback-only namespace using fixture_delay_probe.py and the shared executable. This preflight is not current proof adoption or a public peer test.

The revised fixture passed the independent delayed preflight with the actual runtime 1 MiB cap: one request, completed known-genesis proof after 2.016 seconds; no import or sync. See DELAY-PREFLIGHT.json. Combined client authority controls remain a separate check.

### Measured combined native regression

**8/8 actual isolated loopback cases passed**, using the exact shared compiled client and server. Both explicit genesis diagnostics received all 251 proof chunks and restated the same blocked local-genesis result. The real-genesis stream could not satisfy the actual non-genesis expected point; one connection and one field-48 request occurred, then the client refused with Proof. Wrong network, wrong v10 and fixture-as-official-reference each refused with Handshake after one connection and zero proof requests. One stale valid old active pointer refused before any TCP connection. The deterministic coherent old marker swap during the active handshake/proof transfer refused after one actual request, on the post-transfer stale generation check. Both disposable old/new original marker sets were restored; all 29 older and 70 latest original node files stayed byte-identical. No exact long captured response bytes or hex payloads occurred in the consumer binary.

See VERIFICATION.json for actual results, fixture/source/native executable digests, exact isolated namespace evidence and refusal text. This still proves only a read-only isolated historical wire and authority boundary, not ordinary current proof authentication or network synchronization.
