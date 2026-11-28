# Core tests (P2)

## Test table

| ID | Preconditions | Steps | Expected | Observed | Pass/Fail | Capture |
| --- | --- | --- | --- | --- | --- | --- |
| C7 | | | | | | |

## Signaling walkthroughs

### Registration

{Frame-by-frame walkthrough with RFC references.}

### Call setup and teardown

{Including the SDP offer/answer and the ACK.}

### Messaging

### Failed or rejected call


## Registration (C11)

Capture: `registration.raw.pcapng` (kept out of git). Frame numbers refer to this file.
Evidence table: `deliverables/pbx/registration-evidence/registration.evidence.tsv`.

| Frame | Direction | Message | What it means | RFC reference |
|---|---|---|---|---|
| 1 | phone → PBX | REGISTER, no credentials, `Expires: 3600` | Initial attempt. The registrar can't yet identify the user, so there is no Authorization header. | RFC 3261 §10.2.1 (Adding Bindings) |
| 2 | PBX → phone | 401 Unauthorized, digest challenge (realm `asterisk`, MD5, qop `auth`) | The registrar challenges the client to prove knowledge of the password. This is expected, not a failure. The nonce is not shown. | RFC 3261 §22.1 (Framework), §22.4 (The Digest Authentication Scheme) |
| 3 | phone → PBX | REGISTER with Authorization header, `Expires: 3600`, username `user1` | The client retries with a digest answer computed from the password and the challenge. The response value is not shown. | RFC 3261 §22.4 |
| 4 | PBX → phone | 200 OK, `Expires: 3600` | The binding is accepted. Granted expiry: 3600 seconds, the same value the phone requested. The Contact header's `expires=3599` is the remaining time, not the granted value. | RFC 3261 §10.3 (Processing REGISTER Requests) |
| 25 | phone → PBX | REGISTER with Authorization header, `Expires: 0`, username `user1` | De-registration. Removes the binding. This is check 1.3. | RFC 3261 §10.2.2 (Removing Bindings) |
| 26 | PBX → phone | 200 OK, `Expires: 0` | De-registration is accepted. | RFC 3261 §10.2.2 |

Digest values (nonce, response, cnonce) are deliberately omitted.