"""Check status of last deploy task + running config"""
import requests, urllib3, json, yaml, getpass, time
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE   = CFG["vmanage"]["host"]
ACTION_ID = "push_feature_template_configuration-33ac527a-628c-428f-881c-799828e5708a"

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

# Task status
r = session.get(f"{VMANAGE}/dataservice/device/action/status/{ACTION_ID}", verify=False)
data = r.json()
summary = data.get("summary", {})
print(f"=== TASK STATUS ===")
print(f"  Status  : {summary.get('status')}")
print(f"  Success : {summary.get('count',{}).get('Success', 0)}")
print(f"  Failure : {summary.get('count',{}).get('Failure', 0)}")

for item in data.get("data", []):
    print(f"\n  Device  : {item.get('host-name')} / {item.get('system-ip')}")
    print(f"  Result  : {item.get('status')}")
    print(f"  Current : {item.get('currentActivity','')[:200]}")
    for a in item.get("activity", [])[-5:]:   # last 5 activity lines
        print(f"    {a}")

# Template attachment check
print(f"\n=== TEMPLATE ATTACHMENT ===")
r = session.get(f"{VMANAGE}/dataservice/template/device/config/attached/"
                f"34b13e69-ac5b-4c63-991c-228aad43a5e8", verify=False)
if r.status_code == 200:
    devices = r.json().get("data", [])
    print(f"  Devices attached to LAB-cEdge-UC3-Template: {len(devices)}")
    for d in devices:
        print(f"    {d.get('host-name')} / {d.get('system-ip')} — {d.get('configStatusMessage','')}")
else:
    print(f"  HTTP {r.status_code}: {r.text[:200]}")

# Running config snippet
print(f"\n=== RUNNING CONFIG (VPN sections) ===")
r = session.get(f"{VMANAGE}/dataservice/template/config/running/"
                f"CSR-EE080916-143D-F993-35EF-94F0ADD2BA52", verify=False)
if r.status_code == 200:
    cfg = r.json().get("config", "")
    # Print VPN 10/20/30 sections
    in_section = False
    for line in cfg.splitlines():
        if any(x in line for x in ["vpn 10","vpn 20","vpn 30","GigabitEthernet2","bgp 65001"]):
            in_section = True
        if in_section:
            print(f"  {line}")
        if in_section and line.strip() == "!" :
            in_section = False
else:
    print(f"  HTTP {r.status_code}: {r.text[:200]}")
