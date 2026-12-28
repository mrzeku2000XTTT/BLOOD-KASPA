# BK-IVY-RECONCILE-006: independent expected arithmetic (source only)

Status: **41/41 expected literals agree with manual source arithmetic; 0/41 assertions executed.** These are reviewed expectations, not compiler results or native/VM execution results. No fixture, provider, requester, socket, elapsed-clock test, compiler, test runner, package import or build was invoked for this review. No production or frozen input source was edited. This report is an independent hand-derived table, not an alternate executable model.

## Exact scope and pins

- Architect review: PR #150 comment 8141811086. Main `fb8ce7d40367391934c8b81b61880b3acd3ef39d`; frozen prior #150 head `e3a81fdc9756d629ba0a93268de85302fe7bdc2d`; prior #143 provider dependency `15b0559d9adaf61dab7cd998f84fc6442b7655fa`.
- Frozen model path `blood-port/archive-lifecycle-failure-deadline-source-only/deadline/deadline_numeric_model_tests.blood`: 5,020 bytes, SHA-256 `638d50de85ec4ec61e90b355faf719a5083a28c070d80247f7fbe9b4da1970a6`, Git blob `0843f4618b6b6386a060906c6823f29b6a1e6a4a`. The staged model has the identical SHA-256. Line references below refer to this exact source.
- Minimal staged `workspace.blood` SHA-256 `b25db54d7d319e5719f58e98c4c4a5a73e8d0ebd67fa1ec2cbb80f254097f2da`: sole member `deadline-model`, toolchain `0.0.22`. Staged `deadline-model/package.blood` SHA-256 `f5236f139b1909c285d88a382ac4c819f2ef03200a48fa983a5422f4839a6cea`: package `kaspa_archive_bk005_deadline_model`, `src: "."`, `caps: []`, no explicit dependencies. No model source mutation.
- Frozen full provider source reviewed by reading `smt-live-client/peer_service.blood`, SHA-256 `6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac`. Its exact caps and checks are not changed by this review.

## Manual evaluation rules

All age and wait values below are integer nanoseconds. Let G = 1,170,000,000,000 (1170 s), S = 90,000,000,000 (90 s), Q = 2,000,000 (2 ms), U = 18,446,744,073,709,551,615 (`u64::MAX`, 2^64−1). Roster caps A = 13 physical accepts and B = 2 active slots. Commas below are digit separators only.

- Active decision, source lines 21–26: if run age r >= G, GlobalExpired. Otherwise if slot age s >= S, SlotExpired. Otherwise Poll(min(Q,S−s,G−r)). Both remaining quantities are positive before either subtraction; a near-limit poll can be as little as 1 ns.
- Listener decision, 33–38: given the caller's already-qualified roster invariant, first global expiry, then NoAccept when accepted >= A or active >= B. Otherwise no active slot yields Wait(min(S,G−r)); one active yields Wait(0) (nonblocking listener poll, not a terminal result).
- Final decision, 43–46: true exactly when remaining==0, accepted==A, completed==A, and both pre- and post-marker elapsed observations are strictly below G. Inputs represent legitimate nondecreasing monotonic observations. This models the final success gate, not marker emission itself.

## 41 literal assertions

The source contains exactly five named groups. In the tables, `active(r,s)` and `listener(r,a,b)` list the exact input tuple; `final(pre,post,a,c,remaining)` lists fields in model argument order. `P` means Poll, `W` means Wait, `GE` GlobalExpired, `SE` SlotExpired, `NA` NoAccept. The result column is manually derived and matches the expected source literal (including false assertions).

### 1. `BK005 MODEL exact global limit wins over healthy reader` (6)

| # | Line | Exact inputs | Manual boundary arithmetic | Expected |
|---:|---:|---|---|---|
| 1 | 49 | active(0,0) | min(Q,S,G)=Q | P(2,000,000) |
| 2 | 50 | active(1,169,999,999,998;60,000,000,000) | G−r=2; S−s=30,000,000,000 | P(2) |
| 3 | 51 | active(1,169,999,999,999;60,000,000,000) | G−r=1; S−s=30,000,000,000 | P(1) |
| 4 | 52 | active(1,170,000,000,000;60,000,000,001) | r=G, no subtraction | GE |
| 5 | 53 | active(1,170,000,000,001;60,000,000,002) | r=G+1 | GE |
| 6 | 54 | active(1,170,000,000,000;89,999,999,999) | r=G even with S−s=1 | GE |

### 2. `BK005 MODEL coincident global and slot expiry remains global` (6)

| # | Line | Exact inputs | Manual boundary arithmetic | Expected |
|---:|---:|---|---|---|
| 7 | 58 | active(1,169,999,999,999;90,000,000,000) | r=G−1; s=S; no poll | SE |
| 8 | 59 | active(1,170,000,000,000;90,000,000,000) | r=G; s=S; global check first | GE |
| 9 | 60 | active(1,170,000,000,001;90,000,000,001) | r=G+1; s=S+1; global first | GE |
| 10 | 61 | active(1,000,000,000;89,999,999,999) | S−s=1; G−r=1,169,000,000,000 | P(1) |
| 11 | 62 | active(1,000,000,000;90,000,000,000) | r<G; s=S | SE |
| 12 | 63 | active(1,000,000,000;90,000,000,001) | r<G; s=S+1 | SE |

### 3. `BK005 MODEL minimum poll quantum and finite idle waiting` (15)

| # | Line | Exact inputs | Manual boundary arithmetic | Expected |
|---:|---:|---|---|---|
| 13 | 67 | active(1,169,998,000,000;0) | G−r=2,000,000=Q | P(2,000,000) |
| 14 | 68 | active(1,169,998,000,001;0) | G−r=1,999,999=Q−1 | P(1,999,999) |
| 15 | 69 | active(0;89,998,000,000) | S−s=2,000,000=Q | P(2,000,000) |
| 16 | 70 | active(0;89,998,000,001) | S−s=1,999,999=Q−1 | P(1,999,999) |
| 17 | 71 | listener(0;0;0) | a<A,b=0; min(S,G)=S | W(90,000,000,000) |
| 18 | 72 | listener(1,080,000,000,000;11;0) | G−r=90,000,000,000=S | W(90,000,000,000) |
| 19 | 73 | listener(1,080,000,000,001;11;0) | G−r=89,999,999,999=S−1 | W(89,999,999,999) |
| 20 | 74 | listener(1,169,999,999,999;12;0) | G−r=1; min(S,1)=1 | W(1) |
| 21 | 75 | listener(1,170,000,000,000;12;0) | r=G; global first | GE |
| 22 | 76 | listener(1,170,000,000,001;12;0) | r=G+1 | GE |
| 23 | 77 | listener(1,169,999,999,999;12;1) | r<G,a<A,b<B, active reader skips blocking wait | W(0) |
| 24 | 78 | listener(1,170,000,000,000;12;1) | r=G despite otherwise legal open slot | GE |
| 25 | 79 | listener(0;2;2) | r<G,b=B, no accept | NA |
| 26 | 80 | listener(0;13;1) | r<G,a=A, no accept | NA |
| 27 | 81 | listener(1,170,000,000,000;13;1) | r=G despite a=A; global first | GE |

### 4. `BK005 MODEL final marker crossing never authorizes success` (9)

| # | Line | Exact inputs | Manual boundary arithmetic | Expected |
|---:|---:|---|---|---|
| 28 | 85 | final(0;0;13;13;0) | exact roster; both ages<G | true |
| 29 | 86 | final(1,169,999,999,998;1,169,999,999,999;13;13;0) | exact roster; ages G−2 and G−1 | true |
| 30 | 87 | final(1,170,000,000,000;1,170,000,000,000;13;13;0) | exact roster; pre and post =G | false |
| 31 | 88 | final(1,169,999,999,999;1,170,000,000,000;13;13;0) | pre=G−1, post=G | false |
| 32 | 89 | final(1,169,999,999,999;1,170,000,000,001;13;13;0) | pre=G−1, post=G+1 | false |
| 33 | 90 | final(0;1;12;12;1) | remaining!=0 and roster not exact | false |
| 34 | 91 | final(0;1;13;12;1) | remaining!=0 and completed!=A | false |
| 35 | 92 | final(0;1;14;14;0) | both counts=A+1; not exact | false |
| 36 | 93 | final(0;1;13;12;0) | completed!=A despite no remaining | false |

Rows 33, 35 and 36 exercise defensive negative combinations not reachable after the actual valid-roster invariant or completed bounded loop; they are not claims that the real owner can enter those states. Row 34 is an incomplete roster. Reaching the final marker is not itself successful completion: the real post-marker guard can still return 2.

### 5. `BK005 MODEL bounded arithmetic at maximal elapsed observations` (5)

| # | Line | Exact inputs | Manual boundary arithmetic | Expected |
|---:|---:|---|---|---|
| 37 | 97 | active(18,446,744,073,709,551,615;0) | U>=G; return before subtract | GE |
| 38 | 98 | active(0;18,446,744,073,709,551,615) | r<G; U>=S; return before subtract | SE |
| 39 | 99 | active(18,446,744,073,709,551,615;18,446,744,073,709,551,615) | U>=G and U>=S; global first | GE |
| 40 | 100 | listener(18,446,744,073,709,551,615;0;0) | U>=G; no subtraction | GE |
| 41 | 101 | final(1,169,999,999,999;18,446,744,073,709,551,615;13;13;0) | pre=G−1; U>=G at post-check | false |

Independent counts from source lines: 6 + 6 + 15 + 9 + 5 = 41. All five group names match the exact frozen source. Every expected result is determined by the displayed literal comparisons/subtractions/minimum; no generated vectors and no execution receipts.

## Cross-check to frozen provider and limits of the model

- Provider lines 2–3 cap total physical accepts at 13 and active reader slots at 2. Lines 72–77 enforce count invariants first, sample run age, return 2 at `>=G`, then choose listener wait under those caps. The model's listener branch describes only the wait decision under prior invariants. A real poll/accept may fail or time out (provider 78–98), outside the model.
- Provider lines 101–105 and 124–128 perform the same two pre-poll clamps (initial poll and failure-flush poll): global `>=G` first, slot `<S`, then min(Q,S−age,G−run_age). The model's `SlotExpired` means the source does not poll at a slot age `>=S`; actual terminal handling still uses subsequently observed elapsed age and the independent terminal classifier. The title “minimum poll quantum” is a minimum-of-bounds arithmetic test, not a claim 2 ms is a minimum waiting duration; Q is an upper bound on requested poll delay.
- Provider lines 163–168 require complete roster and both pre/post marker elapsed checks. `model_final_success` restates these checks under the loop's invariants. Its false synthetic count cases are defensive model checks only. It does not assert atomically publishing accepted capture/receipt, native teardown success or a hard elapsed wall cutoff. Real accepted results require all the separately reviewed ownership, cleanup, state and receipt gates.
- With u64 elapsed inputs the two subtractions are reached only when r<G and s<S, so the numeric relative-delay calculations cannot underflow or overflow. U tests validate *expected branch ordering*. They do **not** model absolute `now+delay` additions in provider 105/128, conversion or behavior of the clock/poll service, monotonic wrap/reversal, or elapsed calculation `now-start` itself. Valid monotonic observations and the roster invariant are explicit model assumptions; an inverted pre/post observation is outside the stated valid domain. An absolute clock near u64 max is not proven safe by this model.
- Global expiry wins at a sampled pre-poll/next owner gate even if a reader is otherwise healthy or slot-expired at that sample. A crossing during an asynchronous poll, status processing, close or log can only be acted on when sampled; the final two checks forbid claiming ordinary successful return at/after their observed cap. No hard 1170-second preemptive wall guarantee, genuine 90/1170 elapsed timing, actual socket/I/O, typed H2 setup behavior, ownership process cleanup, real external peer, current/live chain authority, or #138/#143 runtime/reproducibility resolution follows from these tests.
- Coverage is sufficient and internally correct for the **frozen finite numeric proposal**: G−1/G/G+1, S−1/S/S+1, competing expiry precedence, Q/Q−1 clamp, idle remaining S/S−1, immediate active listener poll, caps, final marker crossing, bad roster and u64 maximal expired inputs. Additional numerical cases (equal slot/global remaining under both caps; min-clamp Q+1; isolated accepted/active cap+1 despite invalid real roster) would be optional strengthening of a future separately approved expanded model, not a required change to the frozen 41 or grounds for misrepresenting its scope. Do not edit the frozen source or add cases to this bounded one-shot plan.

Disposition: static arithmetic correspondence accepted for the exact 5-group/41-assertion proposal only; compilation, execution, runtime assertions, actual timing and deployment remain unrun. No score increase or protocol completion claim.
