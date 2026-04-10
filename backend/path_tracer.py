import requests
from collections import defaultdict

RYU_API = "http://localhost:8080"  # Ryu REST API directly

def get_switches():
    res = requests.get(f"{RYU_API}/stats/switches")
    return res.json()

def get_flow_rules(dpid):
    res = requests.get(f"{RYU_API}/stats/flow/{dpid}")
    return res.json()

def get_all_flows():
    switches = get_switches()
    all_flows = {}
    for sw in switches:
        flows = get_flow_rules(sw)
        all_flows[sw] = flows.get(str(sw), [])
    return all_flows

def trace_path(src_mac, dst_mac):
    all_flows = get_all_flows()
    path = []
    visited = set()

    current_switch = None
    for sw, flows in all_flows.items():
        for flow in flows:
            match = flow.get('match', {})
<<<<<<< HEAD
            if (match.get('dl_src') == src_mac or match.get('eth_src') == src_mac) and \
   (match.get('dl_dst') == dst_mac or match.get('eth_dst') == dst_mac):
=======
            if match.get('dl_src') == src_mac and match.get('dl_dst') == dst_mac:
>>>>>>> 794e94a539d1549ef99e3a67b766bf8aedb6a73b
                current_switch = sw
                break
        if current_switch:
            break

    if not current_switch:
        print(f"No flow rule found for {src_mac} -> {dst_mac}")
        return []

    path.append(f"Host({src_mac})")
    path.append(f"Switch s{current_switch}")
    visited.add(current_switch)

    while True:
        found_next = False
        flows = all_flows.get(current_switch, [])
        for flow in flows:
            match = flow.get('match', {})
            actions = flow.get('actions', [])
            if match.get('dl_src') == src_mac and match.get('dl_dst') == dst_mac:
                for action in actions:
                    if 'OUTPUT' in str(action):
                        next_switch = find_next_switch(current_switch, all_flows, src_mac, dst_mac, visited)
                        if next_switch:
                            path.append(f"Switch s{next_switch}")
                            visited.add(next_switch)
                            current_switch = next_switch
                            found_next = True
                        else:
                            path.append(f"Host({dst_mac})")
                            return path
        if not found_next:
            path.append(f"Host({dst_mac})")
            break

    return path

def find_next_switch(current_sw, all_flows, src_mac, dst_mac, visited):
    for sw, flows in all_flows.items():
        if sw in visited:
            continue
        for flow in flows:
            match = flow.get('match', {})
            if match.get('dl_src') == src_mac and match.get('dl_dst') == dst_mac:
                return sw
    return None

def print_path(path):
    if not path:
        print("No path found!")
        return
    print("\n=== PATH TRACE RESULT ===")
    print(" --> ".join(path))
    print(f"Total hops: {len(path)}")
    print("=========================\n")

def show_all_flows():
    all_flows = get_all_flows()
    print("\n=== FLOW RULES PER SWITCH ===")
    for sw, flows in all_flows.items():
        print(f"\nSwitch s{sw}:")
        for flow in flows:
            match = flow.get('match', {})
            actions = flow.get('actions', [])
            priority = flow.get('priority', 0)
            if match:
                print(f"  Priority:{priority} Match:{match} Actions:{actions}")
    print("==============================\n")

if __name__ == '__main__':
    print("SDN Path Tracer")
    print("===============")
    show_all_flows()

    pairs = [
        ("00:00:00:00:00:01", "00:00:00:00:00:02"),
        ("00:00:00:00:00:01", "00:00:00:00:00:03"),
        ("00:00:00:00:00:01", "00:00:00:00:00:04"),
        ("00:00:00:00:00:02", "00:00:00:00:00:04"),
    ]

    for src, dst in pairs:
        print(f"Tracing path: {src} -> {dst}")
        path = trace_path(src, dst)
        print_path(path)
