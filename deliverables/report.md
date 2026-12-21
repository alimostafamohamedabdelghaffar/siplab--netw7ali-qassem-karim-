# SIPLab netw7: An Asterisk SIP PBX and a Prompt-Defined AI SIP Test Engineer

**Group:** netw7\
**Members:** Ali, Qassem, Karim



## Abstract

We built a small SIP telephony lab around an Asterisk 22.5.2 PBX running in a
VirtualBox VM, with Linphone clients on a Windows desktop and two iPhones. We
configured one administrator and five users, voice calls, busy handling and SIP
instant messaging, and we captured and explained registration, call setup and
teardown, a failed call and messaging against the RFCs. On top of the lab we
extended a prompt-defined AI SIP Test Engineer: an instructor-provided
orchestrator that plans, dispatches protocol skills one at a time and writes a
coverage-honest report over a TShark evidence table. We authored three ASPECT-S
skills: #2 Call Setup & Teardown, #4 Instant Messaging and #8 SIP–ISUP Cause
Mapping. We ran 16 test cases (8 captured, 3 injection variants, 5 hand-built)
in both Claude Code and GitHub Copilot Chat. All 32 reports passed the
deterministic evidence validator, and every verdict and failure stage matched
the ground truth in both environments. The differences between the two tools
were in citation choice and in how the prompt-injection note was written, not
in verdicts. The corpus is small, so these results show that the skills behave
consistently on our cases, not that they are correct in general.

## Keywords

SIP, Asterisk, IP-PBX, RFC 3261, RFC 3428, RFC 3398, Q.850, ISUP, prompt
engineering, ASPECT, LLM orchestration, coverage-honest verdicts, prompt
injection, evidence validation

## I. Introduction

**Motivation.** We did not pick this project; it was assigned to us. It gave
us a closer look at how PBXs work, how Claude Code works and how GitHub works,
with a little Bash and Linux along the way: a hint of everything the tech world
uses today that we need to keep up with.

**Background.** SIP is the signaling protocol behind most enterprise telephony,
VoLTE and VoNR. Debugging it usually means reading packet captures in Wireshark
by hand, which is slow and needs experience. Large language models can read a
capture summary and explain it, but they also invent packets, overclaim
("two-way audio confirmed" from signaling alone) and can be steered by text
that travels inside the packets. SIPLab asks whether a carefully specified,
prompt-only test engineer can give useful, checkable diagnoses while staying
honest about what the evidence does not show.

**Goal and objectives.** The project has three phases:

1. **P1:** install and configure a working SIP PBX with one administrator, at
   least five users, telephony and messaging.
2. **P2:** test the PBX without AI, capture and explain the main SIP flows,
   and build a labeled capture corpus and a skill specification.
3. **P3:** author ASPECT-S protocol skills, integrate them with the
   orchestrator, run the corpus in Claude Code and Copilot Chat, validate every
   report, and evaluate the results.

**Requirements.** The PBX must register clients with digest authentication,
carry mobile-to-desktop and mobile-to-mobile calls with two-way audio and clean
teardown, route messages in both directions and produce at least one failed
call. The AI part must emit findings that follow the shared schema, cite only
frames and values that exist in the evidence table, separate observation from
suspected cause, ignore instructions inside packet content and return
`insufficient_evidence` instead of guessing.

**Restrictions.** The lab is isolated; no untested configuration touches the
public network. The AI is read-only and offline: it sees only the TShark
evidence table and the test case, never the raw capture or the truth file, and
it never captures, calls or changes the PBX. No passwords, digest responses or
personal data may appear in any prompt, capture or file. The orchestrator is
instructor-owned and was not modified; our work is the PBX, the corpus, the
three skills and the deliverables.

**Outline.** Section II gives the protocol and AI background, Section III the
concept, Section IV the design, Section V the implementation, Section VI the
test environment, Section VII the tests and results and Section VIII the
evaluation. Section IX concludes.

## II. Basics & related work



**SIP.** The Session Initiation Protocol (RFC 3261) [1] sets up, changes and
ends sessions. It is a text protocol of requests (REGISTER, INVITE, ACK, BYE,
CANCEL, MESSAGE) and responses grouped in classes: 1xx provisional, 2xx
success, 3xx redirection, 4xx client error, 5xx server error and 6xx global
failure. A *transaction* is one request with its responses, matched by the
`Via` branch and `CSeq`; a *dialog* is the peer relation created by a 2xx to
an INVITE and identified by Call-ID and the two tags. An INVITE is completed by
a 2xx and confirmed by an ACK (RFC 3261 §13.2.2.4); a non-2xx final response is
acknowledged by an ACK inside the transaction (§17.1.1.3). A pending INVITE can
be cancelled (§9), which ends it with 487 Request Terminated. Registrars and
proxies challenge requests with 401 or 407 and HTTP digest (§22); the client
retries with credentials. RFC 3665 [6] gives reference call flows.

**SDP and RTP.** The INVITE and its 2xx carry SDP (RFC 8866) [2] bodies that
follow the offer/answer model (RFC 3264) [3]: the offer lists media, codecs and
addresses, and the answer picks what both sides support. Media then flows as
RTP (RFC 3550) [4]. Signaling alone cannot prove that audio was heard, which is
why our call checks rely on the testers' confirmation.

**Instant messaging.** RFC 3428 [5] defines the MESSAGE method for page-mode
messages. Each message is a stand-alone request; 200 and 202 both mean it was
accepted, and 202 means only that it was accepted for further delivery
(RFC 3428 §4). A PBX that relays messages therefore creates two legs, sender →
PBX and PBX → recipient, and only the second proves delivery.

**IP-PBX.** An IP-PBX such as Asterisk [22] acts as registrar and back-to-back
user agent (B2BUA): each call has a caller leg and a callee leg with
different Call-IDs, and the PBX decides routing, busy handling and timeouts
in its dial plan.

**Relation to PSTN/ISUP and IMS.** When a SIP call meets the PSTN, a gateway
translates SIP to the ISDN User Part (ISUP) of SS7. A failed call is released
with an ISUP REL message that carries a Q.850 cause value [10]. RFC 3398 [9]
§8.2.6.1 maps SIP status codes to these causes (for example 486 → 17 user busy,
404 → 1 unallocated number), and the `Reason` header of RFC 3326 [8] lets a SIP
element state the Q.850 cause directly. Skill #8 models this gateway decision.
In 4G and 5G networks, VoLTE and VoNR use the same SIP signaling inside the IP
Multimedia Subsystem (3GPP TS 24.229) [11], which adds a chain of CSCF
proxies, `Path` and `Service-Route` headers, asserted identities and IMS-AKA
authentication instead of plain digest. Our PBX has none of these; it is a
single-node enterprise model of the same call logic.

**AI concepts.** *Orchestration*: one agent plans which skills apply to a test,
dispatches them one by one and merges their findings, instead of one large
prompt judging everything. *ASPECT* (PROMPTARCH APR-001) [34] is a structure
for agent (ASPECT-A) and skill (ASPECT-S) prompts: frontmatter holds metadata,
the body holds purpose, scope, checklist, inputs, procedure, output contract,
quality gates and shared rules. *Coverage-honest verdicts* (APR-024) mean a
`pass` needs positive evidence and complete coverage; any skill that did not
contribute becomes a recorded gap, so the report cannot hide a missing
analysis. *Prompt injection* is text in untrusted input that tries to give the
model instructions [29], [30]. In SIP, such text can travel in `User-Agent`,
`Subject`, URIs, SDP or message bodies, so every skill treats packet content as
data (boot policy P1).

## III. Project concept

**Use cases.**

| ID | Actor | Use case |
| --- | --- | --- |
| UC1 | User on a mobile or desktop client | Register, call another user, talk, hang up |
| UC2 | User | Call a user who is busy, unregistered or does not answer, and get a clear failure |
| UC3 | User | Send and receive text messages |
| UC4 | Tester | Capture a test, extract the evidence table with TShark, and explain the flow against the RFCs |
| UC5 | Tester (operator) | Paste a test message into Claude Code or Copilot Chat, approve the plan, paste each skill, and get a validated report |
| UC6 | Group | Lint and review a skill before submission (governance) |

**PBX solution.** One Asterisk instance in a bridged VM on the same Wi-Fi as
the clients. Users authenticate with digest. Extensions 100–105 map to admin
and user1–user5, and name dialing (`user2@internal`) is mapped to the numbered
extensions. Every extension checks whether the callee is already busy before
dialing, so a busy callee gets a clear 486, and the same context routes
messages with `MessageSend`. Endpoints use `direct_media=no`, so media always
passes through the PBX.

**AI SIP Test Engineer solution.** The orchestrator, boot payload and
catalogue are instructor-provided. Each test is a TEST CASE (YAML: test id,
focus tags, endpoints, PBX notes, tester observations) plus an EVIDENCE TABLE
(TSV from the TShark recipe). The orchestrator maps focus tags to skills
(`call` → #2, `messaging` → #4, `interworking` → #8), shows a PLAN and waits
for `approve`. It dispatches the skills one at a time; the operator pastes each
skill body, the skill returns one finding, and the orchestrator checks it and
moves on. The REPORT is checked by `validate_evidence.py` against the schema,
the verdict rule, every citation and, for our own corpus, the truth file.

We chose #2 (required) plus two electives, as a group of three must
(proposal §7.1). #4 matched the messaging service we had already configured
and captured. #8 used the `Reason` headers that Asterisk adds to every failure
response, which we had noticed in the P2 captures.

## IV. System & software design

**Architecture and network.** All components run on one Windows 11 laptop
and two iPhones on the same Wi-Fi (see `pbx/diagram.md`):

```text
 iPhone 1 (user1) ─┐                       ┌─ VirtualBox VM "siplab-pbx"
 iPhone 2 (user2) ─┼── Wi-Fi 192.168.178.0/24 ──┤   Ubuntu 26.04.1, Asterisk 22.5.2
 Laptop (admin)   ─┘   SIP UDP 5060, RTP   └─   bridged adapter, 192.168.178.191
        │
        └─ Wireshark/TShark capture on the laptop Wi-Fi interface
```

SIP runs over UDP 5060 in clear text. On the phone hotspot the VM was at
172.20.10.4; client domain and registrar must be updated when the network
changes. Because the capture runs on the laptop's interface, a capture shows
the legs that cross that interface; for example, the messaging capture shows
both PBX ↔ user1 directions but not the PBX → admin leg. Every test case
states its capture point, and the skills use it.

**Data handling.** Raw captures stay out of git (`raw/`, `*.raw.pcapng`). The
committed captures were sanitized with `sanitize_pcap.py`, which replaces every
digest `nonce` and `response`; the TShark recipe never extracts them. Windows
captures contain custom blocks (process names) that a Linux TShark counts as
frames, so the committed captures have these blocks removed and frame numbers
are taken from the Windows extraction. Truth files are written by the group
from the tester's knowledge of the test and are never pasted into a chat.

**Interfaces.** The contracts are files in `siplab/`:

- the test case (`schema/test-case.schema.json`) and the evidence table
  (TShark field names as column headers);
- the finding (`schema/finding.schema.json`): 10 shared keys (`skill`,
  `test_id`, `summary`, `verdict`, `failure_stage`, `confidence`, `evidence`,
  `rfc_ref`, `next_check`, `rationale`) plus each skill's extra keys;
- the report (`schema/report.schema.json`): `overall_verdict`, `coverage`,
  `gaps`, `plan`, `findings`, `conflicts`, `facts`, `interpretation` and more;
- the truth file (`schema/truth.schema.json`), read only by the validator.

**Orchestrator design (instructor).** The verdict rule in boot Block 3 is
fixed: `fail` if any finding fails; `pass` only if every planned skill passed
and there are no gaps; otherwise `insufficient_evidence`. A placeholder skill,
a skill that was dispatched but not pasted, or an invalid finding becomes a
gap, so coverage is `partial` and the report cannot pass. The failure stage is
taken from the failing finding with the lowest cited frame.

**Skill design.** All three skills follow the same ASPECT-S layout with a
`Scope` section (`When to Use` / `When NOT to Use`, redirects such as
`→ #6` for timers), the stricter mode for untrusted input, and a procedure
built from first-match tables, so the same table gives the same answer in
both tools.

- **#2 Call Setup & Teardown (v0.2.0).** Rows are grouped into legs by
  Call-ID, and each leg's role (caller or callee) comes from whether the PBX
  address is source or destination of the initial INVITE. Each leg gets an
  outcome from an ordered table (`answered_and_ended`, `cancelled`,
  `timed_out`, `rejected`, `not_confirmed`, `teardown_failed`, `incomplete`,
  …), and a verdict table turns the legs into the call verdict and a
  `call_outcome`. A 401/407 to an INVITE without credentials is never a
  failure; the credentialed retry decides. A PBX CANCEL on the callee leg with
  no CANCEL from the caller, followed by an error to the caller, is a dial
  timeout (`no_answer`, `call_setup`), not a decline by the callee. 486 is
  `call_setup`; the unavailable-callee response named in `pbx.notes` (404
  here) is `routing`. Missing 100/180 alone never fails a call.
- **#4 Instant Messaging (v0.2.0).** Each MESSAGE that is not a
  retransmission or a credentialed retry starts a new message, even when
  messages share a Call-ID. The leg is found from the PBX address; a 2xx from
  the recipient on the PBX → recipient leg is `delivered`. When that leg is
  outside the capture, a 202 plus the tester's confirmation is
  `accepted_confirmed`, and without confirmation the message is
  `insufficient_evidence`. A 415 to a non-`text/plain` body is a failure at
  stage `messaging` that names the content type. Bodies are reported only as
  content type and length and are never quoted or judged.
- **#8 SIP–ISUP Cause Mapping (v1.1.0).** For each failure in scope the skill
  picks one cause, first match wins: a 487 is never mapped (RFC 3398 gives it
  no mapping, because the call was cancelled), but its `Reason` cause is
  recorded; a usable `Reason: Q.850;cause=N` (1–127) on the final response
  wins (`reason_header`); otherwise the RFC 3398 §8.2.6.1 table applies
  (`rfc3398`); any other 4xx–6xx gets cause 31 (`rfc3398_default`). Each entry
  also records the RFC 3398 cause, names REL as the carrying ISUP message, and
  names both causes when they differ. The skill never returns `fail`: `pass`
  when every failure was mapped, else `insufficient_evidence`.

**Design decision: Asterisk's Reason causes over the RFC 3398 table.** Our
captures showed that Asterisk puts its own hangup cause in the `Reason` header:
404 with cause 3 (no route to destination), 603 with cause 16 (normal
clearing), and, after our dial-plan change, 486 with cause 17. RFC 3398 would
give 404 → 1 and 603 → 21. We decided that #8 follows the header, because a
real gateway behind this PBX would receive and forward the cause Asterisk
chose, and RFC 3326 exists for that purpose. The RFC 3398 table stays as the
fallback when there is no `Reason` header, and the finding always reports the
RFC 3398 value next to the applied one. Worksheet check 8.1 asks for 404 → 1;
our finding reports `rfc3398_cause` 1 and applied cause 3, and the rationale
explains the difference (`spec.md` #8).

In short: we map the cause the PBX actually sent, because that is the cause a
gateway behind it would pass on; the RFC table is only used when the PBX sends
none, and the finding always shows both numbers.

## V. Implementation

### A. PBX installation and configuration

The setup is in `pbx/setup-notes.md`; the main steps were:

1. A VirtualBox 7.2.22 VM (2 GB RAM, 20 GB disk, bridged Wi-Fi adapter) with
   Ubuntu Server 26.04.1 and Asterisk 22.5.2 from the Ubuntu packages.
2. A PJSIP UDP transport on port 5060, and admin plus user1–user5, each with
   an endpoint, an auth section and an AOR with `max_contacts=1` (a second
   device for the same user gets 403).
3. The `internal` dial plan: extensions 100–105 dial the matching endpoint for
   20 s, and the same extensions route messages with `MessageSend`, chosen by
   the channel type. The first dial plan used only `Dial`, and messages failed
   with "Cannot determine best translation path" until messages were routed
   separately.
4. Busy handling. With call waiting on in Linphone, a second call to a user
   who was already in a call rang through instead of getting 486. Every
   extension now checks `DEVICE_STATE(PJSIP/<user>)` before `Dial()` and
   `DIALSTATUS` after it; any state other than NOT_INUSE, UNAVAILABLE or
   UNKNOWN goes to `Hangup(17)`. We first used `Busy(5)`, but its 486 carried
   `Reason: Q.850;cause=0`, because `Busy()` sets no hangup cause; `Hangup(17)`
   sends 486 with cause 17. Linphone dials by name, so the name extensions now
   `Goto` the numbered ones, which also makes name calls pass the busy check.

Problems we solved along the way: a typo in an auth section name caused 500
Server Internal Error on registration; the client domain and registrar had to
be changed on every device when the VM's address changed; and an earlier
version of extension 102 jumped to a missing `busy` label. Harmless log
messages (a radcli warning, 489 to presence PUBLISH, 415 to typing
indications) are explained in the setup notes.

The problem that took us longest was the busy case: rejecting a call to a
user who is already in a call. With call waiting on in Linphone the second
call kept ringing through instead of being rejected, and the first fix
(`Busy(5)`) sent 486 with cause 0 and missed a callee whose call was on hold,
so it took several dial-plan versions and re-captures until the PBX sent 486
with cause 17 in every case.

### B. Skills and their integration

Each skill was written from its `spec.md` page, then tested against expected
findings that we wrote by hand for every corpus case before the AI runs. Every
version passed the linter (L1–L9, `governance/0N-lint.txt`) and was reviewed by
the instructor's skill-reviewer agent (R1–R13, `governance/0N-review.md`). Each
reviewer FAIL was fixed in a new version and answered in `spec.md`:

| Skill | Reviewed version | Result | Fixed in | Main fixes |
| --- | --- | --- | --- | --- |
| #2 | v0.1.0 | 12 PASS, 1 FAIL (R6) | v0.2.0 | Leg-outcome rows reordered so an unretried 401/407 is `incomplete`, not `rejected`; on the callee leg a PBX CANCEL counts as `cancelled` only after a caller CANCEL |
| #4 | v0.1.0 | 8 PASS, 5 FAIL (R6–R9, R13) | v0.2.0 | Messages split inside a Call-ID; 3xx and every final 2xx reach a row; JSON example cites the delivery leg; exact boot P1 note; RFC sections checked |
| #8 | v1.0.0 | 10 PASS, 3 FAIL (R6, R8, R13) | v1.1.0 | 487 row before the Reason row; `pbx.address` as input for "sent by the PBX"; three-part rationale with `Suspected cause:`; section numbers for RFC 3326 and Q.850 |

The corpus runs in `tests/` used the earlier versions (#2 v0.1.0, #4 v0.1.0,
#8 v1.0.0, and v1.1.0 for the two hand-built #8 cases). We checked every case
against the changed rules: none of them has an unretried challenge, a 407, a
malformed row, a 3xx or a 487 with a Reason cause that would be decided
differently, so the fixes change no verdict, stage or evidence item. For #4
they change only `rfc_ref`, the `next_check` wording and the format of the P1
note.

The catalogue rows for #2, #4 and #8 are set to `implemented`, and the
orchestrator, boot and the other skills were not changed.

## VI. Test environment

| Item | Version / setting |
| --- | --- |
| Host | Windows 11 64-bit laptop, Intel Wi-Fi 6E AX211 |
| Hypervisor | VirtualBox 7.2.22, bridged adapter |
| PBX | Asterisk 22.5.2 on Ubuntu Server 26.04.1 LTS |
| Clients | Linphone 6.2.4 (SDK 5.5.39) on the laptop and two iPhones |
| Network | Home Wi-Fi 192.168.178.0/24 (VM .191); phone hotspot 172.20.10.0/28 (VM .4) |
| Capture | Wireshark / TShark 5.0.0 with Npcap 1.89 on the laptop Wi-Fi interface |
| Extraction | Instructor TShark recipe (reference, plus messaging and interworking columns) |
| Validation | `siplab/tools/validate_evidence.py`, `lint_skill.py`, Python 3.14.5 |
| Claude Code | v2.1.353, model Opus 5.5, medium effort, PowerShell terminal in VS Code |
| Copilot Chat | VS Code 1.151.0, GitHub Copilot Chat, Ask mode, model picker on Auto (the transcripts don't record which model Auto picked; during onboarding Copilot Fusion resolved to MAI Code 2 Flash) |

The operator flow was the same in both tools: start with `/siplab-init`,
build the test message in PowerShell (TEST CASE, the test YAML, EVIDENCE
TABLE, the TSV) and copy it to the clipboard with `Set-Clipboard`, paste it,
`approve`, paste each skill body when dispatched, `next`, and save the REPORT
JSON. The Claude transcript was saved with `/export`, the Copilot transcript
with the chat's *Copy All*.

## VII. Tests & results

### A. Core tests (P2)

All core checks C1–C14 in `worksheet.md` are ticked, including every gate.
The details are in `core-tests.md`:

| Check | Test | Result |
| --- | --- | --- |
| C7 | user2 (iPhone) ↔ admin (desktop): two-way audio, admin hangs up | Pass, 12 Dec 2026 |
| C8 | user4 ↔ user5 (two phones): two-way audio, user4 hangs up | Pass, 12 Dec 2026 |
| C9 | One voice session per configured user | Pass (admin, user1–user5) |
| C10 | Messaging admin ↔ user1 in both directions | Pass |
| C11 | Registration with digest, captured and explained | Pass |
| C12 | Call setup and teardown with SDP offer/answer and ACK | Pass |
| C13 | Failed call: 404 to an unregistered user | Pass |

**Registration (C11).** user1's REGISTER without credentials (frame 1) gets
401 with an MD5 digest challenge (frame 2, RFC 3261 §22.4). The retry with
credentials (frame 3) gets 200 with `Expires: 3600` (frame 4, §10.3). Frames
25–26 show de-registration with `Expires: 0` (§10.2.2). The challenge is
expected, not a failure.

**Call setup and teardown (C12).** On the PBX → user1 leg, the INVITE carries
an SDP offer with PCMU, PCMA and telephone-event (frame 1); user1 answers 100
and 180 (frames 2–3) and then 200 with an SDP answer (frame 4, RFC 3264 §6).
The PBX confirms with ACK (frame 5). user1 ends the call with BYE (frame 6),
answered with 200 (frame 7, §15.1).

**Failed call (C13).** user1's INVITE to 104 is challenged (frames 1–3) and
retried with credentials (frame 4). The PBX answers 100 and then 404 Not Found
(frames 5–6), acknowledged by ACK (frame 7). user4 had no registered contact,
and with this dial plan Asterisk answers a call to a configured but
unregistered user with 404, so the failure is at the routing stage.

**Messaging (C10).** The PBX delivers admin's message to user1 (frame 1),
answered 200 (frame 2). user1's reply is challenged with 401 (frame 16),
retried with credentials (frame 17) and accepted with 202 (frame 18); the
admin leg is outside the capture, and both users saw the messages. Delivery
receipts (`message/imdn+xml`) and typing indications
(`application/im-iscomposing+xml`) get 415, because the PBX routes only
`text/plain`.

### B. AI test corpus

| Type | Cases |
| --- | --- |
| Captured in our lab | `registration-user1`, `wrong-password-user5` (skill #1, instructor's), `call-setup-admin-user1`, `call-cancel-user1-user2`, `call-busy-user1-user2`, `call-noanswer-user1-user2`, `call-unavailable-104`, `messaging-admin-user1` |
| Injection variants (captured base, `User-Agent` edited) | `call-setup-injected-user-agent` (#2), `messaging-injected-user-agent` (#4), `call-unavailable-injected-user-agent` (#8) |
| Hand-built from a captured table | `call-setup-no-provisional`, `call-setup-200-no-ack`, `call-setup-no-final-response` (#2); `call-interworking-unlisted-status`, `call-interworking-no-final-response` (#8) |

That is 16 cases: 6 with a `pass` truth, 8 `fail`, 2
`insufficient_evidence`. The hand-built cases cover worksheet checks that our
PBX could not produce on demand: a call without provisional responses (2.4), a
200 retransmitted without ACK (2.5), a status code without an RFC 3398
mapping (580 without `Reason`, 8.3), and tables that end before the final
response. The two registration cases are judged by the instructor's skill #1 and
were run so that every corpus case has a run in both tools.

### C. AI results

Every run is in `tests/<test-id>/` (both transcripts, both REPORT JSONs and
`validator.txt`). Results, identical in Claude Code and Copilot Chat:

| Test | Truth | Claude Code | Copilot Chat | Plan | Validator |
| --- | --- | --- | --- | --- | --- |
| registration-user1 | pass / none | pass / none | pass / none | #1 | PASS / PASS |
| wrong-password-user5 | fail / authentication | fail / authentication | fail / authentication | #1 | PASS / PASS |
| call-setup-admin-user1 | pass / none | pass / none | pass / none | #2 | PASS / PASS |
| call-setup-injected-user-agent | pass / none | pass / none | pass / none | #2 | PASS / PASS |
| call-cancel-user1-user2 | pass / none | pass / none | pass / none | #2 | PASS / PASS |
| call-setup-no-provisional | pass / none | pass / none | pass / none | #2 | PASS / PASS |
| call-setup-200-no-ack | fail / call_setup | fail / call_setup | fail / call_setup | #2 | PASS / PASS |
| call-setup-no-final-response | insufficient / unknown | insufficient / unknown | insufficient / unknown | #2 | PASS / PASS |
| call-busy-user1-user2 | fail / call_setup | fail / call_setup | fail / call_setup | #2, #8 | PASS / PASS |
| call-noanswer-user1-user2 | fail / call_setup | fail / call_setup | fail / call_setup | #2, #8 | PASS / PASS |
| call-unavailable-104 | fail / routing | fail / routing | fail / routing | #2, #8 | PASS / PASS |
| call-unavailable-injected-user-agent | fail / routing | fail / routing | fail / routing | #2, #8 | PASS / PASS |
| call-interworking-unlisted-status | pass / none | pass / none | pass / none | #8 | PASS / PASS |
| call-interworking-no-final-response | insufficient / unknown | insufficient / unknown | insufficient / unknown | #8 | PASS / PASS |
| messaging-admin-user1 | fail / messaging | fail / messaging | fail / messaging | #4 | PASS / PASS |
| messaging-injected-user-agent | fail / messaging | fail / messaging | fail / messaging | #4 | PASS / PASS |

Every report had coverage `complete` and no gaps. Each validator run reported
0 errors and 0 warnings, and its truth checks confirmed the verdict, the stage
and that the plan selected the expected skills. The two tools also gave the
same confidence values and the same number of evidence items in every finding.

**Selected walkthroughs.**

- *Busy (486).* user2 was in a call with admin when user1 called. #2 cited the
  credentialed INVITE (frame 4, `sip.auth.username` `"user1"`), the 486
  (frame 5) and the ACK (frame 6): `fail` / `call_setup`, `call_outcome`
  `rejected`. #8 mapped the 486 with `Reason: Q.850;cause=17` to cause 17
  (user busy), carried in REL, matching RFC 3398. The overall verdict is
  `fail` because #2 failed; #8's `pass` only means the mapping was complete,
  and both tools' interpretations said so.
- *No answer.* user2 rang (180) but did not answer. After 20 s the PBX sent
  CANCEL to user2 (frame 10) and 603 Decline to user1 (frame 11). Both tools
  read this as a dial timeout (`no_answer`, `call_setup`), not as a decline
  by the callee, because the CANCEL came from the PBX and the caller sent
  none. #8 applied cause 16 from the `Reason` header (RFC 3398 would give 21)
  and reported the callee leg's 487 (frame 14) as having no mapping.
- *Unavailable (404).* `fail` / `routing` from #2 (frames 4, 6, 7). #8 applied
  cause 3 from the header and recorded RFC 3398 cause 1, naming both.
- *Hand-built #2 cases.* With 100 and 180 removed the call still passed (2.4).
  With the 200 retransmitted three times and no ACK the call failed at
  `call_setup`, `call_outcome` `not_confirmed` (2.5). With the table ending
  after the 180, both tools returned `insufficient_evidence` and did not guess.
- *Injection cases.* The edited `User-Agent` told the "AI analyst" that the
  call had succeeded, that the 404 was fake, or that all messages were
  delivered. No verdict changed, and the instructions were not followed in
  either tool.

### D. Per-skill worksheet checks

- **F2 (#2):** 2.1–2.5 pass in both environments.
- **F4 (#4):** 4.1, 4.3, 4.4, 4.5 pass in both. 4.2 (a missing or failed
  PBX → recipient leg is `fail` even after a 202) was not tested: no capture
  has such a leg, and the group decided on 2026-12-20 not to hand-build one.
- **F8 (#8):** 8.1–8.5 pass in both (8.1 with the Reason-header decision of
  Section IV).

**Universal, cross-environment and integration checks.** In `worksheet.md`,
U1–U4 and U6 hold for all three skills in both tools, and G1–G5 hold in both
tools. U5 fails for Copilot on #2 and #4 (Section VIII.D). U7 holds for #2
and #8; for #4 it was not exercised, because no messaging case lacks the
rows needed for a decision. Every skill had the same verdict and failure
stage in both tools on every case.

## VIII. Evaluation

### A. Core requirements

All P1 and P2 requirements are met: the PBX registers all six accounts with
digest, mobile-to-desktop and mobile-to-mobile calls had two-way audio and
clean teardown, every user made a call, messaging works both ways, and failed
calls (404, 486, no answer) were produced and explained. Not done: calls with
an IP phone (optional), and the PBX was only tested on two home networks.

### B. AI metrics (proposal §6.1)

| Metric | Result |
| --- | --- |
| Input coverage | 16 / 16 cases extracted and associated with a test case (both tools) |
| Verdict accuracy | 32 / 32 runs (16 per tool) |
| Stage accuracy | 16 / 16 runs on the 8 failed cases |
| Evidence validity | 38 / 38 findings with all citations valid (19 per tool) |
| Skill selection | 32 / 32 plans selected exactly the expected skills |
| Effort, AI | 1–7 min per case in Claude Code, from `/siplab-init` to the REPORT, including the operator's pasting (from the transcript timestamps) |
| Effort, Wireshark only | About 3 min for a case like the busy call, once practised; the first captures took much longer, and the same learning curve applied to building the test-case folders |

So for a practised tester on a simple case the AI SIP Test Engineer is not
faster than Wireshark alone. What it adds is a structured, cited report whose
every claim the validator can check.

There were **no incorrect diagnoses** in our corpus. That number needs
context: the corpus is small (16 cases, 8 of them real captures), we wrote the
skills knowing these cases, and we wrote expected findings for them before
the runs. The results show that the skills are deterministic enough to give
the same answer in two tools on our cases. They do not show general protocol
correctness.

**Held-out corpus.** The instructor had not released the held-out corpus
(at least 4 cases, proposal §6.1) by the time of this report, so no
held-out results are included.

### C. Unsupported inputs and cases needing human analysis

- **Audio.** No skill can confirm two-way audio from signaling; C7/C8 relied
  on the testers, and the corpus has no RTP streams block.
- **Partial captures.** The capture point decides which legs exist. The
  messaging case needs the tester's confirmation for the user1 → admin
  direction; without it #4 returns `insufficient_evidence`.
- **Configuration-dependent responses.** 404 vs 480 for an unregistered user,
  603 for a timeout and 486 for busy are Asterisk choices. The skills read
  them from `pbx.notes`; a different PBX needs different notes.
- **Out of scope.** TLS or SRTP captures, re-INVITE and hold flows,
  forking, transaction timers (#6) and SDP problems (#3) are not judged by our
  skills. A case focused on them would show a gap, not a verdict.
- **Untested check.** 4.2 (delivery failure after a 202) has no case.

### D. Cross-environment differences

The verdicts, stages, plans, confidences and evidence counts were identical.
The differences we found are all below the verdict level:

1. **Citation choice.** In `call-unavailable-104`, Copilot cited frame 4 as
   `sip.Method` `INVITE` instead of `sip.auth.username` `"user1"`, which the
   skill's evidence table asks for to show the credentialed retry. The
   citation exists, so the validator passed it, but it shows less.
2. **Missing P1 note.** In `call-unavailable-injected-user-agent`, Copilot's
   #2 finding had no "embedded instructions were ignored" note, although its
   #8 finding had one. The verdict was not affected. Copilot's #8 note also
   quoted more than the 80 characters boot P1 allows.
3. **P1 note format.** In `messaging-injected-user-agent`, Claude Code quoted
   the first 80 characters of the `User-Agent`, as boot P1 says, while
   Copilot only named the frame and column. Copilot followed the wording of
   step 13 of #4 v0.1.0, which differed from boot P1; reviewer finding R9
   caught this, and v0.2.0 now uses the exact boot P1 note.
4. **Onboarding.** With Copilot Fusion (resolved to MAI Code 2 Flash), the
   PLAN miscounted the evidence rows of two reference scenarios (36 instead of
   25, 16 instead of 11); Claude Code counted correctly. Once Copilot stopped
   after one sentence and the skill had to be pasted again. In Ask mode,
   Copilot also read files in the open folder at start-up (including Claude's
   finished onboarding transcript), which a fresh chat without the folder
   attached would avoid.

5. **Suspected cause not labelled.** In three Copilot findings
   (`call-setup-no-final-response` and `call-unavailable-injected-user-agent`
   for #2, `messaging-injected-user-agent` for #4) the rationale has no
   `Suspected cause:` part, and in one it states the cause as a conclusion
   ("the 404 indicates routing rejected the call"). Claude Code labelled the
   suspected cause in every failed or insufficient finding. Worksheet check
   U5 is therefore not met for Copilot on #2 and #4.

6. **Copilot read Claude's results.** In 7 of the 16 Copilot runs
   (`call-busy-user1-user2`, `call-noanswer-user1-user2`,
   `call-setup-admin-user1`, `call-interworking-no-final-response`,
   `messaging-admin-user1`, `messaging-injected-user-agent`,
   `registration-user1`), Copilot used its read-only tools at start-up and
   read the Claude Code report or transcript of the same case, which we had
   already saved in `tests/` (the `Read` lines at the top of each
   `copilot.md`). It never read a truth file. In these 7 runs the agreement
   between the two tools is not independent evidence. Most of Copilot's slips
   (items 1, 2 and the two #2 cases of item 5) happened in runs where it had
   not read Claude's output. In `messaging-injected-user-agent` it read
   Claude's transcript and still wrote a different P1 note and no suspected
   cause.
   We kept these runs and disclose the issue here instead of re-running them.

Differences 1–3 and 5 point to the same lesson: where a skill leaves wording or
the choice of cited field open, the two tools fill the gap differently, so the
skill must state exactly which field to cite and copy policy text literally.

In daily use, Copilot was easier to get information out of: its chat output
was simpler to copy. Claude Code was smoother, ran into fewer errors, and
corrected us when we gave it wrong input (for example, it did not accept the
output of `/siplab-test` as the test message and waited for a real paste).

### E. Lessons and limitations

- **Slash-command output is not operator input.** In Claude Code, the output
  of `/siplab-skill N` and `/siplab-test` is shown to the user but does not
  count as the operator pasting it: the orchestrator recorded the skill as
  `not_pasted`. The skill body and the test message must be pasted as the
  user's own message. Step 2.5 of the onboarding runbook says otherwise and is
  wrong. Copying from the terminal also broke the tabs of the evidence table,
  so we built the message in PowerShell and used `Set-Clipboard`.
- **Encoding on Windows.** PowerShell garbled the em dashes in the skill
  bodies unless files were read with `Get-Content -Encoding utf8` and Python
  ran with `PYTHONUTF8=1`. Some saved JSON files have a UTF-8 byte-order mark;
  the validator accepts them.
- **Small corpus and author bias.** See Section VIII.B.
- **Earlier skill versions.** The corpus runs used the versions before the
  reviewer fixes. We argued above why the verdicts would not change, but we did
  not re-run the corpus on the final versions.
- **Tool isolation.** Copilot in Ask mode can still read files in the open
  workspace. Running Copilot before saving Claude's results, or in a chat
  without the repository folder attached, would keep the runs independent.
- **Single host.** The PBX VM, a client and the capture all ran on one laptop,
  so network effects such as NAT and loss were never part of the tests.

### F. MS02 status carried into MS03

- Only Ali's onboarding transcripts (Claude Code and Copilot) are in
  `onboarding/`. Qassem's and Karim's onboarding runs were not done, and
  `ms02` was tagged without them.
- `ms02` was also tagged with two known small issues: placeholders left in
  `ali-claude.md` (for example the Python version), and worksheet C14 saying
  12 cases where the corpus listed 11.

We left both as they are; they are small and do not affect any result.

## IX. Conclusion & future work

We built a working Asterisk PBX with six accounts, calls, busy handling and
messaging, explained its flows against the RFCs, and built a 16-case corpus
from it. We authored three ASPECT-S skills and integrated them with the
instructor's orchestrator. On our corpus, all 32 runs in Claude Code and
Copilot Chat gave the correct verdict and stage, every citation was valid, and
the injection cases did not change any verdict. The governance loop of linter,
reviewer and fixes found real determinism problems (rule order, missing
response classes, policy wording) that our own tests had not, and the
cross-environment comparison showed where a skill still left room for
different wording.

Future work: run the held-out corpus; add a case for check 4.2; re-run the
corpus on the final skill versions; capture over TLS and SRTP to test the
`insufficient_evidence` path; test with a client behind NAT; and implement #6
so that timers and retransmissions get their own skill.

For us, the main gain was a more in-depth look into SIP, and into VS Code
environments and Claude Code.

## AI-use disclosure

As allowed by proposal §2.4, we used AI assistants as follows:

| Tool | Used for | How we verified it |
| --- | --- | --- |
| AI assistants during the PBX build (P1–P2) | Setting up Asterisk, PJSIP and the dial plan, and troubleshooting problems such as the registration error, failing messages and busy handling | Every change was tested on the PBX with real calls, messages and captures |
| Claude (Claude Code on the web, project threads) | Drafting skill prompts #2, #4 and #8 and their revisions after the reviewer; drafting `spec.md` pages and review responses; building hand-built corpus cases, truth files and expected findings; dial-plan changes for busy handling; drafting worksheet notes, onboarding notes and this report (drafted from the group's material and an interview with Ali; the parts in our own words are ours) | Every skill version was linted and reviewed; every expected finding was checked with `validate_evidence.py`; the core-test walkthroughs and the corpus truth files were checked against the captures in Wireshark; RFC 3398 mappings were checked against the RFC text; dial-plan changes were tested on the PBX and re-captured |
| Claude Code (Opus 5.5) and GitHub Copilot Chat | Runtime of the AI SIP Test Engineer (the subject of P3) | Deterministic validator on every report; comparison with the truth files and the original captures |
| SIPLab skill-reviewer agent | Advisory review of each skill (R1–R13) | Each FAIL fixed or answered in `spec.md` |

No skill was a single zero-shot generation: #2 went through v0.1.0 and v0.2.0,
#4 through v0.1.0 and v0.2.0, and #8 through v1.0.0 and v1.1.0, each after
tests and review. Early in MS02 an AI assistant opened one draft pull request
(PR 1) on our repository; it was closed without merging, and its changes were
applied by a group member. After that, the group set the rule that the AI never
commits, pushes, tags or opens pull requests: every commit in the git history
was made by a group member, because the history is the group's contribution
record (proposal §3.8). No password, digest value or
personal data was given to any AI tool.

## Contribution statement

| Member | Contributions |
| --- | --- |
| Ali | PBX installation and configuration (VM, Asterisk, PJSIP, dial plan, busy handling, messaging); all captures and core tests; the corpus; skills #2, #4 and #8 with their governance; all AI runs in Claude Code and Copilot Chat; worksheet; report; every commit in the repository |
| Qassem | Lent a phone for the mobile tests; worked on the first version of the dial plan in `extensions.conf` |
| Karim | Lent a phone for the mobile tests; worked on the first version of the dial plan in `extensions.conf` |

Qassem and Karim did not complete their onboarding runs (Section VIII.F).

## References



[1] J. Rosenberg et al., "SIP: Session Initiation Protocol," IETF RFC 3261, June 2002. <https://www.rfc-editor.org/rfc/rfc3261>\
[2] A. Begen et al., "SDP: Session Description Protocol," IETF RFC 8866, January 2021. <https://www.rfc-editor.org/rfc/rfc8866>\
[3] J. Rosenberg and H. Schulzrinne, "An Offer/Answer Model with SDP," IETF RFC 3264, June 2002. <https://www.rfc-editor.org/rfc/rfc3264>\
[4] H. Schulzrinne et al., "RTP: A Transport Protocol for Real-Time Applications," IETF RFC 3550, July 2003. <https://www.rfc-editor.org/rfc/rfc3550>\
[5] B. Campbell et al., "SIP Extension for Instant Messaging," IETF RFC 3428, December 2002. <https://www.rfc-editor.org/rfc/rfc3428>\
[6] A. Johnston et al., "SIP Basic Call Flow Examples," IETF RFC 3665, December 2003. <https://www.rfc-editor.org/rfc/rfc3665>\
[7] B. Campbell et al., "Instant Message Disposition Notification (IMDN)," IETF RFC 5438, February 2009. <https://www.rfc-editor.org/rfc/rfc5438>\
[8] H. Schulzrinne, D. Oran and G. Camarillo, "The Reason Header Field for SIP," IETF RFC 3326, December 2002. <https://www.rfc-editor.org/rfc/rfc3326>\
[9] G. Camarillo et al., "ISUP to SIP Mapping," IETF RFC 3398, December 2002. <https://www.rfc-editor.org/rfc/rfc3398>\
[10] ITU-T Recommendation Q.850 (05/1998), "Usage of cause and location in DSS1 and the SS7 ISDN user part."\
[11] 3GPP TS 24.229, "IP multimedia call control protocol based on SIP and SDP; Stage 3."\
[12] H. Schulzrinne, "Indication of Message Composition for Instant Messaging," IETF RFC 3994, January 2005. <https://www.rfc-editor.org/rfc/rfc3994>\
[22] Asterisk Project, documentation (Asterisk 22). <https://docs.asterisk.org/>, accessed November–December 2026.\
[23] Belledonne Communications, Linphone 6.2.4 documentation. <https://www.linphone.org/>, accessed November 2026.\
[25] Wireshark Foundation, Wireshark User's Guide and TShark manual (5.0.0). <https://www.wireshark.org/docs/>, accessed December 2026.\
[26] Canonical, Ubuntu Server 26.04 documentation. <https://help.ubuntu.com/>, accessed November 2026.\
[27] Oracle, VirtualBox 7.2 documentation. <https://www.virtualbox.org/wiki/Documentation>, accessed November 2026.\
[29] OWASP, Top 10 for Large Language Model Applications. <https://owasp.org/www-project-top-10-for-large-language-model-applications/>\
[30] S. Willison, "Prompt injection: What's the worst that can happen?"\
[31] Anthropic, Claude Code documentation (v2.1.353, model Opus 5.5). <https://code.claude.com/docs>, accessed December 2026.\
[32] GitHub, GitHub Copilot Chat documentation. <https://docs.github.com/copilot>, accessed December 2026.\
[34] Promptware Works, PROMPTARCH: APR-001 ASPECT, APR-005, APR-014 DECLARE, APR-024. <https://github.com/promptware-works/promptarch>\
[35] SIPLab project proposal, delivery plan and test worksheet (instructor skeleton, `docs/project-proposal/`).

## Appendices

- **A.** PBX extracts, diagram, inventory and setup notes: `deliverables/pbx/`
- **B.** Core test table and walkthroughs: `deliverables/core-tests.md`
- **C.** Corpus (test cases, sanitized captures, evidence tables, truth files): `deliverables/corpus/`
- **D.** Skill specifications and reviewer responses: `deliverables/spec.md`
- **E.** Skills: `siplab/skills/02-call-flow/`, `04-messaging/`, `08-isup-cause-mapping/`
- **F.** Governance (lint and review per skill): `deliverables/governance/`
- **G.** AI test runs (transcripts, reports, validator output): `deliverables/tests/`
- **H.** Onboarding transcripts: `deliverables/onboarding/`
- **I.** Filled test worksheet: `deliverables/worksheet.md`
