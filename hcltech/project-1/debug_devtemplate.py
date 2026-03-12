"""
Dump full device template JSON + test attach with verbose error
"""
import requests, urllib3, json, yaml, getpass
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

# 1. Full device template
r = session.get(f"{VMANAGE}/dataservice/template/device/object/{TEMPLATE_ID}", verify=False)
dt = r.json()

print("=== DEVICE TEMPLATE FULL JSON ===")
print(json.dumps(dt, indent=2))

# 2. Try preview with ALL variables filled including vlan_id
print("\n\n=== PREVIEW WITH VLAN VARS ADDED ===")
inputs_r = session.post(
    f"{VMANAGE}/dataservice/template/device/config/input",
    data=json.dumps({"templateId": TEMPLATE_ID, "deviceIds": [DEVICE_UUID]}),
    headers={"Content-Type": "application/json"}, verify=False
)
row = inputs_r.json().get("data", [{}])[0].copy()

# Fill every known variable
extras = {
    "//system/host-name":   "cEdge4-1",
    "//system/system-ip":   "1.1.4.2",
    "//system/site-id":     "4",
    "/10/vpn_if_name/interface/if-name":    "GigabitEthernet2.10",
    "/10/vpn_if_name/interface/ip/address": "172.16.10.1/24",
    "/10/vpn_vlan_id/interface/vlan-id":    "10",
    "/20/vpn_if_name/interface/if-name":    "GigabitEthernet2.20",
    "/20/vpn_if_name/interface/ip/address": "172.16.20.1/24",
    "/20/vpn_vlan_id/interface/vlan-id":    "20",
    "/30/vpn_if_name/interface/if-name":    "GigabitEthernet2.30",
    "/30/vpn_if_name/interface/ip/address": "10.30.0.1/24",
    "/30/vpn_vlan_id/interface/vlan-id":    "30",
    "/30//router/bgp/as-num":               "65001",
    "/30//router/bgp/router-id":            "10.30.0.1",
    "/30//router/bgp/neighbor/bgp_neighbor_address/address":   "10.30.0.2",
    "/30//router/bgp/neighbor/bgp_neighbor_address/remote-as": "65002",
}
for k, v in extras.items():
    row[k] = v
row["csv-status"] = "completed"

print("Variables being sent:")
for k, v in sorted(row.items()):
    print(f"  {k!r:70s} = {v!r}")

prev = session.post(
    f"{VMANAGE}/dataservice/template/device/config/config/",
    json={"templateId": TEMPLATE_ID, "device": row}, verify=False
)
print(f"\nHTTP {prev.status_code}")
print(prev.text[:5000])
