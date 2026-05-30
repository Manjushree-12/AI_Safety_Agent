from flask import Flask, request, jsonify
from flask_cors import CORS
import time
import uuid



unblock_token = None
from src.inference_engine import process_message
from src.context_agent import ContextAgent
from src.intervention_agent import InterventionAgent

import smtplib
from email.mime.text import MIMEText

last_alert_time = 0
app = Flask(__name__)
CORS(app)

# ==============================
# 🔒 LOCK STATE
# ==============================
lock_status = {
    "locked": False,
    "type": None,
    "unlock_time": None
}
ALERT_COOLDOWN = 300
# ==============================
# 🤖 AGENTS
# ==============================
context_agent = ContextAgent()

intervention_agent = InterventionAgent(
    model_path="models/phi-2.Q4_K_M.gguf"
)


def send_email(subject, message):
    sender_email = "manjushreerajendiran@gmail.com"
    app_password = "ookpxawswhlhvkyt"
    receiver_email = "guardiantoalert@gmail.com"

    msg = MIMEText(message)
    msg["Subject"] = subject
    msg["From"] = sender_email
    msg["To"] = receiver_email

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, app_password)

        server.sendmail(sender_email, receiver_email, msg.as_string())
        server.quit()

        print("✅ Email sent successfully")

    except Exception as e:
        print("❌ Email failed:", e)
        import traceback
        traceback.print_exc()
# ==============================
# 📊 ANALYZE API
# ==============================
@app.route('/analyze', methods=['POST'])
def analyze():
    global last_alert_time, unblock_token
    data = request.json
    messages = data.get("messages", [])

    results = []
    current_time = time.time()

    for msg in messages:

        # ==============================
        # 🔒 HANDLE LOCK
        # ==============================
        if lock_status["locked"]:

            if lock_status["type"] == "BLOCK":
                if lock_status["unlock_time"] and current_time > lock_status["unlock_time"]:
                    lock_status["locked"] = False
                    lock_status["type"] = None
                    lock_status["unlock_time"] = None
                else:
                    results.append({
                        "message": msg,
                        "action": "BLOCK",
                        "threat_score": 1,
                        "risk_score": 1
                    })
                    continue

            elif lock_status["type"] == "ALERT_GUARDIAN":
                results.append({
                    "message": msg,
                    "action": "ALERT_GUARDIAN",
                    "threat_score": 1,
                    "risk_score": 1
                })
                continue

        # ==============================
        # 🧠 AI + CONTEXT
        # ==============================
        threat_score = process_message(msg)
        risk_score = context_agent.update(threat_score)

        action = intervention_agent.decide(
            message=msg,
            threat_score=threat_score,
            risk_score=risk_score,
            history=messages
        )

        # ==============================
        # 🔥 UPDATE LOCK STATE
        # ==============================
        if action == "BLOCK":
            lock_status["locked"] = True
            lock_status["type"] = "BLOCK"
            lock_status["unlock_time"] = time.time() + 10

       

        elif action == "ALERT_GUARDIAN":
            global unblock_token, last_alert_time
            current_time = time.time()

            lock_status["locked"] = True
            lock_status["type"] = "ALERT_GUARDIAN"
            lock_status["unlock_time"] = None

            # Check cooldown
            if current_time - last_alert_time > ALERT_COOLDOWN or unblock_token is None:
                # Generate new token and send email
                unblock_token = str(uuid.uuid4())
                unlock_link = f"http://127.0.0.1:5001/unlock/{unblock_token}"
                
                print("🚨 ALERT_GUARDIAN TRIGGERED")
                print("TOKEN:", unblock_token)
                print("EMAIL LINK:", unlock_link)

                send_email(
                    "🚨 ALERT: Guardian Action Required",
                    f"Click below to unblock chat:\n\n{unlock_link}"
                )
                last_alert_time = current_time
            else:
                # Reuse existing token and log cooldown
                unlock_link = f"http://127.0.0.1:5001/unlock/{unblock_token}"
                print("⏳ Guardian alert cooldown active, email not sent")

        results.append({
            "message": msg,
            "threat_score": threat_score,
            "risk_score": risk_score,
            "action": action
        })

    return jsonify({"results": results})


# ==============================
# 📡 STATUS API
# ==============================
@app.route('/status', methods=['GET'])
def status():
    current_time = time.time()

    if lock_status["locked"] and lock_status["type"] == "BLOCK":
        if lock_status["unlock_time"] and current_time > lock_status["unlock_time"]:
            lock_status["locked"] = False
            lock_status["type"] = None
            lock_status["unlock_time"] = None

    return jsonify(lock_status)


@app.route('/unlock/<token>', methods=['GET'])
def unlock(token):
    global unblock_token, lock_status

    if unblock_token and token == unblock_token:
        lock_status["locked"] = False
        lock_status["type"] = None
        lock_status["unlock_time"] = None
        unblock_token = None

        return "✅ Chat Unblocked Successfully"

    return "❌ Invalid or Expired Token"

# ==============================
# 🚀 RUN
# ==============================
if __name__ == "__main__":
    app.run(port=5001, debug=True)