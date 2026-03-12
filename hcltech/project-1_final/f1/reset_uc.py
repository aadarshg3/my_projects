"""
Resets UC12-LAB-Device-Template back to clean state (no SIG attached).
Run this before running UC1/UC2 if template was already modified.
"""
import requests, json, urllib3
urllib3.disable_warnings()

VMANAGE    = "https://172.17.152.161"
USER       = "admin"; PASS = "Cisco@123"
DEV_ID     = "9e6a7423-30b0-4803-bb2d-b2434ea36ea7"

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

clean_payload = {
    "templateName":        "UC12-LAB-Device-Template",
    "templateDescription": "UC1/UC2 Lab base - clean (no SIG)",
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

r = session.put(f"{VMANAGE}/dataservice/template/device/{DEV_ID}",
                data=json.dumps(clean_payload), verify=False)
if r.status_code == 200:
    print("✅ Template reset to clean state (no SIG). Ready to run UC1.")
else:
    print(f"❌ Reset failed: {r.status_code} {r.text[:300]}")


