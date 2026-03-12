"""
Binary isolation — test preview with progressively more templates
to find exactly which one causes MTEMP0013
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
}
ALL_VARS = {
    **BASE_VARS,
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

# Base templates (always required)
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

def test_preview(label, general_templates, variables):
    # Create a temporary device template
    payload = {
        "templateName":        f"LAB-TEST-ISOLATE-{label}",
        "templateDescription": f"Isolation test {label}",
        "deviceType":          "vedge-CSR-1000v",
        "configType":          "template",
        "factoryDefault":      False,
        "policyId":            "",
        "featureTemplateUidRange": [],
        "generalTemplates":    general_templates,
    }
    cr = session.post(f"{VMANAGE}/dataservice/template/device/feature",
                      json=payload, verify=False)
    if cr.status_code not in (200, 201):
        print(f"[{label}] ❌ Could not create template: {cr.text[:200]}")
        return None

    tid = cr.json()["templateId"]

    # Preview
    prev = session.post(
        f"{VMANAGE}/dataservice/template/device/config/config/",
        json={"templateId": tid, "device": variables}, verify=False
    )
    ok = prev.status_code == 200 and "error" not in prev.text[:50]
    print(f"[{label}] HTTP {prev.status_code} → {'✅ OK' if ok else '❌ FAIL'} — {prev.text[:120]}")

    # Cleanup
    session.delete(f"{VMANAGE}/dataservice/template/device/{tid}", verify=False)
    return ok

print("── Test 1: Base only (no service VPNs) ──")
test_preview("T1-base", BASE_TEMPLATES, BASE_VARS)

print("\n── Test 2: Base + PEPguest VPN10 ──")
test_preview("T2-pepguest", BASE_TEMPLATES + [
    {"templateId": "fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "6901a136-c722-4f84-b027-73a2b77b248e",
                       "templateType": "cisco_vpn_interface"}]}
], ALL_VARS)

print("\n── Test 3: Base + PEPguest + PEPiNET ──")
test_preview("T3-pepinet", BASE_TEMPLATES + [
    {"templateId": "fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "6901a136-c722-4f84-b027-73a2b77b248e",
                       "templateType": "cisco_vpn_interface"}]},
    {"templateId": "14251004-0183-4e85-bce9-cd5bb0aa0294", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "7925b290-bbce-4e3b-9b9e-243f94861023",
                       "templateType": "cisco_vpn_interface"}]},
], ALL_VARS)

print("\n── Test 4: Base + all 3 VPNs (no BGP) ──")
test_preview("T4-novpn", BASE_TEMPLATES + [
    {"templateId": "fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "6901a136-c722-4f84-b027-73a2b77b248e",
                       "templateType": "cisco_vpn_interface"}]},
    {"templateId": "14251004-0183-4e85-bce9-cd5bb0aa0294", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "7925b290-bbce-4e3b-9b9e-243f94861023",
                       "templateType": "cisco_vpn_interface"}]},
    {"templateId": "de982ec3-e53d-48ac-be4d-56ee981c378b", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "171bac18-c690-4a1a-88e4-8f750377e501",
                       "templateType": "cisco_vpn_interface"}]},
], ALL_VARS)

print("\n── Test 5: Base + all 3 VPNs + BGP ──")
test_preview("T5-withbgp", BASE_TEMPLATES + [
    {"templateId": "fa9ae4e2-e5dd-4e6c-9f40-ec20f2fd5bec", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "6901a136-c722-4f84-b027-73a2b77b248e",
                       "templateType": "cisco_vpn_interface"}]},
    {"templateId": "14251004-0183-4e85-bce9-cd5bb0aa0294", "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": "7925b290-bbce-4e3b-9b9e-243f94861023",
                       "templateType": "cisco_vpn_interface"}]},
    {"templateId": "de982ec3-e53d-48ac-be4d-56ee981c378b", "templateType": "cisco_vpn",
     "subTemplates": [
         {"templateId": "171bac18-c690-4a1a-88e4-8f750377e501", "templateType": "cisco_vpn_interface"},
         {"templateId": "a6889396-dd67-4c29-9050-922b24098474", "templateType": "cisco_bgp"},
     ]},
], ALL_VARS)

print("\n✅ Isolation tests complete")
