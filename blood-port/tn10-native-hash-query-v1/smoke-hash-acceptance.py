"""NOT APPLIED. Not a runner.

Successor acceptance for the existing smoke.py owner. smoke.py is not
modified and these functions are never called. Running this file refuses.
"""

TARGET = "7c5de0d41b43cad54969d76a1cca09430ea838dfb6a02251f570d5451cf7e577"


def prospective_before_ingest(cmd, tree, m, prefix, directory):
    """No recovered progress. Uses the existing smoke.py cmd/tree helpers."""
    assert TARGET == m["target"]
    before = tree(directory)
    status = cmd("status", prefix)[0]
    assert status["currentProgress"] is None
    cmd("query", prefix, "hash", TARGET, fail=True)
    assert tree(directory) == before


def prospective_after_ingest(cmd, tree, m, prefix, directory):
    """After the existing ingest. Same public target as row 2."""
    assert TARGET == m["target"]
    status = cmd("status", prefix)[0]
    progress = status["currentProgress"]
    generation = progress["generationDigest"]
    catalog = progress["catalogDigest"]
    row = cmd("query", prefix, "row", 2)[0]
    assert row["id"] == TARGET and not row["admittedCurrent"] and not row["writeAllowed"]
    assert row["localStatus"] == "MissingAuthenticatedStatus"
    before = tree(directory)
    hashed = cmd("query", prefix, "hash", TARGET)[0]
    assert hashed == row
    status = cmd("status", prefix)[0]
    assert status["currentProgress"]["generationDigest"] == generation
    assert status["currentProgress"]["catalogDigest"] == catalog
    assert tree(directory) == before
    cmd("query", prefix, "hash", "abc", fail=True)
    cmd("query", prefix, "hash", "0x" + TARGET, fail=True)
    cmd("query", prefix, "hash", TARGET + " ", fail=True)
    cmd("query", prefix, "hash", "ff" * 32, fail=True)
    cmd("query", prefix, "hash", "11" * 32, fail=True)
    # Detached is the owner UnknownRow when startup candidate does not bind
    # through the existing row. The existing smoke owner has no separate
    # detached command and this successor does not build a fake Snapshot.
    assert tree(directory) == before


if __name__ == "__main__":
    raise SystemExit("tn10-native-hash-query acceptance is not a runner")
