"""BK006 one-shot qualification is SOURCE ONLY and deliberately unimplemented.

No runtime engine, compiler, command invocation, input/output, socket, clock,
fixture, or activation path is provided. A separately approved versioned
launcher with an exact reviewed guard and scope is required before execution.
"""

APPROVED = False
ASSIGNMENT = "BK-IVY-RECONCILE-006"
SOURCE_MANIFEST_SHA256 = "4e9763a02d5252152a06f4bb371ce964ccfa6a8972e654b24962c8a74ce4b995"


def main():
    raise RuntimeError("BK006 source-only plan, no execution implementation or authorization")


if __name__ == "__main__":
    raise SystemExit("BK006 source-only; no compiler or fixture execution authorized")
