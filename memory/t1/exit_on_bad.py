"""T1: every phone check script ends in failure (exit 1) when it found a problem. One-time edit; prints what it changed."""
import re
import sys
from pathlib import Path

DIR = Path("/app/backend/tests/owner_app_v4")
FILES = """check_checking check_dec12_b check_dec12_c check_dec12_e check_g5_guide check_g5_masters check_g5_masters_phone check_p2_bank_files
check_p2_bank_tie check_p2_ceo_lock check_p2_guide_421 check_p2_haazri check_p2_haazri_slips check_p2_photo_window check_p2_refund_key
check_p2_refused_night check_p2_report_deep check_p2_retry_same_step check_p2_review21 check_p2_security_ledger check_p2_slip_carry check_p2_slip_send
check_p2_staff_delete_history check_p2_tds_deposit check_p2_trip_owner_fare check_phone check_photos check_photos41 check_registers check_review19
check_review19_291 check_review19_347 check_review19_354 check_review19_356""".split()
BAD_PRINT = re.compile(r'^(\s*)print\("BAD", (?:len\()?(\w+)\)?(?:, \w+)?\)\s*$')
PASS_PRINT = re.compile(r'^(\s*)print\("PASS" if (\w+) else "FAIL"\)\s*$')


def edit(text: str) -> tuple[str, str]:
    lines = text.rstrip("\n").split("\n")
    last = len(lines) - 1
    if lines[last].strip() == "asyncio.run(main())":
        name = next((m.group(2) for m in map(BAD_PRINT.match, lines) if m), None)
        lines[last] = f"asyncio.run(main())\nsys.exit(1 if {name} else 0)"
        return "\n".join(lines) + "\n", f"after asyncio.run: exit on {name}"
    for rx, word in ((BAD_PRINT, "1 if {v} else 0"), (PASS_PRINT, "0 if {v} else 1")):
        m = rx.match(lines[last])
        if m:
            lines.append(f"{m.group(1)}sys.exit({word.format(v=m.group(2))})")
            return "\n".join(lines) + "\n", f"exit on {m.group(2)}"
    raise SystemExit(f"no known ending: {lines[last]!r}")


def with_sys(text: str) -> str:
    if re.search(r"^import sys$", text, re.M):
        return text
    first = re.search(r"^(import |from )", text, re.M)
    return text[:first.start()] + "import sys\n" + text[first.start():]


if __name__ == "__main__":
    for name in FILES:
        path = DIR / f"{name}.py"
        new, how = edit(path.read_text())
        new = with_sys(new)
        if "--dry" not in sys.argv:
            path.write_text(new)
        print(f"{name}: {how}")
