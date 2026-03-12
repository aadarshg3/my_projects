"""
Full actionConfig dump + template variable validation
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE     = CFG["vmanage"]["host"]
TEMPLATE_ID = CFG["device"]["template_id"]
DEVICE_UUID = CFG["device"]["uuid"]
ACTION_ID   = "push_feature_template_configuration-4505e5de-40ce-4bb6-9af1-c32e39325651"

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

# 1. Full actionConfig
r = session.get(f"{VMANAGE}/dataservice/device/action/status/{ACTION_ID}", verify=False)
data = r.json()
for item in data.get("data", []):
    ac = item.get("actionConfig", "")
    print("=== FULL actionConfig ===")
    try:
        parsed = json.loads(ac)
        for k, v in sorted(parsed.items()):
            print(f"  {k!r:70s} = {v!r}")
    except:
        print(ac)

# 2. Try config preview with exact same payload to get real error
print("\n=== CONFIG PREVIEW TEST (exact payload) ===")
inputs_r = session.post(
    f"{VMANAGE}/dataservice/template/device/config/input",
    data=json.dumps({"templateId": TEMPLATE_ID, "deviceIds": [DEVICE_UUID]}),
    headers={"Content-Type": "application/json"},
    verify=False
)
inputs = inputs_r.json().get("data", [{}])[0]

# Fill all variables
mapping = {
    "//system/host-name":   "cEdge4-1",
    "//system/system-ip":   "1.1.4.2",
    "//system/site-id":     "4",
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
}
for k, v in mapping.items():
    inputs[k] = v
inputs["csv-status"] = "completed"

prev = session.post(
    f"{VMANAGE}/dataservice/template/device/config/config/",
    json={"templateId": TEMPLATE_ID, "device": inputs},
    verify=False
)
print(f"HTTP {prev.status_code}")
print(prev.text[:3000])
