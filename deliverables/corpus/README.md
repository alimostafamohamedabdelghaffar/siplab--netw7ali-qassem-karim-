# Labeled corpus (P2)

One set of files per test, all sharing the same `<test-id>`:

| File | Schema / source | Pasted into the chat? |
| --- | --- | --- |
| `<test-id>.test.yaml` | `siplab/schema/test-case.schema.json` | Yes |
| `<test-id>.pcapng` | Sanitized capture | No |
| `<test-id>.evidence.tsv` | `siplab/tools/extract-evidence.md` | Yes |
| `<test-id>.rtp-streams.txt` (media tests) | `rtp-streams` recipe | Yes, after the line `RTP STREAMS` |
| `<test-id>.truth.yaml` | `siplab/schema/truth.schema.json` | **Never** |

See `docs/project-proposal/delivery-plan.md` § *Required corpus
composition* for the mandatory test types.

## Message bodies (`messaging` recipe)

TShark prints `sip.msg_body` as hex. Extract with the reference recipe plus
`-e sip.Content-Type -e sip.Content-Length -e sip.msg_body`, then decode that
column to text:

```bash
python decode_msg_body.py raw.tsv <test-id>.evidence.tsv
```

## Captures from Windows

Captures saved on Windows can hold custom blocks (process information) that
Linux TShark counts as frames, shifting every frame number. The committed
captures keep only the Ethernet frames (`tshark -r in.pcapng -Y eth -w
out.pcapng`), so frame numbers match the evidence tables on every platform.
