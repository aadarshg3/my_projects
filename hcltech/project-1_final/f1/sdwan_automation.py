import requests
import urllib3
import json
import os
import difflib
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from pprint import pprint
from datetime import datetime

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

session = requests.session()

EXCEL_FILE = os.path.join(os.getcwd(), "newvalues.xlsx")


# ============================================================
# SHARED UTILITY
# ============================================================

def read_excel_sheet(sheet_name):
    wb = load_workbook(filename=EXCEL_FILE, data_only=True)
    ws = wb[sheet_name]
    result = {}
    for key, value in ws.iter_rows(min_row=2, max_col=2, values_only=True):
        if key is None or str(key).strip() == "":
            continue
        key = str(key).strip()
        value = str(value).strip() if value is not None else ""
        result[key] = value
    return result


def login(vmanage_host, username, password):
    url = f"{vmanage_host}/j_security_check"
    payload = {"j_username": username, "j_password": password}
    response = session.post(url, data=payload, verify=False)
    if response.status_code != 200 or "html" in response.text.lower():
        raise Exception("Login failed. Check host, username and password.")
    token_url = f"{vmanage_host}/dataservice/client/token"
    token_response = session.get(token_url, verify=False)
    if token_response.status_code == 200:
        session.headers["X-XSRF-TOKEN"] = token_response.text
    else:
        raise Exception("Failed to fetch CSRF token")
    print("Login success & token stored")


def find_vpn0_template(vmanage_host, feature_template_id):
    url = f"{vmanage_host}/dataservice/template/feature/object/{feature_template_id}"
    response = session.get(url, verify=False)
    if response.status_code != 200:
        raise Exception(f"Getting VPN0 feature template failed: {response.text}")
    return response.json()


def update_device_template(vmanage_host, device_template_id, payload):
    url = f"{vmanage_host}/dataservice/template/device/{device_template_id}"
    response = session.put(url, json=payload, verify=False)
    if response.status_code != 200:
        raise Exception(f"Device template update failed: {response.text}")
    print("Device template updated successfully")


def attach_and_deploy(vmanage_host, device_template_id, new_payload):
    url = f"{vmanage_host}/dataservice/template/device/config/attachfeature"
    print("\n======= ATTACH & DEPLOY =======")
    payload = {
        "deviceTemplateList": [
            {
                "templateId": device_template_id,
                "device": new_payload,
                "isEdited": False,
                "isMasterEdited": False,
                "isDraftDisabled": False
            }
        ]
    }
    response = session.post(url, json=payload, verify=False)
    if response.status_code != 200:
        raise Exception(f"Deploy failed: {response.text}")
    print("Device template attach & deploy triggered. Check Task UI.")


def save_config_preview(vmanage_host, device_template_id, input_row, output_file):
    url = f"{vmanage_host}/dataservice/template/device/config/config/"
    response = session.post(url, json={"templateId": device_template_id, "device": input_row}, verify=False)
    with open(output_file, "w") as f:
        f.write(response.text)
    if response.status_code != 200:
        raise Exception(f"Config preview failed: {response.text}")
    print(f"Config saved to {output_file}")


def compare_and_diff():
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    file1 = os.path.join(os.getcwd(), "runningconfig.txt")
    file2 = os.path.join(os.getcwd(), "newconfigtobepushed.txt")
    output_path = os.path.join(os.getcwd(), f"Comparison_report_{timestamp}.xlsx")
    with open(file1, "r") as f1, open(file2, "r") as f2:
        lines1 = f1.readlines()
        lines2 = f2.readlines()
    diffs = list(difflib.Differ().compare(lines1, lines2))
    data = []
    for line in diffs:
        change_type = line[0]
        content = line[2:].strip("\n")
        data.append({"Change Type": change_type, "Content": content})
    df = pd.DataFrame(data)
    writer = pd.ExcelWriter(output_path, engine="openpyxl")
    df.to_excel(writer, sheet_name="File Differences", index=False)
    ws = writer.sheets["File Differences"]
    red_fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
    green_fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
    for row_num, value in enumerate(df["Change Type"], 2):
        if value == "-":
            for cell in ws[row_num]:
                cell.fill = red_fill
        elif value == "+":
            for cell in ws[row_num]:
                cell.fill = green_fill
    writer.close()
    print(f"Comparison report saved to {output_path}")


# ============================================================
# UC1 — Tracker + NAT (SIG template attach, tracker IP only)
# ============================================================

def uc1_update_template(vmanage_host, device_template_id, sig_template_id, sig_global_cred):
    url = f"{vmanage_host}/dataservice/template/device/object/{device_template_id}"
    response = session.get(url, verify=False)
    if response.status_code != 200:
        raise Exception(f"Failed to get device template: {response.text}")
    general_template = response.json()
    for template in general_template["generalTemplates"]:
        if template["templateType"] == "cisco_vpn":
            sub_template_details = find_vpn0_template(vmanage_host, template["templateId"])
            if sub_template_details["templateDefinition"]["vpn-id"]["vipValue"] == 0:
                if "subTemplates" not in template:
                    template["subTemplates"] = []
                template["subTemplates"].append({"templateId": sig_template_id, "templateType": "cisco_secure_internet_gateway"})
                break
    general_template["generalTemplates"].append({"templateId": sig_global_cred, "templateType": "cisco_sig_credentials"})
    return general_template


def uc1_get_inputs(vmanage_host, device_template_id, device_uuid, tracker_src_ip):
    url = f"{vmanage_host}/dataservice/template/device/config/input"
    payload = {
        "templateId": device_template_id,
        "deviceIds": [device_uuid],
        "isEdited": "false",
        "isMasterEdited": "false"
    }
    resp = session.post(url, data=json.dumps(payload), verify=False)
    if resp.status_code != 200 or not resp.text.strip():
        raise Exception(f"Error fetching inputs: {resp.text}")
    inputs_data = resp.json()["data"]
    inputs_data[0]["/0/0/vpn-instance/tracker-src-ip"] = tracker_src_ip
    inputs_data[0]["csv-status"] = "completed"
    pprint(inputs_data)
    return inputs_data


def run_uc1(vmanage_host):
    print("\n--- Running UC1: Tracker + NAT ---")
    ids = read_excel_sheet("uc1_ids")
    vars = read_excel_sheet("uc1_vars")
    DEVICE_TEMPLATE_ID = ids["DEVICE_TEMPLATE_ID"]
    DEVICE_UUID = ids["DEVICE_UUID"]
    SIG_TEMPLATE_ID = ids["SIG_TEMPLATE_ID"]
    CISCO_SIG_CRED = ids["CISCO_SIG_CRED"]
    tracker_src_ip = vars["/0/0/vpn-instance/tracker-src-ip"]
    # Get inputs FIRST on clean template, then add SIG, then deploy
    inputs = uc1_get_inputs(vmanage_host, DEVICE_TEMPLATE_ID, DEVICE_UUID, tracker_src_ip)
    template_details = uc1_update_template(vmanage_host, DEVICE_TEMPLATE_ID, SIG_TEMPLATE_ID, CISCO_SIG_CRED)
    update_device_template(vmanage_host, DEVICE_TEMPLATE_ID, template_details)
    attach_and_deploy(vmanage_host, DEVICE_TEMPLATE_ID, inputs)
    print("UC1 complete.")


# ============================================================
# UC2 — SIG Tunnel (same template update but idempotent,
#        full variable set from Excel, diff report, Y/N prompt)
# ============================================================

def uc2_update_template(vmanage_host, device_template_id, sig_template_id, sig_global_cred):
    url = f"{vmanage_host}/dataservice/template/device/object/{device_template_id}"
    response = session.get(url, verify=False)
    if response.status_code != 200:
        raise Exception(f"Failed to get device template: {response.text}")
    general_template = response.json()
    for template in general_template["generalTemplates"]:
        if template["templateType"] == "cisco_vpn":
            sub_template_details = find_vpn0_template(vmanage_host, template["templateId"])
            if sub_template_details["templateDefinition"]["vpn-id"]["vipValue"] == 0:
                if "cisco_secure_internet_gateway" in str(general_template):
                    print("SIG template already present in device template. Skipping.")
                else:
                    template["subTemplates"].append({"templateId": sig_template_id, "templateType": "cisco_secure_internet_gateway"})
                break
    if "cisco_sig_credentials" in str(general_template):
        print("SIG credentials already present. Skipping.")
    else:
        general_template["generalTemplates"].append({"templateId": sig_global_cred, "templateType": "cisco_sig_credentials"})
    return general_template


def uc2_get_inputs(vmanage_host, device_template_id, device_uuid, variable_values):
    url = f"{vmanage_host}/dataservice/template/device/config/input"
    payload = {"templateId": device_template_id, "deviceIds": [device_uuid]}
    resp = session.post(url, data=json.dumps(payload), verify=False)
    if resp.status_code != 200:
        raise Exception(f"Error fetching inputs: {resp.text}")
    inputs_data = resp.json()["data"]
    for key, value in variable_values.items():
        inputs_data[0][key] = str(value)
    inputs_data[0]["csv-status"] = "completed"
    return inputs_data


def run_uc2(vmanage_host):
    print("\n--- Running UC2: SIG Tunnel ---")
    ids = read_excel_sheet("uc2_ids")
    variable_values = read_excel_sheet("uc2_vars")
    DEVICE_TEMPLATE_ID = ids["DEVICE_TEMPLATE_ID"]
    DEVICE_UUID = ids["DEVICE_UUID"]
    SIG_TEMPLATE_ID = ids["SIG_TEMPLATE_ID"]
    CISCO_SIG_CRED = ids["CISCO_SIG_CRED"]
    existing_inputs = uc2_get_inputs(vmanage_host, DEVICE_TEMPLATE_ID, DEVICE_UUID, {})
    new_inputs = uc2_get_inputs(vmanage_host, DEVICE_TEMPLATE_ID, DEVICE_UUID, variable_values)
    general_template = uc2_update_template(vmanage_host, DEVICE_TEMPLATE_ID, SIG_TEMPLATE_ID, CISCO_SIG_CRED)
    update_device_template(vmanage_host, DEVICE_TEMPLATE_ID, general_template)
    existing_vars = {k: v for k, v in existing_inputs[0].items() if not k.startswith("csv-")}
    if all(v not in ("", None) for v in existing_vars.values()):
        save_config_preview(vmanage_host, DEVICE_TEMPLATE_ID, existing_inputs[0], "runningconfig.txt")
    else:
        print("Skipping running config preview.")
        open("runningconfig.txt", "w").write("# Fresh template.\n")
    new_vars = {k: v for k, v in new_inputs[0].items() if not k.startswith("csv-")}
    if all(v not in ("", None) for v in new_vars.values()):
        save_config_preview(vmanage_host, DEVICE_TEMPLATE_ID, new_inputs[0], "newconfigtobepushed.txt")
    else:
        print("Skipping new config preview — variables not fully set. Writing placeholder.")
        open("newconfigtobepushed.txt", "w").write("# Variables not set.\n")
    compare_and_diff()
    deploy_choice = input("UC2 - Do you want to deploy? Y/N: ")
    if deploy_choice.strip().lower() == "y":
        attach_and_deploy(vmanage_host, DEVICE_TEMPLATE_ID, new_inputs)
        print("UC2 deployed.")
    else:
        print("UC2 not deployed.")


# ============================================================
# UC3 — Service VPN + BGP
#        (attach 3 VPN blocks, push 13 variables, diff, Y/N)
# ============================================================

def uc3_attach_vpns(vmanage_host, device_template_id, vpn_blocks):
    url = f"{vmanage_host}/dataservice/template/device/object/{device_template_id}"
    response = session.get(url, verify=False)
    if response.status_code != 200:
        raise Exception(f"Failed to get device template: {response.text}")
    device_template = response.json()
    template_str = json.dumps(device_template)
    changed = False
    for block in vpn_blocks:
        if block["templateId"] in template_str:
            print(f"VPN block {block['templateId']} already present. Skipping.")
        else:
            device_template["generalTemplates"].append(block)
            template_str = json.dumps(device_template)
            print(f"VPN block {block['templateId']} attached.")
            changed = True
    if changed:
        update_device_template(vmanage_host, device_template_id, device_template)
    else:
        print("All VPN blocks already present. No template update needed.")


def uc3_get_inputs(vmanage_host, device_template_id, device_uuid, variable_values):
    url = f"{vmanage_host}/dataservice/template/device/config/input"
    payload = {"templateId": device_template_id, "deviceIds": [device_uuid]}
    resp = session.post(url, data=json.dumps(payload), verify=False)
    if resp.status_code != 200 or not resp.text.strip():
        raise Exception(f"Error fetching inputs — device may be unreachable. Response: {resp.text}")
    inputs_data = resp.json()["data"]
    for key, value in variable_values.items():
        inputs_data[0][key] = str(value)
    inputs_data[0]["csv-status"] = "completed"
    pprint(inputs_data)
    return inputs_data


def run_uc3(vmanage_host):
    print("\n--- Running UC3: Service VPN + BGP ---")
    ids = read_excel_sheet("uc3_ids")
    variable_values = read_excel_sheet("uc3_vars")

    DEVICE_TEMPLATE_ID      = ids["DEVICE_TEMPLATE_ID"]
    DEVICE_UUID             = ids["DEVICE_UUID"]
    PEPGUEST_VPN            = ids["PEPGUEST_VPN_TEMPLATE_ID"]
    PEPGUEST_SUBIF          = ids["PEPGUEST_SUBIF_TEMPLATE_ID"]
    PEPINET_VPN             = ids["PEPINET_VPN_TEMPLATE_ID"]
    PEPINET_SUBIF           = ids["PEPINET_SUBIF_TEMPLATE_ID"]
    CORPORATE_VPN           = ids["CORPORATE_VPN_TEMPLATE_ID"]
    CORPORATE_SUBIF         = ids["CORPORATE_SUBIF_TEMPLATE_ID"]
    CORPORATE_BGP           = ids["CORPORATE_BGP_TEMPLATE_ID"]

    vpn_blocks = [
        {
            "templateId": PEPGUEST_VPN,
            "templateType": "cisco_vpn",
            "subTemplates": [
                {"templateId": PEPGUEST_SUBIF, "templateType": "cisco_vpn_interface"}
            ]
        },
        {
            "templateId": PEPINET_VPN,
            "templateType": "cisco_vpn",
            "subTemplates": [
                {"templateId": PEPINET_SUBIF, "templateType": "cisco_vpn_interface"}
            ]
        },
        {
            "templateId": CORPORATE_VPN,
            "templateType": "cisco_vpn",
            "subTemplates": [
                {"templateId": CORPORATE_SUBIF, "templateType": "cisco_vpn_interface"},
                {"templateId": CORPORATE_BGP,   "templateType": "cisco_bgp"}
            ]
        }
    ]

    uc3_attach_vpns(vmanage_host, DEVICE_TEMPLATE_ID, vpn_blocks)

    existing_inputs = uc3_get_inputs(vmanage_host, DEVICE_TEMPLATE_ID, DEVICE_UUID, {})
    existing_vars = {k: v for k, v in existing_inputs[0].items() if not k.startswith("csv-")}
    if all(v not in ("", None) for v in existing_vars.values()):
        save_config_preview(vmanage_host, DEVICE_TEMPLATE_ID, existing_inputs[0], "runningconfig.txt")
    else:
        print("Skipping running config preview — fresh template.")
        open("runningconfig.txt", "w").write("# Fresh template.\n")

    new_inputs = uc3_get_inputs(vmanage_host, DEVICE_TEMPLATE_ID, DEVICE_UUID, variable_values)
    save_config_preview(vmanage_host, DEVICE_TEMPLATE_ID, new_inputs[0], "newconfigtobepushed.txt")

    compare_and_diff()

    deploy_choice = input("UC3 - Do you want to deploy? Y/N: ")
    if deploy_choice.strip().lower() == "y":
        attach_and_deploy(vmanage_host, DEVICE_TEMPLATE_ID, new_inputs)
        print("UC3 deployed.")
    else:
        print("UC3 not deployed.")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    conn = read_excel_sheet("connection")
    vmanage_host = conn["vmanage_host"]
    username = conn["username"]
    password = input(f"Enter vManage password for '{username}': ")

    login(vmanage_host, username, password)

    print("\nWhich UC do you want to run?")
    print("  1 - UC1 (Tracker + NAT)")
    print("  2 - UC2 (SIG Tunnel)")
    print("  3 - UC3 (Service VPN + BGP)")
    print("  all - Run UC1, UC2 and UC3 in sequence")

    choice = input("Enter choice (1 / 2 / 3 / all): ").strip().lower()

    if choice == "1":
        run_uc1(vmanage_host)
    elif choice == "2":
        run_uc2(vmanage_host)
    elif choice == "3":
        run_uc3(vmanage_host)
    elif choice == "all":
        run_uc1(vmanage_host)
        run_uc2(vmanage_host)
        run_uc3(vmanage_host)
    else:
        print("Invalid choice. Exiting.")
