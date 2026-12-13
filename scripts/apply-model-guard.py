#!/usr/bin/env python3
"""Keep the MODEL_GUARD block inside the global OpenCode configuration.

    apply-model-guard.py TARGET SOURCE            write or replace the block
    apply-model-guard.py TARGET SOURCE --check    exit 1 if the block is missing or stale
    apply-model-guard.py TARGET SOURCE --remove   delete the block
"""

import sys
from jsonc_block import run_jsonc_block

MARKER = "MODEL_GUARD"
OWNED = ("model", "policies", "providers", "agents")


def main() -> int:
    return run_jsonc_block(sys.argv, marker=MARKER, owned=OWNED, doc=__doc__ or "")


if __name__ == "__main__":
    sys.exit(main())
