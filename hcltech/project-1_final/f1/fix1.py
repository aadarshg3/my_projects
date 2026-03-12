"""
Fix: Delete and recreate SIG + SIG-Cred with correct deviceType vedge-C8000V
Then rebuild device template
"""
import requests, json, urllib3
urllib3.disable_warnings()

VMANAGE = "https://172.17.152.161"
USER = "admin"; PASS = "Cisco@123"

OLD_SIG_ID    = "0661e0ac-2422-4525-8a7c-1a53af690d7e"
OLD_CRED_ID   = "bd77c916-e510-4f01-9f16-177aa6a53ef1"
OLD_DEV_ID    = "a2177764-42ce-431a-9bdd-6c7c8c2c5541"
DEVICE_UUID   = "C8K-73E89110-801D-B49D-4F23-083A45D53F18"

C8000V_VPN0_ID     = "3f5581ad-59a6-4911-8a8d-ccba446226c9"
C8000V_VPN0_INTF   = "8900b394-60ae-4099-abcf-eba5ebdae444"
C8000V_VPN512_ID   = "8da1ba60-d366-4b0f-ac10-1d35c423cff8"
C8000V_VPN512_INTF = "b2b7ca54-feac-4321-a9f0-41d7193a72d6"

session = requests.Session()
session.post(f"{VMANAGE}/j_security_check",
             data={"j_username": USER, "j_password": PASS}, verify=False)
tok = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
if tok.status_code == 200 and tok.text.strip():
    session.headers.update({"X-XSRF-TOKEN": tok.text.strip()})
session.headers.update({"Content-Type": "application/json"})
print("✅ Logged in")

def delete(path, label):
    r = session.delete(f"{VMANAGE}{path}", verify=False)
    if r.status_code == 200:
        print(f"✅ Deleted {label}")
    else:
        print(f"⚠️  Delete {label}: {r.status_code} {r.text[:100]}")

def post_feature(payload, label):
    r = session.post(f"{VMANAGE}/dataservice/template/feature",
                     data=json.dumps(payload), verify=False)
    if r.status_code == 200:
        tid = r.json().get("templateId","")
        print(f"✅ Created {label}: {tid}")
        return tid
    print(f"❌ {label}: {r.status_code} {r.text[:300]}")
    return None

def post_device(payload, label):
    r = session.post(f"{VMANAGE}/dataservice/template/device/feature",
                     data=json.dumps(payload), verify=False)
    if r.status_code == 200:
        tid = r.json().get("templateId","")
        print(f"✅ Created device template {label}: {tid}")
        return tid
    print(f"❌ {label}: {r.status_code} {r.text[:400]}")
    return None

# ── Step 1: Delete old templates ──────────────────────────────────────────────
delete(f"/dataservice/template/device/{OLD_DEV_ID}",     "old device template")
delete(f"/dataservice/template/feature/{OLD_SIG_ID}",    "old SIG template")
delete(f"/dataservice/template/feature/{OLD_CRED_ID}",   "old SIG-Cred template")

# ── Step 2: Create SIG with correct deviceType ────────────────────────────────
sig_id = post_feature({
    "templateName": "UC12-LAB-SIG",
    "templateDescription": "UC1/UC2 Lab Zscaler SIG with tracker",
    "templateType": "cisco_secure_internet_gateway",
    "deviceType": ["vedge-C8000V"],          # ← FIXED
    "templateMinVersion": "15.0.0",
    "factoryDefault": False,
    "templateDefinition": {
        "sig-provider": {
            "vipObjectType": "object", "vipType": "constant",
            "vipValue": "zscaler", "vipVariableName": "sig_provider"
        },
        "tracker": {
            "vipObjectType": "list", "vipType": "constant",
            "vipValue": [{
                "name":       {"vipObjectType":"object","vipType":"constant","vipValue":"SIG_TRACKER","vipVariableName":"tracker_name"},
                "endpoint-ip":{"vipObjectType":"object","vipType":"variableName","vipValue":"","vipVariableName":"tracker_src_ip"},
                "interval":   {"vipObjectType":"object","vipType":"constant","vipValue":20,"vipVariableName":"tracker_interval"},
                "multiplier": {"vipObjectType":"object","vipType":"constant","vipValue":3,"vipVariableName":"tracker_multiplier"},
                "threshold":  {"vipObjectType":"object","vipType":"constant","vipValue":300,"vipVariableName":"tracker_threshold"}
            }]
        }
    }
}, "UC12-LAB-SIG")

# ── Step 3: Create SIG-Cred with correct deviceType ───────────────────────────
cred_id = post_feature({
    "templateName": "UC12-LAB-SIG-Cred",
    "templateDescription": "UC1/UC2 Lab SIG Credentials",
    "templateType": "cisco_sig_credentials",
    "deviceType": ["vedge-C8000V"],          # ← FIXED
    "templateMinVersion": "15.0.0",
    "factoryDefault": False,
    "templateDefinition": {
        "zscaler-organization":     {"vipObjectType":"object","vipType":"constant","vipValue":"LAB-ORG","vipVariableName":"zscaler_org"},
        "zscaler-partner-base-uri": {"vipObjectType":"object","vipType":"constant","vipValue":"connector.zscaler.com","vipVariableName":"zscaler_partner_uri"},
        "zscaler-username":         {"vipObjectType":"object","vipType":"constant","vipValue":"lab@lab.com","vipVariableName":"zscaler_username"},
        "zscaler-password":         {"vipObjectType":"object","vipType":"constant","vipValue":"LabPassword123!","vipVariableName":"zscaler_password"},
        "zscaler-cloud-name":       {"vipObjectType":"object","vipType":"constant","vipValue":1,"vipVariableName":"zscaler_cloud"},
        "zscaler-partner-key":      {"vipObjectType":"object","vipType":"constant","vipValue":"LAB-PARTNER-KEY","vipVariableName":"zscaler_partner_key"}
    }
}, "UC12-LAB-SIG-Cred")

if not sig_id or not cred_id:
    print("\n❌ Feature template creation failed. Stopping.")
    exit(1)

# ── Step 4: Create device template ───────────────────────────────────────────
dev_id = post_device({
    "templateName":        "UC12-LAB-Device-Template",
    "templateDescription": "UC1/UC2 Lab - SIG Tracker + GRE (C8000V)",
    "deviceType":          "vedge-C8000V",
    "factoryDefault":      False,
    "configType":          "template",
    "policyId":            "",
    "featureTemplateUidRange": [],
    "connectionPreference": True,
    "connectionPreferenceRequired": True,
    "generalTemplates": [
        {"templateId": "98986344-8868-4158-9d7d-9e878fe505f3", "templateType": "cedge_aaa"},
        {"templateId": "84adb7ab-dd5f-41d9-b7fe-182ce576745f", "templateType": "cisco_bfd"},
        {"templateId": "10159b0f-2cda-44a5-9e1d-387464ad47ef", "templateType": "cisco_omp"},
        {"templateId": "bb95bf5f-995e-47b3-a0f4-0ff43332c867", "templateType": "cisco_security"},
        {"templateId": "309bc7e4-2751-463f-a1c3-4691134e3ba2", "templateType": "cisco_system",
         "subTemplates": [{"templateId": "436019d0-0e5b-43be-b8c5-c0d76efb8af7", "templateType": "cisco_logging"}]},
        {"templateId": C8000V_VPN0_ID, "templateType": "cisco_vpn",
         "subTemplates": [
             {"templateId": C8000V_VPN0_INTF, "templateType": "cisco_vpn_interface"},
             {"templateId": sig_id,            "templateType": "cisco_secure_internet_gateway"}
         ]},
        {"templateId": C8000V_VPN512_ID, "templateType": "cisco_vpn",
         "subTemplates": [{"templateId": C8000V_VPN512_INTF, "templateType": "cisco_vpn_interface"}]},
        {"templateId": "94dcdc0a-0fd2-4319-9cbe-900681cd9b21", "templateType": "cedge_global"},
        {"templateId": cred_id, "templateType": "cisco_sig_credentials"},
    ]
}, "UC12-LAB-Device-Template")

if not dev_id:
    exit(1)

# ── Step 5: Test get_inputs ───────────────────────────────────────────────────
print("\nTesting get_inputs...")
r = session.post(f"{VMANAGE}/dataservice/template/device/config/input",
    data=json.dumps({
        "templateId": dev_id,
        "deviceIds": [DEVICE_UUID],
        "isEdited": "false",
        "isMasterEdited": "false"
    }), verify=False)

if r.status_code == 200:
    data = r.json().get("data", [])
    print(f"✅ get_inputs SUCCESS! Variables: {list(data[0].keys()) if data else 'none'}")
else:
    print(f"❌ get_inputs still failing: {r.text[:300]}")

print(f"""
{'='*55}
 UPDATE YOUR EXCEL uc1_ids and uc2_ids:
{'='*55}
 DEVICE_TEMPLATE_ID = {dev_id}
 DEVICE_UUID        = {DEVICE_UUID}
 SIG_TEMPLATE_ID    = {sig_id}
 CISCO_SIG_CRED     = {cred_id}
{'='*55}
""")
