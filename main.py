"""Fastest run-length encoder for lowercase letters.

Reads the single input file, encodes each maximal run of the same
letter as the letter followed by its decimal length, and writes the
result to the matching output file.  Only the standard library is used
and the hot path avoids per-letter Python work where it can.
"""

import os


def _interleave_ones(data):
    """Encoding when every run has length one: letter, '1', letter, '1'...

    Two strided slice assignments do the whole job in C, so a line of
    two hundred thousand single-letter runs costs well under a
    millisecond instead of a Python step per run.
    """
    size = len(data)
    buf = bytearray(2 * size)
    buf[0::2] = data
    buf[1::2] = b"1" * size
    return bytes(buf)


def _has_double(data):
    """True when some letter repeats immediately.

    XORing the line, read as one big integer, with itself shifted by
    one byte leaves a zero byte exactly where a letter equals its
    predecessor (the first byte stays the letter itself, never zero),
    so one C-level scan for a zero byte answers the question.
    """
    value = int.from_bytes(data)
    shifted = (value ^ (value >> 8)).to_bytes(len(data))
    return b"\x00" in shifted


def _encode_loop(data):
    """General path: one tight pass over the letters.

    Each run is appended as a single prebuilt bytes object taken from
    a per-letter table of the common short counts, so the inner loop
    only compares, counts, and occasionally appends.  Runs of twenty
    or more fall back to formatting the count directly.
    """
    table = [None] * 256
    for letter in range(97, 123):
        table[letter] = [bytes((letter,)) + str(n).encode()
                         for n in range(20)]
    pieces = []
    append = pieces.append
    previous = data[0]
    row = table[previous]
    count = 1
    for letter in data[1:]:
        if letter != previous:
            if count < 20:
                append(row[count])
            else:
                append(bytes((previous,)) + str(count).encode())
            previous = letter
            row = table[letter]
            count = 1
        else:
            count += 1
    if count < 20:
        append(row[count])
    else:
        append(bytes((previous,)) + str(count).encode())
    return b"".join(pieces)


def encode(data):
    """Return the run-length encoding of ``data`` (bytes) as bytes."""
    size = len(data)
    if size == 0:
        return b""
    # One run spanning the whole line: the first, middle and last
    # letters agreeing is a cheap hint, the count confirms it.
    if size > 2 and data[0] == data[size // 2] == data[-1] \
            and data.count(data[0]) == size:
        return bytes((data[0],)) + str(size).encode()
    # A short prefix with no repeated letter hints the whole line may
    # be single-letter runs; only then is the full check worth doing.
    # Lines with repeats up front go straight to the general loop.
    if not _has_double(data[:1024]) and not _has_double(data):
        return _interleave_ones(data)
    return _encode_loop(data)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as handle:
        data = handle.read().rstrip(b"\r\n")
    stem = name[:-3] if name.endswith(".in") else name
    with open(os.path.join(out_dir, stem + ".out"), "wb") as handle:
        handle.write(encode(data))


if __name__ == "__main__":
    main()
