"""Check-only operator handoff for an offline-node output path.

This module is not imported by blood-port/tn10-native-node/test.sh.
It does not build, copy, create, or launch a node. main() always refuses.
"""

import os
import stat
import sys


def destination_absent(path):
    """Accept only an absolute path that lstat cannot see.

    The parent must already exist, must be a real directory, and must
    not be a symlink. An existing path, including a symlink, is refused
    because lstat succeeds. Nothing is created or replaced.
    """
    if not isinstance(path, str) or path == "":
        raise ValueError("destination must be a non-empty string")
    if not os.path.isabs(path):
        raise ValueError("destination must be absolute")
    try:
        os.lstat(path)
    except FileNotFoundError:
        pass
    except OSError as exc:
        raise ValueError("destination cannot be inspected") from exc
    else:
        raise ValueError("destination must be absent")
    parent = os.path.dirname(path)
    if parent == "" or parent == path:
        raise ValueError("destination parent must exist")
    try:
        info = os.lstat(parent)
    except FileNotFoundError as exc:
        raise ValueError("destination parent must exist") from exc
    except OSError as exc:
        raise ValueError("destination parent cannot be inspected") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError("destination parent must not be a symlink")
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError("destination parent must be a directory")


def main(argv=None):
    del argv
    sys.stderr.write("tn10-native-output-guard refuses to copy or launch\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
