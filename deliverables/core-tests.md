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

## Call setup and teardown (C12)

Capture: `call-setup.raw.pcapng` (kept out of git). Frame numbers refer to this file, which was saved with the display filter applied, so it contains only frames 1 to 7.
Evidence table: `deliverables/pbx/registration-evidence/call-setup.evidence.tsv`.

| Frame | Direction | Message | What it means | RFC reference |
|---|---|---|---|---|
| 1 | PBX → user1 | INVITE with SDP offer (PCMU, PCMA, telephone-event 101; audio port 18772) | Call setup starts. The offer lists the media and codecs the caller can accept. | RFC 3261 §13.2.1 (Creating the Initial INVITE); RFC 3264 §5 (Generating the Initial Offer) |
| 2 | user1 → PBX | 100 Trying | The INVITE was received. Provisional response, not a failure. | RFC 3261 §21.1.1 (verify) |
| 3 | user1 → PBX | 180 Ringing | The callee is alerting. Provisional response. | RFC 3261 §21.1.2 (verify) |
| 4 | user1 → PBX | 200 OK with SDP answer (PCMU, PCMA, telephone-event 101; audio port 57965) | Call answered. The answer picks a codec both sides support (PCMU/PCMA). | RFC 3264 §6 (Generating the Answer) |
| 5 | PBX → user1 | ACK | Confirms the 200 OK. The session is established. | RFC 3261 §13.2.2.4 (2xx Responses; verify the ACK text) |
| 6 | user1 → PBX | BYE | user1 ends the call. | RFC 3261 §15.1 (Terminating a Session with a BYE Request) |
| 7 | PBX → user1 | 200 OK (BYE) | Teardown is acknowledged. The dialog ends. | RFC 3261 §15.1 |

The capture contains only the PBX-to-user1 leg. The admin leg is not captured, so the SDP answer comes from the PBX.


Mode                 LastWriteTime         Length Name                                                                                                                 
----                 -------------         ------ ----                                                                                                                 
dar--l        11/26/2026   2:20 PM                01-setup                                                                                                             
-a----         12/3/2026   3:09 PM            625 call-setup.evidence.tsv                                                                                              
-a---l        11/15/2026  12:47 PM          60631 during call.png                                                                                                      
-a---l        11/15/2026  12:50 PM          44538 intiation.png                                                                                                        
-a---l        11/28/2026  11:35 PM            479 registration.evidence.tsv                                                                                            
-a---l        11/15/2026  12:46 PM          48770 termination.png           


## Failed call (C13)

Evidence: `pbx/registration-evidence/call-fail.evidence.tsv`, frames 1–7 (capture `pbx/raw/call-fail.raw.pcapng`, not committed).

| Frame | Direction | Message | What it shows | RFC reference |
|---|---|---|---|---|
| 1 | phone → PBX | INVITE to `sip:104`, no credentials | user1 starts a call to 104 | RFC 3261 §13.2.1 |
| 2 | PBX → phone | 401 Unauthorized | the PBX challenges the INVITE with a digest challenge | RFC 3261 §22.2 |
| 3 | phone → PBX | ACK | the phone acknowledges the 401 | RFC 3261 §17.1.1.3 |
| 4 | phone → PBX | INVITE to `sip:104` with Authorization, username `user1` | the phone retries with credentials | RFC 3261 §22.4 |
| 5 | PBX → phone | 100 Trying | the PBX has accepted the INVITE | RFC 3261 §21.1.1 |
| 6 | PBX → phone | 404 Not Found | the call fails; the PBX returns 404 for 104 | RFC 3261 §21.4.4 |
| 7 | phone → PBX | ACK | the phone acknowledges the final failure response | RFC 3261 §17.1.1.3 |

The call failed with 404 Not Found. The dialplan routes 104 to user4 in the `internal` context, and user1 is also in `internal`. The capture does not show why the PBX returned 404.