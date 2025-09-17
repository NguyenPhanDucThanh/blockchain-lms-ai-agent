from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from web3 import Web3
import json, os, re

# -------------- Flask --------------
app = Flask(__name__)
app.secret_key = "dev-secret"

# -------------- Web3 --------------
RPC_URL = os.environ.get("RPC_URL", "http://127.0.0.1:8545")
w3 = Web3(Web3.HTTPProvider(RPC_URL))

META_PATH = os.path.join(os.path.dirname(__file__), "contract_meta.json")
if not os.path.exists(META_PATH):
    raise RuntimeError("contract_meta.json not found. Deploy contract first.")

with open(META_PATH, "r", encoding="utf-8") as f:
    meta = json.load(f)

contract_address = Web3.to_checksum_address(meta["address"])
contract_abi = meta["abi"]
contract = w3.eth.contract(address=contract_address, abi=contract_abi)

def default_sender():
    accts = w3.eth.accounts
    if not accts:
        raise RuntimeError("No accounts found. Is Hardhat node running at 127.0.0.1:8545?")
    return accts[0]

# -------------- AI Agent (simple) --------------
def chat_with_agent(message: str):
    msg = (message or "").strip().lower()
    m = re.match(r"verify token\s+(\d+)", msg)
    if m:
        token_id = int(m.group(1))
        try:
            (studentName, courseName, issueDate, valid, metadataURI, owner) = contract.functions.verifyCertificate(token_id).call()
            return (
                f"Token {token_id}\n"
                f"Student: {studentName}\n"
                f"Course: {courseName}\n"
                f"Valid: {valid}\n"
                f"Owner: {owner}\n"
                f"URI: {metadataURI}\n"
            )
        except Exception as e:
            return f"Error: {e}"
    if msg.startswith("help"):
        return "Try: 'verify token 1' or use the forms: Issue / Verify."
    return "Sorry, I didn't understand. Try: 'verify token 1' or 'help'."

# -------------- Routes (HTML) --------------
@app.route("/")
def index():
    return render_template("index.html")

@app.post("/chat")
def chat():
    # Accept both JSON and form
    if request.is_json:
        text = request.get_json().get("message", "")
        return jsonify({"reply": chat_with_agent(text)})
    text = request.form.get("message", "")
    return chat_with_agent(text)

@app.get("/issue")
def issue_form():
    return render_template("issue.html", token_info=None)

@app.post("/issue")
def issue_cert():
    from web3 import Web3 as W3
    student_addr = request.form.get("student_address", "").strip()
    student_name = request.form.get("student_name", "").strip()
    course_name  = request.form.get("course_name", "").strip()
    metadata_uri = request.form.get("metadata_uri", "").strip()

    if not (student_addr and student_name and course_name):
        flash("All fields are required.", "error")
        return redirect(url_for("issue_form"))

    try:
        tx_hash = contract.functions.issueCertificate(
            W3.to_checksum_address(student_addr), student_name, course_name, metadata_uri or ""
        ).transact({"from": default_sender()})
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

        # Decode event for tokenId (CertificateIssued)
        token_id = None
        try:
            evts = contract.events.CertificateIssued().process_receipt(receipt)
            if evts and len(evts) > 0:
                token_id = int(evts[0]["args"]["tokenId"])
        except Exception:
            pass

        if token_id is not None:
            token_info = {
                "token_id": token_id,
                "tx": tx_hash.hex(),
                "owner": student_addr,
                "course": course_name
            }
            flash("Issued successfully.", "success")
            return render_template("issue.html", token_info=token_info)
        else:
            flash(f"Issued. Tx: {tx_hash.hex()}", "success")
            return redirect(url_for("issue_form"))
    except Exception as e:
        flash(f"Error: {e}", "error")
        return redirect(url_for("issue_form"))

@app.get("/verify")
def verify_form():
    # support query string ?token=1 (optional)
    prefill = request.args.get("token", "")
    return render_template("verify.html", result=None, prefill=prefill)

@app.post("/verify")
def verify_cert():
    token_id_str = request.form.get("token_id", "").strip()
    try:
        token_id = int(token_id_str)
        (studentName, courseName, issueDate, valid, metadataURI, owner) = contract.functions.verifyCertificate(token_id).call()
        result = {
            "token_id": token_id,
            "student_name": studentName,
            "course_name": courseName,
            "issue_date": issueDate,
            "valid": bool(valid),
            "metadata_uri": metadataURI,
            "owner": owner,
        }
        return render_template("verify.html", result=result, prefill=token_id)
    except Exception as e:
        flash(f"Error: {e}", "error")
        return render_template("verify.html", result=None, prefill="")

# -------------- Minimal REST for Moodle --------------
@app.post("/api/cert/issue")
def api_cert_issue():
    try:
        body = request.get_json(force=True)
    except Exception as e:
        return jsonify({"error": f"invalid JSON: {e}"}), 400

    required = ["student_address", "student_name", "course_name"]
    if any(k not in body or not body[k] for k in required):
        return jsonify({"error": f"fields required: {required}"}), 400

    from web3 import Web3 as W3
    student_addr = body["student_address"]
    student_name = body["student_name"]
    course_name  = body["course_name"]
    metadata_uri = body.get("metadata_uri", "")

    try:
        tx_hash = contract.functions.issueCertificate(
            W3.to_checksum_address(student_addr), student_name, course_name, metadata_uri
        ).transact({"from": default_sender()})
        receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
        token_id = None
        try:
            evts = contract.events.CertificateIssued().process_receipt(receipt)
            if evts and len(evts) > 0:
                token_id = int(evts[0]["args"]["tokenId"])
        except Exception:
            pass
        return jsonify({"status": "ok", "txHash": tx_hash.hex(), "token_id": token_id})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.get("/api/cert/verify/<int:token_id>")
def api_cert_verify_get(token_id: int):
    try:
        (studentName, courseName, issueDate, valid, metadataURI, owner) = contract.functions.verifyCertificate(token_id).call()
        return jsonify({
            "token_id": token_id,
            "student_name": studentName,
            "course_name": courseName,
            "issue_date": issueDate,
            "valid": bool(valid),
            "metadata_uri": metadataURI,
            "owner": owner,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# -------------- Main --------------
if __name__ == "__main__":
    app.run(debug=True)
