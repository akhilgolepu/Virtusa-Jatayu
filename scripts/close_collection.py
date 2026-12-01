"""python -m scripts.close_collection [--root data]

Closes the remote collection (evaluator round 14): revokes every invite, writes <root>/remote/CLOSED (the server and
every import then refuse new test clips), and freezes the real test manifest hash with the existing mechanism
(eval/real_test.freeze_manifest -> eval/frozen.sha256 for data/). It does NOT create the evaluator's release file."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from jatayu import config
from scripts import remote_invites as ri


def close(root: Path) -> str:
    from eval.real_test import freeze_manifest
    from scripts.import_real import _locked

    root = Path(root)

    def revoke_all(invites):
        for i in invites:
            if not i["revoked"]:
                i["revoked"] = True
                i["revoked_at"] = ri.now().isoformat()

    ri.update(root, revoke_all)
    with _locked(root / "real" / "test"):  # no upload can be half-written while we close
        (ri.remote_dir(root) / "CLOSED").write_text(f"closed {ri.now().isoformat()}\n")
        return freeze_manifest(root)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=config.DATA_DIR)
    args = ap.parse_args(argv)
    h = close(args.root)
    print(f"collection closed: all invites revoked; real test manifest frozen ({h[:16]}…). No release file created.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
