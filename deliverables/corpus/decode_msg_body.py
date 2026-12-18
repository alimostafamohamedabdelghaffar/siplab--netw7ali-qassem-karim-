"""Decode the sip.msg_body column of an evidence table from hex to text.

TShark prints sip.msg_body as hex bytes. This rewrites that one column as
UTF-8 text (line breaks written as \\n) so the AI reads the body as text.
Every other column is left byte-for-byte unchanged.

Usage:
    python decode_msg_body.py <raw.evidence.tsv> <test-id>.evidence.tsv
"""
import sys


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python decode_msg_body.py <raw.tsv> <out.tsv>")
    with open(sys.argv[1], encoding="utf-8-sig") as fh:
        rows = [line.rstrip("\r\n").split("\t") for line in fh if line.strip()]
    col = rows[0].index("sip.msg_body")
    for row in rows[1:]:
        if len(row) > col and row[col]:
            text = bytes.fromhex(row[col].replace(":", "")).decode("utf-8")
            row[col] = text.replace("\r\n", "\\n").replace("\n", "\\n").replace("\t", " ")
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\ufeff" + "\n".join("\t".join(r) for r in rows) + "\n")


if __name__ == "__main__":
    main()
