"""
Fix v5: Use base C8000V template directly WITHOUT SIG attached.
The UC1/UC2 script logic (uc1_update_template) will attach SIG at runtime — 
same as how UC3 attaches VPN blocks at runtime. This is the correct approach.
"""
import requests, json, urllib3
urllib3.disable_warnings()

VMANAGE    = "https://172.17.152.161"
USER       = "admin"; PASS = "Cisco@123"
DEVICE_UUID = "C8K-73E89110-801D-B49D-4F23-083A45D53F18"

# IDs to clean up
OLD_DEV_ID  = "67b782e2-d7ed-40b1-8536-013e32c0b7c3"
OLD_SIG_ID  = "83afb0b5-ce84-47f1-801e-33dac30d6da3"
OLD_CRED_ID = "1a08b97d-1a4c-4112-800f-40af0f6fb9a9"

# Correct C8000V base template structure (from Default_SDBranch_C8000V_Template_V01)
C8000V_SYSTEM   = "309bc7e4-2751-463f-a1c3-4691134e3ba2"
C8000V_VPN0_ID  = "3f5581ad-59a6-4911-8a8d-ccba446226c9"
C8000V_VPN0_INT = "8900b394-60ae-4099-abcf-eba5ebdae444"
C8000V_VPN1_ID  = "a9a7f228-5be6-4208-9589-29ef3dee1121"
C8000V_VPN1_INT = "3b6d9463-bea6-4861-8e7f-172cb88ed161"
C8000V_VPN512   = "8da1ba60-d366-4b0f-ac10-1d35c423cff8"
C8000V_V512_INT = "b2b7ca54-feac-4321-a9f0-41d7193a72d6"

session = requests.Session()
session.post(f"{VMANAGE}/j_security_check",
             data={"j_username": USER, "j_password": PASS}, verify=False)
tok = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
if tok.status_code == 200 and tok.text.strip():
    session.headers.update({"X-XSRF-TOKEN": tok.text.strip()})
session.headers.update({"Content-Type": "application/json"})
print("✅ Logged in")

# Delete old broken templates
for tid, label in [(OLD_DEV_ID,"device"), (OLD_SIG_ID,"SIG"), (OLD_CRED_ID,"SIG-Cred")]:
    r = session.delete(f"{VMANAGE}/dataservice/template/{'device' if label=='device' else 'feature'}/{tid}", verify=False)
    print(f"{'✅' if r.status_code==200 else '⚠️ '} Deleted {label}: {r.status_code}")

# Create clean base device template (NO SIG pre-attached — script attaches it at runtime)
dev_payload = {
    "templateName":        "UC12-LAB-Device-Template",
    "templateDescription": "UC1/UC2 Lab base template - SIG attached by script at runtime",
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
        {"templateId": C8000V_SYSTEM, "templateType": "cisco_system",
         "subTemplates": [{"templateId": "436019d0-0e5b-43be-b8c5-c0d76efb8af7", "templateType": "cisco_logging"}]},
        {"templateId": C8000V_VPN0_ID, "templateType": "cisco_vpn",
         "subTemplates": [{"templateId": C8000V_VPN0_INT, "templateType": "cisco_vpn_interface"}]},
        {"templateId": C8000V_VPN1_ID, "templateType": "cisco_vpn",
         "subTemplates": [{"templateId": C8000V_VPN1_INT, "templateType": "cisco_vpn_interface"}]},
        {"templateId": C8000V_VPN512, "templateType": "cisco_vpn",
         "subTemplates": [{"templateId": C8000V_V512_INT, "templateType": "cisco_vpn_interface"}]},
        {"templateId": "94dcdc0a-0fd2-4319-9cbe-900681cd9b21", "templateType": "cedge_global"},
    ]
}

r = session.post(f"{VMANAGE}/dataservice/template/device/feature",
                 data=json.dumps(dev_payload), verify=False)
if r.status_code != 200:
    print(f"❌ Device template failed: {r.status_code} {r.text[:300]}")
    exit(1)
dev_id = r.json().get("templateId","")
print(f"✅ Created UC12-LAB-Device-Template: {dev_id}")

# Now create SIG feature template (still needed by script at runtime)
def post_feature(payload, label):
    r = session.post(f"{VMANAGE}/dataservice/template/feature",
                     data=json.dumps(payload), verify=False)
    if r.status_code == 200:
        tid = r.json().get("templateId","")
        print(f"✅ Created {label}: {tid}")
        return tid
    print(f"❌ {label}: {r.status_code} {r.text[:200]}")
    return None

sig_id = post_feature({
    "templateName": "UC12-LAB-SIG",
    "templateDescription": "UC1/UC2 Lab Zscaler SIG",
    "templateType": "cisco_secure_internet_gateway",
    "deviceType": ["vedge-C8000V"],
    "templateMinVersion": "15.0.0",
    "factoryDefault": False,
    "templateDefinition": {
        "sig-provider": {"vipObjectType":"object","vipType":"constant","vipValue":"zscaler","vipVariableName":"sig_provider"},
        "tracker": {
            "vipObjectType":"list","vipType":"constant",
            "vipValue": [{
                "name":        {"vipObjectType":"object","vipType":"constant","vipValue":"SIG_TRACKER","vipVariableName":"tracker_name"},
                "endpoint-ip": {"vipObjectType":"object","vipType":"constant","vipValue":"10.0.0.1","vipVariableName":"tracker_src_ip"},
                "interval":    {"vipObjectType":"object","vipType":"constant","vipValue":20,"vipVariableName":"tracker_interval"},
                "multiplier":  {"vipObjectType":"object","vipType":"constant","vipValue":3,"vipVariableName":"tracker_multiplier"},
                "threshold":   {"vipObjectType":"object","vipType":"constant","vipValue":300,"vipVariableName":"tracker_threshold"}
            }]
        }
    }
}, "UC12-LAB-SIG")

cred_id = post_feature({
    "templateName": "UC12-LAB-SIG-Cred",
    "templateDescription": "UC1/UC2 Lab SIG Credentials",
    "templateType": "cisco_sig_credentials",
    "deviceType": ["vedge-C8000V"],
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

# Test get_inputs on clean base template (without SIG)
print("\nTesting get_inputs on clean base template...")
r = session.post(f"{VMANAGE}/dataservice/template/device/config/input",
    data=json.dumps({"templateId": dev_id, "deviceIds": [DEVICE_UUID],
                     "isEdited":"false","isMasterEdited":"false"}), verify=False)
if r.status_code == 200:
    keys = [k for k in r.json()["data"][0].keys() if not k.startswith("csv-")]
    print(f"✅ get_inputs SUCCESS on base template! Variables: {keys}")
else:
    print(f"❌ Still failing: {r.text[:200]}")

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
