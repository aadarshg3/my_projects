"""
Fix subinterface templates for CSR1000v (IOS-XE):
- DELETE old templates with invalid vlan-id field
- RECREATE with correct dot1Q encapsulation field
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE = CFG["vmanage"]["host"]

# Old subif template IDs to delete
OLD_IDS = {
    "LAB-PEPguest-VPN10-Subif":  "6901a136-c722-4f84-b027-73a2b77b248e",
    "LAB-PEPiNET-VPN20-Subif":   "7925b290-bbce-4e3b-9b9e-243f94861023",
    "LAB-Corporate-VPN30-Subif": "171bac18-c690-4a1a-88e4-8f750377e501",
}

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

# ── Step 1: Check what field vManage uses for dot1Q on CSR1000v ──────────────
# Fetch the VPN interface schema for CSR1000v to find correct encap field
print("── Fetching cisco_vpn_interface schema for CSR1000v ──")
r = session.get(
    f"{VMANAGE}/dataservice/template/feature/types/definition/cisco_vpn_interface/15.0.0",
    verify=False
)
schema = r.json()
# Find encap-related fields
fields = schema.get("fields", [])
encap_fields = [f for f in fields if any(x in f.get("key","").lower()
                for x in ["vlan","encap","dot1","trunk","subint"])]
print(f"Encap-related fields found: {len(encap_fields)}")
for f in encap_fields:
    print(f"  key={f.get('key')!r}  dataPath={f.get('dataPath')}  type={f.get('dataType',{}).get('type')}")

if not encap_fields:
    print("  No encap fields in schema — checking all field keys:")
    for f in fields[:30]:
        print(f"  key={f.get('key')!r}  dataPath={f.get('dataPath')}")

# ── Step 2: Delete old subif templates ───────────────────────────────────────
print("\n── Deleting old subif templates (have invalid vlan-id) ──")
for name, tid in OLD_IDS.items():
    r = session.delete(f"{VMANAGE}/dataservice/template/feature/{tid}", verify=False)
    print(f"  DELETE {name}: HTTP {r.status_code} {'✅' if r.status_code == 200 else '❌ ' + r.text[:100]}")

# ── Step 3: Recreate WITHOUT vlan-id ─────────────────────────────────────────
print("\n── Recreating subif templates (IOS-XE compatible) ──")

def make_subif(name, desc, if_varname, if_default, ip_varname, ip_default):
    """
    IOS-XE subinterface template — NO vlan-id field.
    On CSR1000v the sub-interface number IS the dot1Q VLAN.
    GigabitEthernet2.10 → vManage pushes 'encapsulation dot1Q 10' automatically.
    """
    return {
        "templateName":        name,
        "templateDescription": desc,
        "templateType":        "cisco_vpn_interface",
        "templateMinVersion":  "15.0.0",
        "factoryDefault":      False,
        "deviceType":          ["vedge-CSR-1000v"],
        "configType":          "template",
        "templateDefinition": {
            "if-name": {
                "vipObjectType":   "object",
                "vipType":         "variableName",
                "vipVariableName": if_varname,
                "vipValue":        if_default
            },
            "description": {
                "vipObjectType": "object",
                "vipType":       "constant",
                "vipValue":      desc
            },
            "ip": {
                "address": {
                    "vipObjectType":   "object",
                    "vipType":         "variableName",
                    "vipVariableName": ip_varname,
                    "vipValue":        ip_default
                }
            },
            "shutdown": {
                "vipObjectType": "object",
                "vipType":       "constant",
                "vipValue":      "false"
            }
        }
    }

new_ids = {}
templates = [
    ("LAB-PEPguest-VPN10-Subif",  "PEPguest Subinterface GigE2.10",
     "vpn_if_name", "GigabitEthernet2.10", "vpn_if_ipv4_address", "172.16.10.1/24"),
    ("LAB-PEPiNET-VPN20-Subif",   "PEPiNET Subinterface GigE2.20",
     "vpn_if_name", "GigabitEthernet2.20", "vpn_if_ipv4_address", "172.16.20.1/24"),
    ("LAB-Corporate-VPN30-Subif", "Corporate Subinterface GigE2.30",
     "vpn_if_name", "GigabitEthernet2.30", "vpn_if_ipv4_address", "10.30.0.1/24"),
]

for args in templates:
    payload = make_subif(*args)
    r = session.post(f"{VMANAGE}/dataservice/template/feature", json=payload, verify=False)
    if r.status_code in (200, 201):
        tid = r.json()["templateId"]
        new_ids[args[0]] = tid
        print(f"  ✅ Created: {args[0]} → {tid}")
    else:
        print(f"  ❌ Failed: {args[0]}: {r.text[:200]}")

print("\n── New IDs ──")
for name, tid in new_ids.items():
    print(f"  {name}: {tid}")

print("\n⚠️  Next: run fix_devtemplate.py to update device template with new subif IDs")
print("       OR re-run uc3_builder.py (it will detect existing templates and skip)")
