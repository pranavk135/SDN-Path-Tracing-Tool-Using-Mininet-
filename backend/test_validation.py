"""
SDN Path Tracer - Validation & Regression Tests
Run this AFTER Mininet + Ryu are running and pingall has been executed
"""

import requests
import subprocess

RYU = "http://localhost:8080"
PROXY = "http://localhost:5000"

PASS = "\033[92m[PASS]\033[0m"
FAIL = "\033[91m[FAIL]\033[0m"

def test(name, condition):
    print(f"  {PASS if condition else FAIL} {name}")
    return condition

def run_tests():
    results = []
    print("\n========================================")
    print("   SDN Path Tracer - Validation Tests")
    print("========================================\n")

    # ── Test 1: Ryu API reachable ─────────────────────────────────────────────
    print("[ Test 1: Controller Connectivity ]")
    try:
        res = requests.get(f"{RYU}/stats/switches", timeout=3)
        switches = res.json()
        results.append(test("Ryu REST API reachable", res.status_code == 200))
        results.append(test(f"4 switches connected (found {len(switches)})", len(switches) == 4))
    except Exception as e:
        results.append(test(f"Ryu REST API reachable - ERROR: {e}", False))
        print("  Skipping remaining tests - Ryu not reachable\n")
        return results

    # ── Test 2: Flow rules installed ─────────────────────────────────────────
    print("\n[ Test 2: Flow Rules ]")
    total_flows = 0
    for sw in switches:
        res = requests.get(f"{RYU}/stats/flow/{sw}")
        flows = res.json().get(str(sw), [])
        total_flows += len(flows)
        results.append(test(f"Switch s{sw} has flow rules ({len(flows)} rules)", len(flows) > 0))

    # ── Test 3: MAC table populated ───────────────────────────────────────────
    print("\n[ Test 3: MAC Learning ]")
    try:
        res = requests.get(f"{PROXY}/switches", timeout=3)
        results.append(test("Flask proxy reachable", res.status_code == 200))
    except:
        results.append(test("Flask proxy reachable", False))

    # ── Test 4: Path tracing ──────────────────────────────────────────────────
    print("\n[ Test 4: Path Tracing ]")
    pairs = [
        ("00:00:00:00:00:01", "00:00:00:00:00:02", "h1->h2"),
        ("00:00:00:00:00:01", "00:00:00:00:00:03", "h1->h3"),
        ("00:00:00:00:00:02", "00:00:00:00:00:04", "h2->h4"),
    ]
    for src, dst, label in pairs:
        found = False
        for sw in switches:
            res = requests.get(f"{RYU}/stats/flow/{sw}")
            flows = res.json().get(str(sw), [])
            for flow in flows:
                match = flow.get('match', {})
                if match.get('dl_src') == src and match.get('dl_dst') == dst:
                    found = True
                    break
        results.append(test(f"Path traceable: {label}", found))

    # ── Test 5: Firewall block ────────────────────────────────────────────────
    print("\n[ Test 5: Firewall (h1 blocked from h4) ]")
    blocked_found = False
    for sw in switches:
        res = requests.get(f"{RYU}/stats/flow/{sw}")
        flows = res.json().get(str(sw), [])
        for flow in flows:
            match = flow.get('match', {})
            actions = flow.get('actions', [])
            if (match.get('eth_src') == '00:00:00:00:00:01' and
                    match.get('eth_dst') == '00:00:00:00:00:04' and
                    actions == []):
                blocked_found = True
    results.append(test("Firewall DROP rule installed for h1->h4", blocked_found))

    # ── Summary ───────────────────────────────────────────────────────────────
    passed = sum(results)
    total = len(results)
    print(f"\n========================================")
    print(f"  Results: {passed}/{total} tests passed")
    print(f"========================================\n")
    return results

if __name__ == '__main__':
    run_tests()
