#!/usr/bin/env python3
"""
Integration smoke-test: verifies every agent can complete a real LLM call.
Run with: python scripts/test_all_agents.py
(Requires backend to be running and GROQ_API_KEY set in .env)
"""
import sys
import time
import httpx

BASE = "http://127.0.0.1:8000"
TIMEOUT = 90.0


def check_health(client: httpx.Client) -> bool:
    try:
        r = client.get(f"{BASE}/health", timeout=5)
        return r.status_code == 200
    except Exception as e:
        print(f"  ✗ Backend not reachable: {e}")
        return False


def main():
    with httpx.Client(timeout=TIMEOUT) as c:
        print("==> Checking backend health…")
        if not check_health(c):
            print("ERROR: Backend is not running. Start it first.")
            sys.exit(1)
        print("  ✓ Backend healthy\n")

        print("==> Fetching agents…")
        agents = c.get(f"{BASE}/agents").json()
        if not agents:
            print("  No agents found. Have you started the backend (which seeds templates)?")
            sys.exit(1)
        print(f"  Found {len(agents)} agent(s)\n")

        ok = 0
        fail = 0
        for a in agents:
            print(f"  Testing '{a['name']}' ({a['model']})…", end=" ", flush=True)
            t0 = time.time()
            try:
                r = c.post(f"{BASE}/agents/{a['id']}/test", json={"message": "Reply with only the word OK."})
                elapsed = time.time() - t0
                if r.status_code == 200:
                    reply = r.json()["response"][:60].replace("\n", " ")
                    print(f"✓ ({elapsed:.1f}s) → {reply}")
                    ok += 1
                else:
                    print(f"✗ HTTP {r.status_code}: {r.text[:80]}")
                    fail += 1
            except Exception as exc:
                print(f"✗ Exception: {exc}")
                fail += 1

        print(f"\n  Results: {ok}/{len(agents)} passed, {fail} failed")

        print("\n==> Fetching workflows…")
        workflows = c.get(f"{BASE}/workflows").json()
        print(f"  Found {len(workflows)} workflow(s)")
        for w in workflows:
            print(f"    • {w['name']} ({len(w['nodes'])} nodes, {len(w['edges'])} edges)")

        print("\n==> Fetching tools…")
        tools = c.get(f"{BASE}/tools").json()
        print(f"  Tools: {', '.join(tools)}")

        if fail > 0:
            sys.exit(1)
        print("\n✅ All checks passed!")


if __name__ == "__main__":
    main()
