# PBX setup notes (MS01)

## Versions
- Host: Windows 11, VirtualBox 7.2.22
- Guest: Ubuntu Server 26.04.1 LTS (`siplab-pbx`)
- Asterisk: 22.5.2

## Steps completed
1. Created the VM in VirtualBox: 2048 MB RAM, 20 GB disk, network set to Bridged Adapter on the Wi-Fi card.
2. Installed Ubuntu Server from the ISO, then removed the ISO from the VM.
3. Checked the network with `ip addr show`. Address during setup: 172.20.10.4 (will change when moving networks).
4. Installed Asterisk with `sudo apt install asterisk`.
5. Confirmed the service is running with `sudo systemctl status asterisk`.

## Known messages
- Asterisk logs `radcli: can't open /etc/radiusclient-ng/radiusclient.conf`. This is harmless: the RADIUS client library is not used in this project.