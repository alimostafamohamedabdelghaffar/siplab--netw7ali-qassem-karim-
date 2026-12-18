# PBX setup notes (MS01)

## Versions
- Host: Windows 11, VirtualBox 7.2.22
- Guest: Ubuntu Server 26.04.1 LTS (`siplab-pbx`)
- Asterisk: 22.5.2
- Clients: Linphone 6.2.4 (desktop and two iPhones), SDK 5.5.39

## Steps completed
1. Created the VM in VirtualBox: 2048 MB RAM, 20 GB disk, network set to Bridged Adapter on the Wi-Fi card.
2. Installed Ubuntu Server from the ISO, then removed the ISO from the VM.
3. Checked the network with `ip addr show`. Address during setup: 172.20.10.4 (will change when moving networks).
4. Installed Asterisk with `sudo apt install asterisk`.
5. Confirmed the service is running with `sudo systemctl status asterisk`.
6. Added a [transport-udp] block on UDP 5060 in pjsip.conf, then ran pjsip reload.
7. Created admin and user1 to user5, each with an endpoint, an auth block, and an AOR. A typo in [user-auth] (line 1779) caused 500 Server Internal Error. Fixed to [user1-auth].
8. Each AOR has max_contacts=1. A second device for the same user gets 403 Forbidden, as happened with user2.
9. The first dial plan used Dial only, and messages failed with "Cannot determine best translation path". The [internal] context now checks the channel type with GotoIf and routes messages with MessageSend.
10. Linphone's Domain and Registrar URI must match the VM's current address. Update both in every client after changing networks.
11. Busy handling: with call waiting on in Linphone, a second call to a user who was already in a call rang through instead of getting 486. Extensions 100–105 in [internal] now check `DEVICE_STATE(PJSIP/<user>)` before Dial() and `DIALSTATUS` after it; any state other than NOT_INUSE, UNAVAILABLE or UNKNOWN (for example INUSE or ONHOLD), or a BUSY Dial() result, goes to `Hangup(17)`, which sends 486 Busy Here with `Reason: Q.850;cause=17` to the caller. A first version used `Busy(5)`; its 486 carried `Reason: Q.850;cause=0` because Busy() sets no hangup cause, so it was replaced. A first version matched only INUSE and missed a callee whose other call was on hold. Linphone dials by name (`user2@internal`), so the `admin` and `user1`–`user5` name extensions now `Goto` the numbered extension (admin → 100, userN → 10N) instead of dialing directly; before that, name calls skipped the busy check. This also fixed extension 102, whose busy check came after Dial() and jumped to a missing `busy` label. See `extensions.conf`.

## Known messages
- Asterisk logs `radcli: can't open /etc/radiusclient-ng/radiusclient.conf`. This is harmless: the RADIUS client library is not used in this project.
- 489 Bad Event for presence PUBLISH: presence isn't configured, so Asterisk refuses it. Harmless.
- 415 Unsupported Media Type for typing indicators. Harmless.