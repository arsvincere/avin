# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from pathlib import Path

OLD_HEADER = """\
# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────
"""

NEW_HEADER = """\
# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘
"""

ROOT_DIRS = (Path("avin"), Path("tests"), Path("bench"))
DRY_RUN = False


def update_file(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    if OLD_HEADER not in text:
        return False

    new_text = text.replace(OLD_HEADER, NEW_HEADER, 1)
    if not DRY_RUN:
        path.write_text(new_text, encoding="utf-8")
    return True


def main() -> None:
    updated = 0
    skipped = 0

    for root in ROOT_DIRS:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*.py")):
            if update_file(path):
                updated += 1
                print(f"[UPDATED] {path}")
            else:
                skipped += 1

    mode = "DRY RUN" if DRY_RUN else "APPLIED"
    print(f"\nDone ({mode}): updated={updated}, skipped={skipped}")


if __name__ == "__main__":
    main()
