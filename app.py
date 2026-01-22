from flask import Flask, jsonify, request
import os
import re
import requests
import uuid



def is_valid_ssn(ssn):
    # Normalize (remove dashes)
    ssn = ssn.replace("-", "")

    # Must be exactly 9 digits
    if not re.fullmatch(r"\d{9}", ssn):
        return False

    area, group, serial = ssn[:3], ssn[3:5], ssn[5:]

    # Invalid ranges
    if area == "000" or area == "666" or 900 <= int(area) <= 999:
        return False
    if group == "00":
        return False
    if serial == "0000":
        return False
    return True

# for now: local "database" in memory
accounts = {}
orders = {}

def create_app():
    app = Flask(__name__)

    # Basic config
    app.config["ENV"] = os.getenv("FLASK_ENV", "development")
    app.config["DEBUG"] = app.config["ENV"] == "development"


    @app.route("/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok"})

    @app.route("/account", methods=["POST"])
    def account():
        data = request.get_json()  
        first_name = data.get("first_name")
        last_name = data.get("last_name")
        ssn = data.get("ssn")

        if not first_name or not last_name or not ssn:
            return jsonify({"error": "Missing required fields"}), 400
        
        if not is_valid_ssn(ssn):
            return jsonify({"error": "Invalid SSN"}), 400
        
        url = "https://salvatore-nonrebellious-jacquie.ngrok-free.dev/api/accounts"
        payload = {
            "ssn": ssn,
        }
        response = requests.post(url, json=payload)
        print(response.status_code)
        print(response.json())

        if response.status_code == 400:
            return jsonify({"error": response.message}), 400
        
        if response.status_code == 500:
            return jsonify({"error": "Failed to create account with external service"}), 500
    
        account_id = response.json().get("data").get("id")
        print(account_id)
        account_uuid = uuid.uuid4()
        accounts[account_uuid] = {
           "first_name": first_name,
            "last_name": last_name,
            "ssn": ssn,
            "account_id": account_id
        }

        return jsonify({"status": "ok", "account_uuid": account_uuid}), 201
    
    @app.route("/order", methods=["POST"])
    def order():
        data = request.get_json()  
        symbol = data.get("symbol")
        quantity = data.get("quantity")
        side = data.get("side")
        account_uuid = data.get("account_uuid")

        if not symbol or not quantity or not side or not account_uuid:
            return jsonify({"error": "Missing required fields"}), 400

        if side not in ["BUY", "SELL"]:
            return jsonify({"error": "Invalid side, must be BUY or SELL"}), 400
        
        # Validate account UUID
        account = accounts.get(uuid.UUID(account_uuid))
        print(account)
        if not account:
            return jsonify({"error": "Invalid account UUID"}), 400
        
        url = "https://salvatore-nonrebellious-jacquie.ngrok-free.dev/api/orders"
        payload = {
            "accountId": account["account_id"],
            "symbol": symbol,
            "quantity": quantity,
            "side": side
        }
        print(payload)
        response = requests.post(url, json=payload)
        print(response.status_code)
        print(response.json())

        if response.status_code == 400:
            return jsonify({"error": response.json()['message']}), 400
        
        if response.status_code == 500:
            return jsonify({"error": "Failed to create order with external service"}), 500
        
        order_id = response.json().get("data").get("id")
        order_uuid = uuid.uuid4()
        orders[order_uuid] = {
            "account_uuid": account_uuid,
            "order_id": order_id,
            "symbol": symbol,
            "quantity": quantity,
            "side": side
        }

        return jsonify({"status": "ok", "order_uuid": order_uuid}), 201


    @app.route("/", methods=["GET"])
    def index():
        return jsonify({"message": "Hello from Flask!"})

    return app

    # requirements
    # support creating accounts
        # just needs SSN in API
        # add name and other PII 
        # returns id for account...store this in memory for now in dict {id -> ssn}
    # creating orders


app = create_app()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5001)),
    )
