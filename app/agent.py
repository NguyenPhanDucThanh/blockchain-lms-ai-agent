import re
def chat_with_agent(message, contract, w3):
    msg = message.lower().strip()
    if msg.startswith("help"):
        return ("You can ask: 'verify token <ID>' or 'how to issue certificate'.\n"
                "Use the GUI forms for issuing and verifying certificates.")
    m = re.match(r'verify token\s+(\d+)', msg)
    if m:
        token_id = int(m.group(1))
        try:
            (studentName, courseName, issueDate, valid, metadataURI, owner) = contract.functions.verifyCertificate(token_id).call()
            return (f"Token {token_id}\nStudent: {studentName}\nCourse: {courseName}\n"
                    f"Valid: {valid}\nOwner: {owner}\nURI: {metadataURI}\n")
        except Exception as e:
            return f"Error verifying token {token_id}: {e}"
    if "issue certificate" in msg:
        return "Open 'Issue Certificate' page, fill the form. Admin account will sign the transaction."
    return "Sorry, I didn't understand. Try: 'verify token 1' or 'help'."
