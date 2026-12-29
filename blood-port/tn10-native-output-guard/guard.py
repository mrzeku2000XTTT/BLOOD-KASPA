"""Check-only snapshot for an offline-node output path.

This module is not imported by blood-port/tn10-native-node/test.sh.
It does not build, copy, create, export, or launch a node. main() always
refuses. A returned snapshot is not publication permission.
"""

import os
import stat
import sys


class AbsentDestinationSnapshot:
    """Point-in-time absence record. Boolean false. Not a copy permit."""

    __slots__ = (
        "operator_root",
        "destination",
        "publication_permission",
        "held_directory_identity",
        "check_to_copy_race_closed",
    )

    def __init__(self, operator_root, destination):
        self.operator_root = operator_root
        self.destination = destination
        self.publication_permission = False
        self.held_directory_identity = False
        self.check_to_copy_race_closed = False

    def __bool__(self):
        return False


def _require_posix_parts(path, label):
    """Split an absolute POSIX spelling. Reject dot, dotdot, and escapes."""
    if not isinstance(path, str) or path == "":
        raise ValueError(label + " must be a non-empty string")
    if "\x00" in path or "\\" in path:
        raise ValueError(label + " must be a lexical posix path")
    if not path.startswith("/") or path.endswith("/"):
        raise ValueError(label + " must be absolute and must not end in a slash")
    parts = path.split("/")
    body = parts[1:]
    if parts[0] != "" or len(body) == 0:
        raise ValueError(label + " must name a path below the filesystem root")
    for part in body:
        if part == "" or part == "." or part == "..":
            raise ValueError(label + " rejects an empty, dot, or dotdot component")
    if "/" + "/".join(body) != path:
        raise ValueError(label + " is not in lexical form")
    return body


def snapshot_absent_destination(operator_root, destination):
    """Return a falsy check-only snapshot. It is not publication permission.

    operator_root is the explicit operator-approved private root. There is
    no default, environment value, or current-directory root. The
    destination must stay lexically inside that root. Dot, dotdot, and any
    symlink ancestor are refused. Nothing is created, copied, replaced, or
    exported. Passing this check does not close a check-to-copy race and
    does not authorize check-then-cp. A later publisher, outside this
    module, must hold a verified directory identity and use an atomic
    absent-only no-follow, no-replace publication.
    """
    root_parts = _require_posix_parts(operator_root, "operator root")
    dest_parts = _require_posix_parts(destination, "destination")
    if dest_parts[: len(root_parts)] != root_parts or len(dest_parts) == len(root_parts):
        raise ValueError("destination must stay lexically inside the operator root")
    current = ""
    for part in dest_parts[:-1]:
        current = current + "/" + part
        try:
            info = os.lstat(current)
        except FileNotFoundError as exc:
            raise ValueError("destination parent must exist") from exc
        except OSError as exc:
            raise ValueError("destination parent cannot be inspected") from exc
        if stat.S_ISLNK(info.st_mode):
            raise ValueError("symlink ancestor rejected")
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError("destination ancestor must be a directory")
    try:
        os.lstat(destination)
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise ValueError("destination cannot be inspected") from exc
    else:
        raise ValueError("destination must be absent")
    return AbsentDestinationSnapshot(operator_root, destination)


def main(argv=None):
    del argv
    sys.stderr.write("tn10-native-output-guard refuses to copy or launch\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
