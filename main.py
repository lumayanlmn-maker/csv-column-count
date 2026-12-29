import os
import re
import sys

SPECIAL = re.compile(rb'[",]')


def count_fields(line: bytes) -> int:
    # Fast path: no double-quote anywhere, every comma is a boundary.
    if b'"' not in line:
        return line.count(b",") + 1
    # Scanner taken to the letter: a double-quote toggles the flag,
    # except a doubled double-quote while inside quotes consumes both
    # as one literal quote and leaves the flag on. A comma while the
    # flag is off is a field boundary. Only , and " matter; every
    # other byte (UTF-8, BOM, NUL, controls) is inert.
    fields = 1
    in_quotes = False  # reset for every line; LF ends the state
    skip_doubled_quote = False
    # Regex finds only the two meaningful bytes at C speed, so a line
    # of any length costs one Python step per comma/quote, not per byte.
    for m in SPECIAL.finditer(line):
        if skip_doubled_quote:
            skip_doubled_quote = False
            continue
        ch = m.group()
        if ch == b'"':
            if in_quotes and line[m.end():m.end() + 1] == b'"':
                # Doubled quote inside quotes: literal, flag stays on.
                # The next match is that second quote; skip it.
                skip_doubled_quote = True
            else:
                in_quotes = not in_quotes
        elif not in_quotes:
            fields += 1
    return fields


def solve_bytes(raw: bytes) -> bytes:
    if not raw:
        return b""
    # A line ends at an LF and nowhere else: CR never appears, and
    # VT/FF/U+0085/U+2028/U+2029 are ordinary line content, so split
    # on the LF byte only (never splitlines). The quote flag is
    # per-line state: count_fields starts it off for every line, so
    # an unclosed quote never carries into the next line -- this is
    # not multiline CSV.
    lines = raw.split(b"\n")
    # Every line ends with LF and no further line follows the last LF,
    # so a trailing empty piece after the final LF is not a line.
    # An empty last line ends in two LFs and survives this: only the
    # single piece after the final LF is dropped.
    if raw.endswith(b"\n"):
        lines.pop()
    out = [str(count_fields(line)) for line in lines]
    return ("\n".join(out) + "\n").encode("ascii")


def solve() -> None:
    # Graders: read the only file in /input, write /output/<id>.out.
    # Fall back to stdin/stdout for local runs when /input has no file.
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        # Sorted so the choice is deterministic across the two runs;
        # the brief guarantees exactly one .in file in /input.
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            raw = f.read()
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
            f.write(solve_bytes(raw))
    else:
        sys.stdout.buffer.write(solve_bytes(sys.stdin.buffer.read()))


if __name__ == "__main__":
    solve()
