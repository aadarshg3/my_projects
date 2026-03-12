"""
Fix subif templates for CSR1000v:
1. Update device template to remove old subif IDs (detach them)
2. Delete old subif templates
3. Recreate without vlan-id
4. Update device template with new subif IDs
5. Verify with preview
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE     = CFG["vmanage"]["host"]
DEVICE_UUID = CFG["device"]["uuid"]
DT_ID       = CFG["device"]["template_id"]  # LAB-cEdge-UC3-Template

OLD_SUBIF = {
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

# ── Step 1: Get device template and strip old subif IDs ───────────────────────
print("── Step 1: Remove old subif IDs from device template ──")
r = session.get(f"{VMANAGE}/dataservice/template/device/object/{DT_ID}", verify=False)
dt = r.json()

old_ids = set(OLD_SUBIF.values())
for gt in dt.get("generalTemplates", []):
    subs = gt.get("subTemplates", [])
    new_subs = [s for s in subs if s["templateId"] not in old_ids]
    if len(new_subs) != len(subs):
        print(f"  Removed {len(subs)-len(new_subs)} subif(s) from VPN {gt['templateId'][:8]}...")
        gt["subTemplates"] = new_subs

r = session.put(f"{VMANAGE}/dataservice/template/device/{DT_ID}", json=dt, verify=False)
print(f"  PUT device template: HTTP {r.status_code} {'✅' if r.status_code==200 else '❌ '+r.text[:200]}")

# ── Step 2: Delete old subif templates ───────────────────────────────────────
print("\n── Step 2: Delete old subif templates ──")
for name, tid in OLD_SUBIF.items():
    r = session.delete(f"{VMANAGE}/dataservice/template/feature/{tid}", verify=False)
    print(f"  DELETE {name}: HTTP {r.status_code} {'✅' if r.status_code==200 else '❌ '+r.text[:150]}")

# ── Step 3: Recreate WITHOUT vlan-id (IOS-XE compatible) ─────────────────────
print("\n── Step 3: Recreate subif templates (no vlan-id) ──")

def make_subif(name, desc, if_default, ip_default):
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
                "vipVariableName": "vpn_if_name",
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
                    "vipVariableName": "vpn_if_ipv4_address",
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
    ("LAB-PEPguest-VPN10-Subif",  "PEPguest Subinterface GigE2.10",  "GigabitEthernet2.10", "172.16.10.1/24"),
    ("LAB-PEPiNET-VPN20-Subif",   "PEPiNET Subinterface GigE2.20",   "GigabitEthernet2.20", "172.16.20.1/24"),
    ("LAB-Corporate-VPN30-Subif", "Corporate Subinterface GigE2.30", "GigabitEthernet2.30", "10.30.0.1/24"),
]
for name, desc, if_default, ip_default in templates:
    r = session.post(f"{VMANAGE}/dataservice/template/feature",
                     json=make_subif(name, desc, if_default, ip_default), verify=False)
    if r.status_code in (200, 201):
        tid = r.json()["templateId"]
        new_ids[name] = tid
        print(f"  ✅ {name} → {tid}")
    else:
        print(f"  ❌ {name}: {r.text[:200]}")

# ── Step 4: Re-add new subif IDs to device template ──────────────────────────
print("\n── Step 4: Re-attach new subif IDs to device template ──")
r = session.get(f"{VMANAGE}/dataservice/template/device/object/{DT_ID}", verify=False)
dt = r.json()

# Map VPN template ID → new subif ID
vpn_to_subif = {
    "fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec": new_ids.get("LAB-PEPguest-VPN10-Subif"),
    "14251004-0183-4e85-bce9-cd5bb0aa0294": new_ids.get("LAB-PEPiNET-VPN20-Subif"),
    "de982ec3-e53d-48ac-be4d-56ee981c378b": new_ids.get("LAB-Corporate-VPN30-Subif"),
}
BGP_ID = "a6889396-dd67-4c29-9050-922b24098474"

for gt in dt.get("generalTemplates", []):
    new_subif_id = vpn_to_subif.get(gt["templateId"])
    if new_subif_id:
        subs = gt.get("subTemplates", [])
        # Add subif if not already there
        existing_ids = [s["templateId"] for s in subs]
        if new_subif_id not in existing_ids:
            subs.insert(0, {"templateId": new_subif_id, "templateType": "cisco_vpn_interface"})
            gt["subTemplates"] = subs
            print(f"  ➕ Added {new_subif_id[:8]}... to VPN {gt['templateId'][:8]}...")
        # Ensure BGP stays on corporate VPN
        if gt["templateId"] == "de982ec3-e53d-48ac-be4d-56ee981c378b":
            if BGP_ID not in [s["templateId"] for s in subs]:
                subs.append({"templateId": BGP_ID, "templateType": "cisco_bgp"})
                print(f"  ➕ Re-added BGP to Corporate VPN")

r = session.put(f"{VMANAGE}/dataservice/template/device/{DT_ID}", json=dt, verify=False)
print(f"  PUT device template: HTTP {r.status_code} {'✅' if r.status_code==200 else '❌ '+r.text[:300]}")

# ── Step 5: Verify with preview ──────────────────────────────────────────────
print("\n── Step 5: Preview test ──")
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
    print(f"  ✅ PREVIEW PASSED! Config generated successfully")
    print(prev.text[:800])
else:
    print(f"  ❌ Preview still failing: HTTP {prev.status_code}")
    print(prev.text[:300])

print(f"\n── New subif IDs (update config_updated.yaml) ──")
for name, tid in new_ids.items():
    print(f"  {name}: {tid}")
