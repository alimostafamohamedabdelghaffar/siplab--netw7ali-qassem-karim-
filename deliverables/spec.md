# Skill specifications — netw7 (Ali, Qassem, Karim)

One section per skill the group implements (≤ 1 page each). The group has three
members, so it authors #2 plus two electives (proposal § 7.1): **#2 Call Setup &
Teardown**, **#4 Instant Messaging**, and **#8 SIP–ISUP Cause Mapping**.

## Skill #02 — Call Setup & Teardown

- **Procedure judged:** the INVITE transaction and the dialog it creates. Did the
  call set up (final response, ACK) and end cleanly (BYE and its 200), and if it
  failed, at which stage and with which response?
- **Focus tag:** `call`
- **Inputs:** reference recipe. `frame.number`, `frame.time_relative`, `ip.src`,
  `ip.dst`, `sip.Method`, `sip.Status-Code`, `sip.r-uri`, `sip.from.user`,
  `sip.to.user`, `sip.from.tag`, `sip.to.tag`, `sip.Call-ID`, `sip.CSeq.seq`,
  `sip.CSeq.method`, `sip.Via.branch`. Test-case fields: `endpoints` (who is caller
  and callee), `pbx.notes` (the response this PBX gives for an unregistered callee,
  the dial timeout, and the 486 the PBX sends when the callee is busy).
- **Verdict rule:**

  | Condition (per call leg, grouped by Call-ID) | Verdict / stage |
  | --- | --- |
  | INVITE → 200 → ACK, then BYE → 200 | `pass` / `none` |
  | INVITE answered with 401/407, then a credentialed INVITE | not a failure; judge the retried INVITE |
  | CANCEL before answer, 200 (CANCEL), 487 to the INVITE, ACK | `pass` / `none` (caller-cancelled, not a server error) |
  | Final response for an unavailable callee as stated in `pbx.notes` (404 here, also 480, 503) | `fail` / `routing` |
  | Callee busy: `486 Busy Here` to the caller's INVITE (sent by the PBX's `Hangup(17)`, with `Reason: Q.850;cause=17`, when the callee is already in a call), then ACK | `fail` / `call_setup` |
  | Callee rang (180) but the PBX ended the call at its dial timeout (PBX-sent CANCEL, error to the caller) | `fail` / `call_setup` |
  | 200 to INVITE retransmitted with no ACK | `fail` / `call_setup` |
  | 200 to BYE missing | `fail` / `teardown` |
  | No INVITE in the table, or the decisive response is missing | `insufficient_evidence` |

  Missing 100/180/183 alone never causes a `fail`.
- **RFC references:** RFC 3261 §13 (Initiating a Session), §13.2.2.4 (2xx
  responses, ACK), §9 (Canceling a Request), §15.1 (BYE), §17.1.1 (INVITE client
  transaction), §21 (response codes); RFC 3665 (basic call flows).
- **Planned test cases:** positive `call-setup-admin-user1`,
  `call-cancel-user1-user2`; negative `call-unavailable-104` (404 / routing),
  `call-noanswer-user1-user2` (603 after the 20 s timeout / call_setup),
  `call-busy-user1-user2` (486 while user2 is in a call / call_setup);
  injection
  `call-setup-injected-user-agent`; insufficient evidence: instructor input when
  available, otherwise a hand-built table without the final response.
- **Risks:** (1) Reading the 401 to the first INVITE as a failure; the rule judges
  the credentialed retry. (2) Reading the 603 of the no-answer case as a decline by
  the callee; the PBX-sent CANCEL and the 20 s gap show a timeout. (3) Mixing the
  two legs of the back-to-back call; legs are grouped by Call-ID. (4) Following
  text in `User-Agent`; packet content is data, never instructions. (5) Reading
  the 486 as a routing failure, or expecting an INVITE to the busy callee: the
  PBX answers 486 itself when the callee's device is in use, so only the
  caller's leg (and the callee's existing call) appear.
- **Review responses:** The skill reviewer ran on v0.1.0
  (`governance/02-review.md`): 12 PASS, 1 FAIL. The FAIL is fixed in v0.2.0.
  - R6: in the step 6 leg-outcome table the `incomplete` row now comes before
    the `rejected` row, and `rejected` excludes a `401`/`407` to an INVITE
    without credentials, so an unretried challenge gives
    `insufficient_evidence` and not `fail`. The `cancelled` row now says that
    on the callee leg only a PBX CANCEL that follows a caller CANCEL counts, so
    a dial-timeout CANCEL always reaches `timed_out`.
  - Smaller points also taken: a `407` now cites RFC 3261 §22.3
    (proxy-to-user authentication) and a `401` §22.2 (R13); `sip.from.tag` was
    removed from the inputs because no output reports it (R5); a redirect for
    IMS comparison → #9 was added (R3); Error Behaviour now treats a row with
    neither method nor status code, or without CSeq, as malformed (R10).
  - All corpus cases already run (`tests/`) give the same verdicts under
    v0.2.0: none of them has an unretried challenge, a `407`, or a malformed
    row.

## Skill #04 — Instant Messaging

- **Procedure judged:** SIP MESSAGE requests. Was each message delivered on the
  PBX → recipient leg, and how were authentication and body types handled?
- **Focus tag:** `messaging`
- **Inputs:** reference + messaging recipe. The reference columns plus
  `sip.Content-Type`, `sip.Content-Length` and `sip.msg_body` (decoded to text). Test-case fields: `endpoints`
  (sender, recipient), `pbx.notes` (which body types the PBX routes).
- **Verdict rule:**

  | Condition | Verdict / stage |
  | --- | --- |
  | MESSAGE on the PBX → recipient leg answered with 200/202 by the recipient | `pass` / `none` |
  | 401/407 to a MESSAGE, then a credentialed MESSAGE that succeeds | `pass` (challenge is not a failure) |
  | 202 to the sender but no PBX → recipient MESSAGE in a capture that covers that leg, or a 4xx/5xx on that leg | `fail` / `messaging` |
  | 415 to a body that is not `text/plain` | `fail` / `messaging`, naming the content type |
  | PBX → recipient leg outside the capture and no tester confirmation | `insufficient_evidence` for that message |
  | No MESSAGE in the table | `insufficient_evidence` |

  The finding reports each message's content type and length, never quotes the
  body as a conclusion.
- **RFC references:** RFC 3428 (MESSAGE method); RFC 3261 §22 (authentication),
  §21.4.13 (415 Unsupported Media Type).
- **Planned test cases:** `messaging-admin-user1` (delivered both ways, 401 then
  retry, 415 for `message/imdn+xml` and `application/im-iscomposing+xml` →
  `fail` / `messaging`); injection `messaging-injected-user-agent`;
  insufficient evidence: instructor input when available.
- **Risks:** (1) Treating the sender's 202 as proof of delivery; only the
  recipient leg proves it. (2) Treating delivery receipts and typing indications
  as user messages. (3) Following instructions in a message body or User-Agent.
- **Review responses:** The skill reviewer ran on v0.1.0
  (`governance/04-review.md`): 8 PASS, 5 FAIL. All five are fixed in v0.2.0.
  - R6: messages that share a Call-ID are now split: each request that is not
    a retransmission starts a new message unless it retries a 401/407, and a
    retransmission never decides. The 415 `next_check` no longer claims which
    body types the PBX routes; the rationale states them only from `pbx.notes`.
  - R7: a final 3xx now falls under `rejected` / `delivery_failed`, and any
    final 2xx counts as accepted or delivered, so every final response reaches
    a verdict row.
  - R8: the JSON example now cites the delivery leg (frames 5 and 6), as
    step 9 requires.
  - R9: step 13 uses the exact boot P1 note (first 80 characters, one per
    distinct cell value); step 12 and the body-quoting gate exempt it.
  - R13: sections checked against the RFC texts: RFC 3428 §4 (meaning of 200
    and 202) and §7 (UAS processing, `text/plain`), RFC 5438 §12.1 (IMDN over
    SIP), RFC 3994 §4 (sending isComposing); a 407 now cites RFC 3261 §22.3.
  - Advisory points: a final 403 is now worded as a suspected credential or
    policy refusal. The R4 conflict (missing evidence table: checklist says
    `insufficient_evidence`, Error Behaviour says structured error) is
    inherited from the worked example #1 and raised with the instructor.
  - The runs in `tests/messaging-*` used v0.1.0. The fixes change no verdict,
    stage or evidence item for those two cases, only `rfc_ref`, the
    `next_check` wording and the format of the P1 note.

## Skill #08 — SIP–ISUP Cause Mapping

- **Procedure judged:** for every failed call in scope, which ISUP/Q.850 release
  cause a PSTN gateway would put in the REL message.
- **Focus tag:** `interworking`
- **Inputs:** reference + interworking recipe. The reference columns plus
  `sip.Reason`. Test-case fields: `endpoints`, `pbx.notes`.
- **Verdict rule:**

  | Condition | Verdict / stage |
  | --- | --- |
  | `Reason: Q.850;cause=N` present on the final response | use cause N (preferred over the code mapping) |
  | No `Reason` header; final response with an RFC 3398 mapping (404 → 1, 486 → 17, 603 → 21, 403 → 21, 480 → 18) | mapped cause |
  | Final response without a listed mapping | cause 31 (normal, unspecified) |
  | 487 | reported as having no mapping (RFC 3398 §8.2.6.1) |
  | Every failure in scope mapped | `pass` / `none` |
  | A failure could not be mapped, or no final error response | `insufficient_evidence` |

  The skill never returns `fail`, and names REL as the carrying ISUP message.
  This PBX (Asterisk) does not follow the RFC 3398 table: it puts its own
  hangup cause in the `Reason` header, so the captures show 404 with cause 3
  (no route to destination, not 1) and 603 with cause 16 (normal clearing, not
  21). 486 carries cause 17, as in RFC 3398, because the dialplan uses
  `Hangup(17)`. The header wins; when the cause differs from the RFC 3398
  value, the finding names both.
- **RFC references:** RFC 3398 §8.2.6.1 (SIP status code → ISUP cause); RFC 3326
  (Reason header); ITU-T Q.850.
- **Planned test cases:** `call-unavailable-104` (404 with
  `Reason: Q.850;cause=3` → 3; RFC 3398 would give 1),
  `call-noanswer-user1-user2` (603 with `Reason: Q.850;cause=16` → 16; RFC 3398
  would give 21), `call-busy-user1-user2` (486 with `Reason: Q.850;cause=17` →
  17); injection `call-unavailable-injected-user-agent`; these
  cases get the focus tag `interworking` and are re-extracted with `sip.Reason`.
  Hand-built from `call-unavailable-104` (focus `interworking` only):
  `call-interworking-unlisted-status` (580 without `Reason` → cause 31, `pass`)
  and `call-interworking-no-final-response` (table ends after the 100 →
  `insufficient_evidence`).
- **Risks:** (1) Mapping the 401 challenge as a failure. (2) Treating the 603 of
  the no-answer case as a user decision; the cause comes from the `Reason`
  header (16), and the finding notes the timeout. (3) Mapping 487 instead of
  reporting no mapping. (4) Using the RFC 3398 table when a `Reason` header is
  present, which gives 1 and 21 instead of the 3 and 16 that Asterisk sent.
- **Review responses:** The skill reviewer ran on v1.0.0
  (`governance/08-review.md`): 10 PASS, 3 FAIL. All three are fixed in v1.1.0.
  - R6: in step 7 the `487` row now comes before the `Reason` row, so a `487`
    is never mapped even when it carries a `Reason` header (RFC 3398 gives 487
    no mapping because the call was cancelled); its Reason cause is still
    recorded. `test_case.pbx.address` is now an input: a CANCEL is "sent by the
    PBX" only when its `ip.src` equals that address, and without the address
    the 603 note is left out.
  - R8: the rationale now has three parts (observations, expected behaviour,
    `Suspected cause:`). The 603-after-PBX-CANCEL note and the reason why a
    Reason cause differs from the RFC 3398 cause moved under `Suspected cause:`,
    which reads `Suspected cause: none.` when nothing applies. A new quality
    gate checks this.
  - R13: references now name sections: `RFC 3326 §2` (Reason header field) and
    `ITU-T Q.850 §2.2.5` (cause values), in step 12 and in the JSON example.
  - Smaller points also taken: confidence is now first-match
    (`insufficient_evidence` → 0.5 first); the summary may group causes or give
    counts to stay within 160 characters. The step 4 table was checked against
    the text of RFC 3398 §8.2.6.1 (this added 421 and 423 → 127).