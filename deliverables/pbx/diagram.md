# System and network diagram (MS01)

```mermaid
flowchart LR
    subgraph HomeWiFi["Home Wi-Fi 192.168.178.0/24"]
        PC["Windows PC<br/>Linphone desktop (admin)<br/>192.168.178.183"]
        P1["Phone 1 (iPhone)<br/>Linphone mobile (user1)<br/>192.168.178.178"]
        P2["Phone 2<br/>Linphone mobile (user2)<br/>192.168.178.176"]
        subgraph VM["VirtualBox VM siplab-pbx (bridged)"]
            AST["Asterisk 22.5.2 PBX<br/>UDP 5060<br/>192.168.178.191"]
        end
    end
    PC -- "REGISTER / INVITE (UDP 5060)" --> AST
    P1 -- "REGISTER / INVITE (UDP 5060)" --> AST
    P2 -- "REGISTER / INVITE (UDP 5060)" --> AST
    P1 <-. "RTP audio (via PBX)" .-> AST
```

Addresses shown are from the home Wi-Fi test (11/15/2026). The phone-hotspot test (11/14 and 11/17/2026) used the VM at 172.20.10.4.