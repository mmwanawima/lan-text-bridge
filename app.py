import os
import socket
import webbrowser
import qrcode
import io
import base64
from flask import Flask, request

app = Flask(__name__)

# Persistent storage for the session
data_store = {
    "from_server": "",
    "from_client": ""
}

# --- NETWORK & QR SETUP ---
PORT = 8585

def get_local_ip():
    try:
        # Create a dummy socket to find the primary interface IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        return "127.0.0.1"

LOCAL_IP = get_local_ip()
BRIDGE_URL = f"http://{LOCAL_IP}:{PORT}"

def generate_qr_base64(url):
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save to buffer so we don't need a physical file
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode()

QR_DATA = generate_qr_base64(BRIDGE_URL)
# --------------------------

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        if "server_msg" in request.form:
            data_store["from_server"] = request.form.get("server_msg", "")
        elif "client_msg" in request.form:
            data_store["from_client"] = request.form.get("client_msg", "")
        elif "clear" in request.form:
            data_store["from_server"] = ""
            data_store["from_client"] = ""

    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Martin's QR Bridge</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; margin: 20px; background: #f0f2f5; color: #333; }}
            .container {{ max-width: 650px; margin: auto; background: white; padding: 25px; border-radius: 12px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }}
            .section {{ border: 2px solid #e1e4e8; padding: 15px; border-radius: 10px; margin-bottom: 25px; background: #fff; }}
            .section-header {{ font-weight: bold; font-size: 1.1em; margin-bottom: 15px; color: #007bff; border-bottom: 1px solid #eee; padding-bottom: 5px; }}
            textarea {{ width: 100%; border-radius: 5px; border: 1px solid #ccc; padding: 12px; font-family: 'Consolas', monospace; box-sizing: border-box; }}
            button {{ background: #007bff; color: white; border: none; padding: 12px 24px; border-radius: 6px; cursor: pointer; margin-top: 10px; font-weight: 600; width: 100%; }}
            button.clear {{ background: #dc3545; }}
            pre {{ background: #282c34; color: #abb2bf; padding: 15px; border-radius: 6px; white-space: pre-wrap; word-wrap: break-word; cursor: pointer; position: relative; border-left: 5px solid #007bff; font-family: 'Consolas', monospace; }}
            .qr-zone {{ text-align: center; padding: 10px; background: #f9f9f9; border-radius: 8px; margin-bottom: 20px; }}
            .label {{ font-weight: 600; margin: 15px 0 8px 0; display: block; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2 style="margin-top:0;">LAN Text Bridge ⚡</h2>
            
            <div class="qr-zone">
                <p style="margin:0 0 10px 0; font-weight: bold; color: #555;">Scan to Connect Smartphone:</p>
                <img src="data:image/png;base64,{QR_DATA}" width="150" alt="QR Link">
                <p style="font-size: 0.85em; color: #007bff;">{BRIDGE_URL}</p>
            </div>

            <div class="section">
                <div class="section-header">SECTION 1: Laptop Side (Server)</div>
                <form method="POST">
                    <label class="label">1. Send to Client:</label>
                    <textarea name="server_msg" rows="4" placeholder="Type here..."></textarea>
                    <button type="submit">Push to Bridge</button>
                </form>
                <label class="label">2. Copy From Client:</label>
                <pre id="clientContent" onclick="copyText('clientContent')">{data_store['from_client'] or "..."}</pre>
            </div>

            <div class="section">
                <div class="section-header">SECTION 2: Smartphone Side (Client)</div>
                <form method="POST">
                    <label class="label">1. Send to Server:</label>
                    <textarea name="client_msg" rows="4" placeholder="Type here..."></textarea>
                    <button type="submit">Push to Bridge</button>
                </form>
                <label class="label">2. Copy From Server:</label>
                <pre id="serverContent" onclick="copyText('serverContent')">{data_store['from_server'] or "..."}</pre>
            </div>

            <form method="POST"><button type="submit" name="clear" value="1" class="clear">Wipe Bridge Memory</button></form>
        </div>

        <script>
            function copyText(id) {{
                const text = document.getElementById(id).innerText;
                if (text === "..." || text === "") return;
                const textArea = document.createElement("textarea");
                textArea.value = text;
                textArea.style.position = "fixed";
                textArea.style.left = "-9999px";
                document.body.appendChild(textArea);
                textArea.focus();
                textArea.select();
                try {{
                    if (document.execCommand('copy')) {{
                        const el = document.getElementById(id);
                        const originalBg = el.style.background;
                        el.style.background = "#2d3a31";
                        setTimeout(() => {{ el.style.background = originalBg; }}, 500);
                    }}
                }} catch (err) {{ console.error(err); }}
                document.body.removeChild(textArea);
            }}
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    # Open browser automatically on start
    webbrowser.open(BRIDGE_URL)
    app.run(host="0.0.0.0", port=PORT)