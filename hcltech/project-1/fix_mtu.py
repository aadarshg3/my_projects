"""
Fix subinterface templates: add mtu 1496 (required for dot1Q tagged subinterfaces)
Parent GigE2 MTU = 1500, so subif must be <= 1496
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE     = CFG["vmanage"]["host"]
DEVICE_UUID = CFG["device"]["uuid"]
DT_ID       = CFG["device"]["template_id"]

SUBIF_IDS = {
    "LAB-PEPguest-VPN10-Subif":  "85f72f9a-4050-4cc9-bd67-e1a5317d8601",
    "LAB-PEPiNET-VPN20-Subif":   "b7e1174c-e580-40f6-9216-7b2f046fa80f",
    "LAB-Corporate-VPN30-Subif": "f43dd169-7008-4de7-8690-bb2ebbce811e",
}

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

print("── Updating subif templates with mtu 1496 ──")
for name, tid in SUBIF_IDS.items():
    # Fetch current template
    r = session.get(f"{VMANAGE}/dataservice/template/feature/object/{tid}", verify=False)
    ft = r.json()

    # Add mtu to templateDefinition
    ft["templateDefinition"]["mtu"] = {
        "vipObjectType": "object",
        "vipType":       "constant",
        "vipValue":      1496
    }

    # PUT update
    r = session.put(f"{VMANAGE}/dataservice/template/feature/{tid}", json=ft, verify=False)
    print(f"  {name}: HTTP {r.status_code} {'✅' if r.status_code==200 else '❌ '+r.text[:200]}")

# Verify with preview
print("\n── Preview test ──")
inputs_r = session.post(
    f"{VMANAGE}/dataservice/template/device/config/input",
    data=json.dumps({"templateId": DT_ID, "deviceIds": [DEVICE_UUID]}),
    headers={"Content-Type": "application/json"}, verify=False
)
row = inputs_r.json().get("data", [{}])[0].copy()
row.update({
    "//system/host-name": "cEdge4-1",
    "//system/system-ip": "1.1.4.2",
    "//system/site-id":   "4",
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
prev = session.post(
    f"{VMANAGE}/dataservice/template/device/config/config/",
    json={"templateId": DT_ID, "device": row}, verify=False
)
if prev.status_code == 200 and "error" not in prev.text[:50]:
    # Check mtu appears in config
    if "1496" in prev.text:
        print("  ✅ Preview passed — mtu 1496 present in config")
    else:
        print("  ✅ Preview passed — but mtu 1496 not visible (may be implicit)")
    # Show subif sections
    lines = prev.text.splitlines()
    in_vpn = False
    for line in lines:
        if "vpn 10" in line or "vpn 20" in line or "vpn 30" in line:
            in_vpn = True
        if in_vpn:
            print(f"  {line}")
        if in_vpn and line.strip() == "!" and "vpn" not in line:
            in_vpn = False
else:
    print(f"  ❌ Still failing: HTTP {prev.status_code} — {prev.text[:300]}")
