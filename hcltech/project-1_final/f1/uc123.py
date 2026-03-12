"""
Fixes UC12-LAB-Device-Template:
- Deletes old (wrong CSR1000v) template
- Creates new one based on C8000V template with SIG attached
"""
import requests, json, urllib3
urllib3.disable_warnings()

VMANAGE = "https://172.17.152.161"
USER    = "admin"
PASS    = "Cisco@123"

OLD_DEVICE_TMPL_ID = "1c75dc23-e92f-4eb9-8cf6-b23773d2fcaf"  # wrong CSR1000v
SIG_ID   = "0661e0ac-2422-4525-8a7c-1a53af690d7e"
CRED_ID  = "bd77c916-e510-4f01-9f16-177aa6a53ef1"

# C8000V base template VPN0 = 3f5581ad (SDBranch C8000V)
C8000V_VPN0_ID    = "3f5581ad-59a6-4911-8a8d-ccba446226c9"
C8000V_VPN0_INTF  = "8900b394-60ae-4099-abcf-eba5ebdae444"
C8000V_VPN512_ID  = "8da1ba60-d366-4b0f-ac10-1d35c423cff8"
C8000V_VPN512_INTF= "b2b7ca54-feac-4321-a9f0-41d7193a72d6"

session = requests.Session()
session.post(f"{VMANAGE}/j_security_check",
             data={"j_username": USER, "j_password": PASS}, verify=False)
tok = session.get(f"{VMANAGE}/dataservice/client/token", verify=False)
if tok.status_code == 200 and tok.text.strip():
    session.headers.update({"X-XSRF-TOKEN": tok.text.strip()})
session.headers.update({"Content-Type": "application/json"})
print("✅ Logged in")

# Delete old template
r = session.delete(f"{VMANAGE}/dataservice/template/device/{OLD_DEVICE_TMPL_ID}", verify=False)
if r.status_code == 200:
    print(f"✅ Deleted old CSR1000v template")
else:
    print(f"⚠️  Delete: {r.status_code} — {r.text[:200]}")

# Build new C8000V device template with SIG under VPN0
general_templates = [
    {"templateId": "98986344-8868-4158-9d7d-9e878fe505f3", "templateType": "cedge_aaa"},
    {"templateId": "84adb7ab-dd5f-41d9-b7fe-182ce576745f", "templateType": "cisco_bfd"},
    {"templateId": "10159b0f-2cda-44a5-9e1d-387464ad47ef", "templateType": "cisco_omp"},
    {"templateId": "bb95bf5f-995e-47b3-a0f4-0ff43332c867", "templateType": "cisco_security"},
    {"templateId": "309bc7e4-2751-463f-a1c3-4691134e3ba2", "templateType": "cisco_system",
     "subTemplates": [{"templateId": "436019d0-0e5b-43be-b8c5-c0d76efb8af7", "templateType": "cisco_logging"}]},
    # VPN0 with SIG attached
    {"templateId": C8000V_VPN0_ID, "templateType": "cisco_vpn",
     "subTemplates": [
         {"templateId": C8000V_VPN0_INTF, "templateType": "cisco_vpn_interface"},
         {"templateId": SIG_ID,           "templateType": "cisco_secure_internet_gateway"}
     ]},
    # VPN512
    {"templateId": C8000V_VPN512_ID, "templateType": "cisco_vpn",
     "subTemplates": [{"templateId": C8000V_VPN512_INTF, "templateType": "cisco_vpn_interface"}]},
    {"templateId": "94dcdc0a-0fd2-4319-9cbe-900681cd9b21", "templateType": "cedge_global"},
    # SIG credentials at device level
    {"templateId": CRED_ID, "templateType": "cisco_sig_credentials"},
]

new_tmpl = {
    "templateName":        "UC12-LAB-Device-Template",
    "templateDescription": "UC1/UC2 Lab - SIG Tracker + GRE (C8000V)",
    "deviceType":          "vedge-C8000V",
    "factoryDefault":      False,
    "configType":          "template",
    "policyId":            "",
    "featureTemplateUidRange": [],
    "connectionPreference": True,
    "connectionPreferenceRequired": True,
    "generalTemplates":    general_templates
}

r = session.post(f"{VMANAGE}/dataservice/template/device/feature",
                 data=json.dumps(new_tmpl), verify=False)
if r.status_code == 200:
    new_id = r.json().get("templateId","")
    print(f"✅ Created new C8000V device template: {new_id}")
    print(f"\n{'='*55}")
    print(f" UPDATE YOUR EXCEL uc1_ids and uc2_ids:")
    print(f"{'='*55}")
    print(f" DEVICE_TEMPLATE_ID = {new_id}")
    print(f" DEVICE_UUID        = C8K-73E89110-801D-B49D-4F23-083A45D53F18")
    print(f" SIG_TEMPLATE_ID    = {SIG_ID}")
    print(f" CISCO_SIG_CRED     = {CRED_ID}")
    print(f"{'='*55}")
else:
    print(f"❌ Create failed: {r.status_code} — {r.text[:400]}")
