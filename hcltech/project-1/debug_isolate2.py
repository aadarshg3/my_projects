"""
Level 2 isolation — narrow down exactly which template in PEPguest causes failure
"""
import requests, urllib3, json, yaml, getpass
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

with open("config_updated.yaml") as f:
    CFG = yaml.safe_load(f)

VMANAGE     = CFG["vmanage"]["host"]
DEVICE_UUID = CFG["device"]["uuid"]

session = requests.Session()
pw = getpass.getpass("Password: ")
r = session.post(f"{VMANAGE}/j_security_check",
    data={"j_username": "admin", "j_password": pw}, verify=False)
t = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
session.headers["X-XSRF-TOKEN"] = t.text
print("✅ Logged in\n")

BASE_VARS = {
    "//system/host-name": "cEdge4-1",
    "//system/system-ip": "1.1.4.2",
    "//system/site-id":   "4",
    "csv-status":         "completed",
    "csv-deviceId":       DEVICE_UUID,
    "csv-deviceIP":       "1.1.4.2",
    "csv-host-name":      "cEdge4-1",
    "/10/vpn_if_name/interface/if-name":    "GigabitEthernet2.10",
    "/10/vpn_if_name/interface/ip/address": "172.16.10.1/24",
}

BASE_TEMPLATES = [
    {"templateId": "84f6a1dc-3be3-4e60-8ecc-a14962c6bce7", "templateType": "cisco_system"},
    {"templateId": "547890dd-fb30-470c-9e3a-150233579f02", "templateType": "cisco_bfd"},
    {"templateId": "5de5b867-f254-430e-afb6-3b31cc130d5d", "templateType": "cisco_omp"},
    {"templateId": "13d00491-f63f-4d55-8018-c88967cb9515", "templateType": "cedge_aaa"},
    {"templateId": "a27c481d-22c6-4025-b430-afc92d2acc27", "templateType": "cedge_global"},
    {"templateId": "3b99bccf-48e8-4d77-800e-393f930d1064", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "6375cfc8-0e84-4abf-b6ac-2a66f1333a22",
                       "templateType": "cisco_vpn_interface"}]},
    {"templateId": "0ed03a91-4a7e-45cd-96df-39f0319b3a3c", "templateType": "cisco_vpn"},
]

counter = [0]
def test_preview(label, general_templates, variables):
    counter[0] += 1
    name = f"LAB-ISO2-{counter[0]:02d}-{label}"[:64]
    payload = {
        "templateName":            name,
        "templateDescription":     f"Isolation test {label}",
        "deviceType":              "vedge-CSR-1000v",
        "configType":              "template",
        "factoryDefault":          False,
        "policyId":                "",
        "featureTemplateUidRange": [],
        "generalTemplates":        general_templates,
    }
    cr = session.post(f"{VMANAGE}/dataservice/template/device/feature",
                      json=payload, verify=False)
    if cr.status_code not in (200, 201):
        print(f"[{label}] ❌ Create failed: {cr.text[:200]}")
        return False
    tid = cr.json()["templateId"]

    prev = session.post(
        f"{VMANAGE}/dataservice/template/device/config/config/",
        json={"templateId": tid, "device": variables}, verify=False
    )
    ok = prev.status_code == 200 and "error" not in prev.text[:50]
    snippet = prev.text[:150].replace("\n", " ")
    print(f"[{label}] HTTP {prev.status_code} → {'✅ OK' if ok else '❌ FAIL'} — {snippet}")

    session.delete(f"{VMANAGE}/dataservice/template/device/{tid}", verify=False)
    return ok

# T2a: VPN10 only (no subif)
print("── T2a: Base + VPN10 (no subif) ──")
test_preview("T2a-vpn10-only", BASE_TEMPLATES + [
    {"templateId": "fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec", "templateType": "cisco_vpn"},
], BASE_VARS)

# T2b: VPN10 + subif
print("\n── T2b: Base + VPN10 + Subif ──")
test_preview("T2b-vpn10-subif", BASE_TEMPLATES + [
    {"templateId": "fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "6901a136-c722-4f84-b027-73a2b77b248e",
                       "templateType": "cisco_vpn_interface"}]},
], BASE_VARS)

# T2c: Try with vpn_vlan_id variable also set
print("\n── T2c: Base + VPN10 + Subif + vlan_id var ──")
test_preview("T2c-vpn10-vlanvar", BASE_TEMPLATES + [
    {"templateId": "fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "6901a136-c722-4f84-b027-73a2b77b248e",
                       "templateType": "cisco_vpn_interface"}]},
], {**BASE_VARS,
    "/10/vpn_vlan_id/interface/vlan-id": "10",
    "/10/vpn_if_name/interface/vlan-id": "10"})

# T2d: Fetch VPN10 definition and check vpn-id
print("\n── VPN10 template definition ──")
r = session.get(f"{VMANAGE}/dataservice/template/feature/object/fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec",
                verify=False)
vpn10 = r.json()
print(f"  Name: {vpn10.get('templateName')}")
print(f"  Definition: {json.dumps(vpn10.get('templateDefinition', {}), indent=2)[:1000]}")

print("\n✅ Level 2 isolation complete")
