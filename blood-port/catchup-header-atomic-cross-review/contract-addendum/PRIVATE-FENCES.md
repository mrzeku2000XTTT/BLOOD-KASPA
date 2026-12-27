# Future private owner fences (interface sketch only)

No constructors or executable code supplied. This is a narrow typed seam for the prior cross-review, not a new store or runtime. All types below private to one future authenticated common owner. Original pending-list record remains the single physical 0x3d ordered vector.

**Sample lineage.** Before any intrusive commit, exact preprocessing uses the owner-issued validated selected-chain header + GHOSTDAG to recompute expected header pruning point/sample. After equality of declared point, same owner may append the original PruningSamples 0x1d||headerID -> sampledID. Existing key/value must read back identical (stronger explicit physical-coherence fence, not a claim original idempotent() compares bytes). Never accept a caller's sample ID or key-prefix-only advancement. Correct earlier sample inserts can survive later header/point failure. Each successful native sample append returns the true same-owner observed next generation; old marker and flags unaffected. Rebind exact typed lineage only under existing owner guard. If another owner/profile/point/marker or unrelated generation intervenes, abort; no synthetic transfer permit.

    private ValidatedSampleFromPath {
        owner_epoch, same_graph_snapshot, exact_header_id,
        rederived_sample_id, exact_expected_old_row
    }
    private ExactSampleWrite {
        owner_epoch, before_generation, after_generation,
        exact_record_key, exact_value_hash
    }
    commit_sample(ValidatedSampleFromPath, observed_generation)
      -> ExactSampleWrite
    // Expected-present row returns no-op only after exact readback.

    commit_intrusive(ValidatedIntrusivePruningMove, latest_validated_generation)
      -> CommittedPendingTransition
    // Point + actual whole ordered marker + false flags in one batch.
    // Not an actual stream or body task permit.
    validate_new_catchup(CommittedPendingTransition, actual_negotiated_sink)
      -> CatchupRouteReady
    // Actual HST and sink separately, history to genesis, sample writes
    // only through explicit typed policy and latest observed generation,
    // re-read actual point. Failure retains committed transition/full list.

**Task-specific lineage.** Fresh actual restored-pending connection owns attempt, ordered marker position and a queue submission capability. Do not consider original hash-keyed group identity a task identity. In original register/end, tasks with same hash retain their distinct per-task block/virtual result senders. Only the *returned virtual task receiver from the exact nonempty Trusted submission* can produce a join receipt for that attempt. Same-hash ordinary/header-only work may be queued before/after; do not merge or pick another future's success. Preserve FIFO/parent group requeue ordering, and do not await a dependent completion while holding original group callback lock.

    private OwnedTrustedTaskTicket {
        owner_transition_id, owner_connection_attempt, ordered_global_index,
        expected_local_header_id, actual_local_full_gd_identity,
        private_actual_queue_submission, private_own_virtual_result_receiver
    }
    submit_expected_nonempty_trusted_body(CatchupRouteReady, position,
                                         verified_received_body)
      -> OwnedTrustedTaskTicket

    private ActualTrustedTaskJoin {
        owner_transition_id, owner_connection_attempt, ordered_global_index,
        actual_submission_identity, actual_known_or_new_body_status,
        exact_durable_body_record_identity, observed_generation
    }
    // Consumes that ticket's result. HeaderOnly success is not has_body.
    // Known-body path requires actual same-owner coherent body bytes.
    // New-body path requires actual body/tips/Pending atomic commit.
    collect_own_full_trusted_task(OwnedTrustedTaskTicket)
      -> ActualTrustedTaskJoin

A private attempt aggregator retains ordered unique per-position actual join capabilities (not a list of public reports). For each chunk <=99, wait for exact task-specific futures. Previous attempt's collected receipts cannot count toward new attempt. A cold/retry attempt submits each original marker position again; genuine already-body-available status returns original idempotent task result under the new attempt. Earlier successful body rows may survive later failure. Entire persisted marker unchanged until final actual success.

    private CompletedCurrentAttempt {
        owner_transition_id, owner_connection_attempt,
        exact_original_pending_value_hash, all_position_owned_joins,
        latest_guarded_same_owner_generation
    }
    // No public data-only constructor. Requires EXACT all positions across chunks.
    join_all_expected_positions(private_actual_attempt)
      -> CompletedCurrentAttempt
    clear_after_join(CompletedCurrentAttempt, exclusive_common_owner)
      -> committed_state
    // Under same actual owner guard prove latest genuine lineage,
    // same transition+point/profile and exact old 0x3d bytes,
    // all actual still-coherent has-body rows, legitimate own task success.
    // Exact replacement to eight zero bytes, NOT delete/shorten/clear flags.
    // If interrupted before clear, whole list and permissible prior writes
    // remain; if interrupted after, explicit empty marker. SMT/UTXO
    // recovery remains independently gated.

Real publication gate: no owner implementation may activate from the historical row211 cross observation, strict supplied raw bytes, public task reports, archived phase3 bundle or the source-only singleton helper. Until actual common physical owner and processor exist, none of the above private types may have a successful constructor. This note defines boundaries only; all tests remain UNRUN, no current/network/state action.
