# Actual native Blood positive short kernel write (PASS)

One fresh exact six-file native stage (18,409 bytes; source manifest `5ff9c20303155012ff22dd50f23bb9b25e9ed9b0fda5c782d6052fe0cc22e821`) completed with **2 picked / 2 executed / 2 passed, zero failed/skipped/refused**. Fourteen exact source pins verified, original source bytes unchanged. Compiler SHA256 `00ef5d447d5caaf6ee633e00cf645aeb4904c7fd9f0e381145721d99067bfc88`. Compiler check PASS, lint exit0 with two nonblocking unmarked-copy advice (Meter and Observed); not zero findings.

**Actual observed numeric results (native stdout, not staged/synthetic counts):**

| Item | Observed |
|--|--:|
| Sender SO_SNDBUF / accepted SO_RCVBUF | 8192 / 8192 bytes |
| Actual negotiated MSS / TCP_NOTSENT_LOWAT | 1012 / 1024 bytes |
| First requested grant / actual positive short | 16384 / **6072** bytes |
| Cumulative accepted before first true WouldBlock | 7084 bytes |
| Actual send_from calls | 7 |
| Actual positive shorts / WouldBlock | 4 / 2 |
| Total positive bytes accepted / exact peer oracle | **16384 / 16384** |
| Oracle drain calls | 5 |
| Uncertain count | false |

Receiver remained idle through first real short positive **before** first kernel WouldBlock. No busy retry spin; after actual backpressure, drained precisely accepted bytes and polled Writable, then continued the exact original staging suffix. Assertions required real post-block positive send, every peer byte matched independent fixture order, exact total and EOF, no phantom tail. Combined synthetic near-cap seed left 8MiB budget; actual only 16KiB accepted. The separate pure unknown-error/impossible-return-count test passed; this is **not** a native unknown-error test. Prior independently executed one-byte residual/cancel gate remains `f18ad468360bc0d8b6c76b92ff283606315049452d3a3e4fe91f191d02add294`.

Strict isolation: separate user/mount/net/PID namespace, only lo allowed and exact original isolation source SHA `7e42261c62ceb410fa3be62a36c287272d7e2800713c859f29ba43b52b98a66c`, original scratch/shared and parent /tmp read-only, fresh hard **256MiB** tmpfs. Peak 142,819,328 bytes (136.2MiB); parent /tmp free 4,083,863,552 bytes; min observed MemAvailable 7,733,170,176 bytes. Fixture-only std.os.Libc option setup/readback succeeded; actual positive writes through std.sys.Net.send_from, not raw libc sends. No public peer, endpoint argument, wallet, node DB, cache mutation outside private cap, deletion, retry or production capture activation. No second build.

**Still unrun**: actual unknown kernel return count and concurrent cancellation; integrated phase-bound live h2/grpc transport owner, its complete 64MiB aggregate proof, real user approval/endpoint, and proof validation. Nothing here establishes public synchronization or admissible chain state. Verification is confined to this native library/runtime socket property.

`VERIFICATION.json` captures actual lane receipts incl native stdout and resource measurements; `observed-sanitized.log` is exact sanitized execution output. Launcher/runner are retained only for separately authorized fresh isolated replay.
