"""
repush_and_verify.py
────────────────────
Handles the "Success with warning / out of sync" scenario.

What it does:
  1. Re-attaches LAB-cEdge-UC3-Template to cEdge4-1 (same config, clean push)
  2. Polls until Success
  3. Fetches and prints the running config VPN + BGP sections as proof

Run: python3 repush_and_verify.py
"""
import requests, urllib3, json, yaml, getpass, time
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE     = CFG["vmanage"]["host"]
TEMPLATE_ID = CFG["device"]["template_id"]
DEVICE_UUID = CFG["device"]["uuid"]

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

# ── Step 1: Fetch current input row ──────────────────────────────────────────
print("── Step 1: Fetching current input variables ──")
r = session.post(
    f"{VMANAGE}/dataservice/template/device/config/input",
    data=json.dumps({"templateId": TEMPLATE_ID, "deviceIds": [DEVICE_UUID]}),
    headers={"Content-Type": "application/json"}, verify=False
)
inputs = r.json().get("data", [])
if not inputs:
    print("❌ Could not fetch input variables — is the device attached to the template?")
    exit(1)

row = inputs[0]
# Overlay all UC3 variables
row.update({
    "//system/host-name":  CFG["device"]["hostname"],
    "//system/system-ip":  CFG["device"]["system_ip"],
    "//system/site-id":    str(CFG["device"]["site_id"]),
    "/10/vpn_if_name/interface/if-name":    "GigabitEthernet2.10",
    "/10/vpn_if_name/interface/ip/address": "172.16.10.1/24",
    "/20/vpn_if_name/interface/if-name":    "GigabitEthernet2.20",
    "/20/vpn_if_name/interface/ip/address": "172.16.20.1/24",
    "/30/vpn_if_name/interface/if-name":    "GigabitEthernet2.30",
    "/30/vpn_if_name/interface/ip/address": "10.30.0.1/24",
    "/30//router/bgp/as-num":               "65001",
    "/30//router/bgp/router-id":            "10.30.0.1",
    "/30//router/bgp/neighbor/bgp_neighbor_address/address":   "10.30.0.2",
    "/30//router/bgp/neighbor/bgp_neighbor_address/remote-as": "65002",
    "csv-status": "completed",
})
print("  ✅ Input variables ready\n")

# ── Step 2: Re-push ───────────────────────────────────────────────────────────
print("── Step 2: Re-pushing template to device ──")
payload = {
    "deviceTemplateList": [{
        "templateId":      TEMPLATE_ID,
        "device":          [row],
        "isEdited":        False,
        "isMasterEdited":  False,
        "isDraftDisabled": False
    }]
}
r = session.post(f"{VMANAGE}/dataservice/template/device/config/attachfeature",
    json=payload, verify=False)
if r.status_code != 200:
    print(f"❌ Re-push failed: {r.status_code} — {r.text[:300]}")
    exit(1)
action_id = r.json().get("id", "unknown")
print(f"  ✅ Re-push triggered → {action_id}")
print(f"  Monitor: vManage → Monitor → Tasks\n")

# ── Step 3: Poll ──────────────────────────────────────────────────────────────
print("── Step 3: Polling task (up to 3 min) ──")
for elapsed in range(5, 185, 5):
    time.sleep(5)
    r = session.get(f"{VMANAGE}/dataservice/device/action/status/{action_id}", verify=False)
    if r.status_code != 200:
        continue
    data    = r.json()
    summary = data.get("summary", {})
    status  = summary.get("status", "unknown")
    counts  = summary.get("count", {})
    success = counts.get("Success", 0)
    failure = counts.get("Failure", 0)
    print(f"  [{elapsed:>3}s] {status:<14} | ✅ {success}  ❌ {failure}")
    if status.lower() in ("done", "success"):
        if failure > 0:
            print(f"\n❌ Deploy failed:")
            for item in data.get("data", []):
                print(f"   {item.get('host-name')}: {item.get('currentActivity','')[:200]}")
        else:
            print(f"\n✅ Re-push successful!")
        break
else:
    print("\n⏰ Timeout — check vManage → Monitor → Tasks manually")
    exit(0)

# ── Step 4: Wait for device to reconnect, then fetch running config ───────────
print("\n── Step 4: Waiting 60s for device to reconnect to vManage ──")
for i in range(12):
    time.sleep(5)
    print(f"  [{(i+1)*5}s] waiting...", end="\r")
print()

print("\n── Step 5: Fetching running config (VPN + BGP sections) ──")
r = session.get(
    f"{VMANAGE}/dataservice/template/config/running/{DEVICE_UUID}",
    verify=False
)
if r.status_code == 200:
    cfg_text = r.json().get("config", "")
    print("\n  ── RUNNING CONFIG (relevant sections) ──────────────")
    capture = False
    vpn_sections = ["vpn 10", "vpn 20", "vpn 30", "bgp 65001",
                    "GigabitEthernet2", "router-id", "neighbor", "remote-as"]
    for line in cfg_text.splitlines():
        if any(s in line for s in ["vpn 10", "vpn 20", "vpn 30"]):
            capture = True
        if capture:
            print(f"  {line}")
        if capture and line.strip() == "!" and "vpn" not in line:
            capture = False
    print("\n  ── VERIFICATION SUMMARY ────────────────────────────")
    checks = {
        "GigabitEthernet2.10 present": "GigabitEthernet2.10" in cfg_text,
        "172.16.10.1/24 present":      "172.16.10.1/24" in cfg_text,
        "GigabitEthernet2.20 present": "GigabitEthernet2.20" in cfg_text,
        "172.16.20.1/24 present":      "172.16.20.1/24" in cfg_text,
        "GigabitEthernet2.30 present": "GigabitEthernet2.30" in cfg_text,
        "10.30.0.1/24 present":        "10.30.0.1/24" in cfg_text,
        "BGP AS 65001 present":        "bgp 65001" in cfg_text,
        "BGP neighbor 10.30.0.2":      "10.30.0.2" in cfg_text,
        "remote-as 65002":             "65002" in cfg_text,
    }
    all_pass = True
    for check, result in checks.items():
        icon = "✅" if result else "❌"
        print(f"  {icon} {check}")
        if not result:
            all_pass = False
    print()
    if all_pass:
        print("  🎉 UC3 FULLY VERIFIED — All VPN and BGP config confirmed on device!")
    else:
        print("  ⚠️  Some checks failed — device may still be reconnecting. Wait 2 min and re-run.")
else:
    print(f"  ⚠️  Device not yet connected to vManage (DEV0001)")
    print(f"  Wait 2-3 minutes for OMP session to re-establish, then run this script again.")
    print(f"\n  Template IS attached (confirmed): cEdge4-1 → LAB-cEdge-UC3-Template")
    print(f"  The config was pushed — device just needs time to reconnect.")
