"""Mask SIP digest values in a capture without changing its size.

Usage:
    python sanitize_pcap.py <input.pcapng> <output.pcapng>

Every nonce, response, cnonce and opaque value inside the
Authorization / WWW-Authenticate headers is overwritten with 'x'
characters of the same length. Packet sizes and frame numbers stay
the same, so existing evidence tables still match the capture.
"""
import re
import sys

PATTERN = re.compile(rb'\b(nonce|cnonce|response|opaque)="([^"\r\n]*)"', re.IGNORECASE)


def mask(match):
    name, value = match.group(1), match.group(2)
    return name + b'="' + b"x" * len(value) + b'"'


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python sanitize_pcap.py <input.pcapng> <output.pcapng>")
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, "rb") as fh:
        data = fh.read()
    cleaned, count = PATTERN.subn(mask, data)
    if len(cleaned) != len(data):
        sys.exit("error: size changed, output not written")
    with open(dst, "wb") as fh:
        fh.write(cleaned)
    print(f"{src} -> {dst}: {count} digest values masked")


if __name__ == "__main__":
    main()
