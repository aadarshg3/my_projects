"""
Inspect the device template structure and each feature template definition
to find what's causing MTEMP0013
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE     = CFG["vmanage"]["host"]
TEMPLATE_ID = CFG["device"]["template_id"]

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

# 1. Device template structure
r = session.get(f"{VMANAGE}/dataservice/template/device/object/{TEMPLATE_ID}", verify=False)
dt = r.json()
print("=== DEVICE TEMPLATE generalTemplates ===")
for t in dt.get("generalTemplates", []):
    tid  = t.get("templateId")
    ttype = t.get("templateType")
    subs  = t.get("subTemplates", [])
    print(f"\n  [{ttype}] {tid}")
    for s in subs:
        print(f"    └─ [{s.get('templateType')}] {s.get('templateId')}")

# 2. Try preview with MINIMAL payload (just system vars) to isolate which template fails
print("\n\n=== MINIMAL PREVIEW TEST (system only) ===")
inputs_r = session.post(
    f"{VMANAGE}/dataservice/template/device/config/input",
    data=json.dumps({"templateId": TEMPLATE_ID, "deviceIds": [CFG["device"]["uuid"]]}),
    headers={"Content-Type": "application/json"}, verify=False
)
base = inputs_r.json().get("data", [{}])[0].copy()

# Fill only system vars
base["//system/host-name"] = "cEdge4-1"
base["//system/system-ip"] = "1.1.4.2"
base["//system/site-id"]   = "4"
base["csv-status"]         = "completed"

prev = session.post(
    f"{VMANAGE}/dataservice/template/device/config/config/",
    json={"templateId": TEMPLATE_ID, "device": base}, verify=False
)
print(f"HTTP {prev.status_code} — {prev.text[:200]}")

# 3. Check each feature template for vipType=variableName with no default
print("\n\n=== FEATURE TEMPLATE VARIABLE AUDIT ===")
def audit_template(tid, ttype, depth=0):
    r = session.get(f"{VMANAGE}/dataservice/template/feature/object/{tid}", verify=False)
    if r.status_code != 200:
        print(f"{'  '*depth}❌ Could not fetch {tid}")
        return
    ft = r.json()
    defn = ft.get("templateDefinition", {})
    defn_str = json.dumps(defn)
    # Count variableName occurrences
    var_count = defn_str.count('"vipType":"variableName"')
    ignore_count = defn_str.count('"vipType":"ignore"')
    constant_count = defn_str.count('"vipType":"constant"')
    print(f"{'  '*depth}[{ttype}] {ft.get('templateName','?')}")
    print(f"{'  '*depth}  variableName={var_count}  constant={constant_count}  ignore={ignore_count}")
    # Show variable names
    import re
    vars_found = re.findall(r'"vipVariableName"\s*:\s*"([^"]+)"', defn_str)
    for v in vars_found:
        print(f"{'  '*depth}  📌 vipVariableName: {v}")

for t in dt.get("generalTemplates", []):
    audit_template(t["templateId"], t["templateType"])
    for s in t.get("subTemplates", []):
        audit_template(s["templateId"], s["templateType"], depth=1)
