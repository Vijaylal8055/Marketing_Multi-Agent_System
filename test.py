import requests
import pandas as pd
import json
from websocket import create_connection
import threading
import time

BASE_URL = "http://127.0.0.1:8000"


# WebSocket Listener
def ws_listener():
    ws_url = "ws://127.0.0.1:8000/socket.io/?EIO=4&transport=websocket"
    try:
        ws = create_connection(ws_url)
        print("WebSocket connected for real-time updates.")
        while True:
            result = ws.recv()
            if result:
                print("WebSocket Update:", result)
    except Exception as e:
        print("WebSocket error:", e)

# Run listener in a separate thread
threading.Thread(target=ws_listener, daemon=True).start()
time.sleep(1)  # Give WS time to connect


# Dataset Upload (if needed)
def upload_dataset():
    url = f"{BASE_URL}/upload-dataset"
    response = requests.post(url)
    print("Dataset Upload Response:", response.json())
    print("="*50)


# Lead Triage Agent
def lead_triage_test(lead):
    url = f"{BASE_URL}/agent/lead_triage/jsonrpc"
    payload = {
        "jsonrpc": "2.0",
        "method": "categorize_lead",
        "params": {"lead_info": lead},
        "id": lead.get("id", 0)
    }
    response = requests.post(url, json=payload)
    result = response.json().get("result", {})
    print(f"Lead Triage Response for {lead['name']}: {result}")
    return result.get("lead_id")


# Engagement Agent
def engagement_test(lead_id, action="email"):
    url = f"{BASE_URL}/agent/engagement/jsonrpc"
    payload = {
        "jsonrpc": "2.0",
        "method": "engage_lead",
        "params": {"lead_id": lead_id, "action": action},
        "id": lead_id
    }
    response = requests.post(url, json=payload)
    result = response.json().get("result", {})
    print(f"Engagement Response for Lead {lead_id}: {result}")
    # Send real-time WS update
    try:
        ws = create_connection("ws://127.0.0.1:8000/socket.io/?EIO=4&transport=websocket")
        ws.send(json.dumps({"lead_id": lead_id, "status": result.get("engagement_status")}))
        ws.close()
    except:
        pass
    return result.get("engagement_status")


# Campaign Optimization Agent
def campaign_opt_test(open_rate=15):
    url = f"{BASE_URL}/agent/campaign_opt/jsonrpc"
    payload = {
        "jsonrpc": "2.0",
        "method": "optimize_campaign",
        "params": {"feedback": {"open_rate": open_rate}},
        "id": 999
    }
    response = requests.post(url, json=payload)
    result = response.json().get("result", {})
    print(f"Campaign Optimization Response: {result}")
    return result.get("recommended_action")


# Run Simulation
if __name__ == "__main__":
    upload_dataset()

    # Load leads from CSV
    leads_df = pd.read_csv(r"E:\PURPLEMERIT TASK\data\leads.csv")
    for idx, row in leads_df.iterrows():
        lead_info = {
            "name": row.get("name", f"Lead{idx}"),
            "email": row.get("email", f"lead{idx}@example.com"),
            "source": row.get("source", "Unknown"),
            "id": idx + 1
        }
        lead_id = lead_triage_test(lead_info)
        if lead_id:
            # Alternate actions for variety
            action = "email" if idx % 2 == 0 else "social_media"
            engagement_test(lead_id, action)

    # Run Campaign Optimization after all leads
    campaign_opt_test(open_rate=18)
