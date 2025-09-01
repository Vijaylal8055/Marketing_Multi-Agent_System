# app.py
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from flask_socketio import SocketIO
import json
import os

app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# ===== In-memory storage for demonstration =====
leads_db = {}          # lead_id -> lead info
agent_memory = {       # Persistent memory for agents
    "lead_triage": {},
    "engagement": {},
    "campaign_opt": {}
}
lead_counter = 100000

DATA_FOLDER = "./data"
os.makedirs(DATA_FOLDER, exist_ok=True)

# ===== MCP / Dashboard route =====
@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")  # dashboard.html must be in templates/

# ===== Dataset Upload (supports CSV files) =====
@app.route("/upload-dataset", methods=["POST"])
def upload_dataset():
    files = request.files.getlist("files")
    uploaded_files = []
    for f in files:
        filename = f.filename
        path = os.path.join(DATA_FOLDER, filename)
        f.save(path)
        uploaded_files.append(filename)
    return jsonify({"status": "success", "files_uploaded": uploaded_files})

# ===== Lead Triage Agent =====
@app.route("/agent/lead_triage/jsonrpc", methods=["POST"])
def lead_triage():
    global lead_counter
    data = request.json.get("params", {}).get("lead_info", {})
    lead_counter += 1
    lead_id = lead_counter

    # Example triage logic: categorize lead
    name = data.get("name", "")
    source = data.get("source", "").lower()
    if "campaign" in source:
        category = "Campaign Qualified"
    elif "linkedin" in source:
        category = "Cold Lead"
    else:
        category = "General Inquiry"

    lead = {"lead_id": lead_id, "name": name, "category": category, "engagement_status": None}
    leads_db[lead_id] = lead
    agent_memory["lead_triage"][lead_id] = lead

    # Emit real-time update
    socketio.emit("lead_update", lead)

    return jsonify({"jsonrpc": "2.0", "id": 1, "result": {"category": category, "lead_id": lead_id}})

# ===== Engagement Agent =====
@app.route("/agent/engagement/jsonrpc", methods=["POST"])
def engagement():
    data = request.json.get("params", {})
    lead_id = data.get("lead_id")
    if lead_id in leads_db:
        # Personalized outreach simulation
        leads_db[lead_id]["engagement_status"] = "Email Sent"
        agent_memory["engagement"][lead_id] = leads_db[lead_id]

        # Real-time update
        socketio.emit("lead_update", leads_db[lead_id])

        return jsonify({"jsonrpc": "2.0", "id": 1, "result": {"engagement_status": "Email Sent", "lead_id": lead_id}})
    return jsonify({"error": "Lead not found"}), 404

# ===== Campaign Optimization Agent =====
@app.route("/agent/campaign_opt/jsonrpc", methods=["POST"])
def campaign_opt():
    data = request.json.get("params", {})
    recommended_action = "Increase Email Outreach"  # Example optimization logic

    # Store feedback in agent memory
    agent_memory["campaign_opt"]["last_action"] = recommended_action
    agent_memory["campaign_opt"]["feedback"] = data.get("feedback", {})

    # Emit real-time update
    socketio.emit("campaign_update", {"recommended_action": recommended_action, "feedback": data.get("feedback", {})})

    return jsonify({"jsonrpc": "2.0", "id": 1, "result": {"recommended_action": recommended_action}})

# ===== MCP Example: retrieve agent memory =====
@app.route("/agent/mcp_memory/<agent_name>", methods=["GET"])
def get_agent_memory(agent_name):
    memory = agent_memory.get(agent_name, {})
    return jsonify({"agent_name": agent_name, "memory": memory})

# ===== WebSocket test =====
@socketio.on("connect")
def handle_connect():
    print("Client connected:", request.sid)

# ===== Run server =====
if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=8000, debug=True)






