# SDN Path Tracing Tool

An SDN-based network path tracing tool built using **Mininet**, **Ryu Controller**, and **OpenFlow 1.3**. The tool identifies and visualizes the path taken by packets across a simulated network topology, with support for firewall-based packet blocking.

---

## Problem Statement

In traditional networks, packet forwarding decisions are distributed across each switch, making it hard to observe or control packet paths. This project implements an SDN solution where a centralized Ryu controller handles all forwarding logic, installs explicit flow rules on switches, and exposes a REST API to trace and visualize packet paths in real time.

---

## Project Structure

```
sdn-path-tracer/
├── topology/
│   └── custom-topo.py        # Mininet topology (4 switches, 4 hosts)
├── backend/
│   ├── sdn_controller.py     # Custom Ryu controller (packet_in, MAC learning, firewall)
│   ├── proxy.py              # Flask CORS proxy for frontend
│   └── path_tracer.py        # CLI path tracing tool
└── frontend/
    └── index.html            # Visual path tracer UI
```

---

## Topology

```
h1 --- s1 --- s2 --- s3 --- s4 --- h4
              |      |
              h2     h3
```

- 4 OVS switches (s1–s4) running OpenFlow 1.3
- 4 hosts (h1–h4) with static MACs and IPs
- Linear topology (no loops)
- Remote controller: Ryu at 127.0.0.1:6633

---

## Setup & Execution

### Prerequisites

```bash
sudo apt install mininet -y
pip3 install ryu eventlet==0.33.3 flask flask-cors requests
# Patch Ryu for Python 3.10
sed -i 's/from eventlet.wsgi import ALREADY_HANDLED/ALREADY_HANDLED = b""/g' \
  ~/.local/lib/python3.10/site-packages/ryu/app/wsgi.py
```

### Run Order

**Terminal 1 — Start Ryu Controller**
```bash
ryu-manager backend/sdn_controller.py backend/ofctl_rest
```
> Or use simple_switch_stp_13 if custom controller has issues:
> `ryu-manager ryu.app.simple_switch_stp_13 ryu.app.ofctl_rest`

**Terminal 2 — Start Mininet Topology**
```bash
sudo mn -c
sudo python3 topology/custom-topo.py
```

**Terminal 3 — Start Flask Proxy**
```bash
python3 backend/proxy.py
```

**Browser — Open Frontend**
```
Open frontend/index.html in Firefox/Chrome
```

---

## Test Scenarios

### Scenario 1 — Normal Forwarding (Learning Switch)

```bash
mininet> pingall
```

Expected: All hosts reach each other (0% packet loss). Ryu learns MAC addresses and installs flow rules on each switch.

```bash
mininet> h1 ping h2 -c 5
```

Expected output:
```
5 packets transmitted, 5 received, 0% packet loss
rtt min/avg/max = 0.1/0.2/0.3 ms
```

### Scenario 2 — Firewall Blocking (h1 ↔ h4 Blocked)

The controller blocks traffic between h1 and h4 via firewall rules in `sdn_controller.py`.

```bash
mininet> h1 ping h4 -c 5   # Should FAIL (blocked)
mininet> h1 ping h2 -c 5   # Should PASS (allowed)
mininet> h1 ping h3 -c 5   # Should PASS (allowed)
```

---

## Performance Observation

### Latency (ping)

```bash
mininet> h1 ping h2 -c 10
mininet> h1 ping h3 -c 10
mininet> h2 ping h4 -c 10
```

### Throughput (iperf)

```bash
# Terminal: start iperf server on h2
mininet> h2 iperf -s &

# Terminal: run iperf client from h1
mininet> h1 iperf -c 10.0.0.2 -t 10
```

### Flow Table Inspection

```bash
mininet> sh ovs-ofctl dump-flows s1 -O OpenFlow13
mininet> sh ovs-ofctl dump-flows s2 -O OpenFlow13
```

### REST API Stats

```bash
curl http://localhost:8080/stats/switches
curl http://localhost:8080/stats/flow/1
curl http://localhost:8080/stats/flow/2
```

---

## Expected Output

### pingall
```
h1 -> h2 h3 h4
h2 -> h1 h3 h4
h3 -> h1 h2 h4
h4 -> h1 h2 h3
*** Results: 0% dropped
```

### Flow table (s1 after pingall)
```
priority=1, in_port=1, dl_src=00:00:00:00:00:01, dl_dst=00:00:00:00:00:02, actions=output:2
priority=1, in_port=2, dl_src=00:00:00:00:00:02, dl_dst=00:00:00:00:00:01, actions=output:1
priority=0, actions=CONTROLLER:65535
```

### iperf result
```
[  3]  0.0-10.0 sec  ~112 MBytes  ~94 Mbits/sec
```

---

## SDN Concepts Demonstrated

| Concept | Implementation |
|---------|---------------|
| Controller-Switch interaction | Ryu ↔ OVS via OpenFlow 1.3 over TCP:6633 |
| packet_in event | Unmatched packets sent to Ryu for decision |
| MAC Learning | Controller builds mac_to_port table dynamically |
| Flow Rule Installation | match(src,dst,port) → action(OUTPUT:port) |
| Firewall/Blocking | Empty action list = DROP for blocked MAC pairs |
| Path Tracing | REST API flow rule lookup → hop-by-hop path |
| Visualization | D3-style SVG topology with highlighted path |

---

## References

- [Ryu SDN Framework Documentation](https://ryu.readthedocs.io/)
- [Mininet Documentation](http://mininet.org/overview/)
- [OpenFlow 1.3 Specification](https://opennetworking.org/wp-content/uploads/2014/10/openflow-spec-v1.3.0.pdf)
- [Open vSwitch Documentation](https://docs.openvswitch.org/)
