"""Lean kit: privacy mask + short output. Phones, emails, PINs, tokens and link keys become [PHONE_1], [EMAIL_1] ...
(same value -> same name within one run). Record ids (UUIDs) stay visible: they are not secrets.
CLI: some_command | python3 mask.py [MAX_LINES]   -> masked, at most MAX_LINES lines (default 40) + how many were left out."""
import re
import sys

UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)
RULES = [  # kind, pattern, group that holds the secret (0 = whole match)
    ("TOKEN", re.compile(r"eyJ[\w-]+\.[\w-]+\.[\w-]+"), 0),
    ("TOKEN", re.compile(r"(?i)(bearer\s+)([\w.\-]{16,})"), 2),
    ("EMAIL", re.compile(r"(?<![\w.%+\-])[A-Za-z0-9](?:[\w.%+\-]*[A-Za-z0-9])?@[\w\-]+(?:\.[\w\-]+)+"), 0),
    ("PIN", re.compile(r"(?i)((?:pin|otp|code)[\"']?\s*[:=]\s*[\"']?)(\d{4,6})\b"), 2),
    ("PHONE", re.compile(r"(?<![\w-])(?:\+?91[\s-]?)?[6-9]\d{9}(?![\w-])"), 0),
    ("KEY", re.compile(r"(?<![\w-])[A-Za-z0-9_\-]{28,}(?![\w-])"), 0),
]


class Mask:
    def __init__(self):
        self.names = {}

    def name(self, kind, value):
        key = (kind, value)
        if key not in self.names:
            self.names[key] = f"[{kind}_{sum(1 for k, _ in self.names if k == kind) + 1}]"
        return self.names[key]

    def __call__(self, text):
        for kind, pattern, group in RULES:
            def swap(m, kind=kind, group=group):
                secret = m.group(group)
                if kind == "KEY" and (UUID.match(secret) or secret.isalpha() or "_" in secret.strip("_") and secret.islower()):
                    return m.group(0)   # record ids, plain words, snake_case names stay
                masked = self.name(kind, secret)
                return m.group(0).replace(secret, masked) if group else masked
            text = pattern.sub(swap, text)
        return text


def show(lines, limit=40, mask=None):
    """Masked, bounded lines: never more than `limit`, plus a count of the rest."""
    mask = mask or Mask()
    lines = list(lines)
    out = [mask(line.rstrip("\n")) for line in lines[:limit]]
    if len(lines) > limit:
        out.append(f"... (+{len(lines) - limit} more lines)")
    return "\n".join(out)


if __name__ == "__main__":
    print(show(sys.stdin, int(sys.argv[1]) if len(sys.argv) > 1 else 40))
