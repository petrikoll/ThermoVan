from email.message import EmailMessage
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import base64
import json
import re
import smtplib
import time


ROOT = Path(__file__).resolve().parent
CONTENT_FILE = ROOT / "content.json"
INQUIRIES_FILE = ROOT / "inquiries.json"
SMTP_CONFIG_FILE = ROOT / "smtp_config.json"
REFERENCE_DIR = ROOT / "assets" / "references"


def safe_filename(name):
    stem = Path(name).stem.lower()
    suffix = Path(name).suffix.lower()
    if suffix not in {".jpg", ".jpeg", ".png", ".webp"}:
        suffix = ".jpg"
    stem = re.sub(r"[^a-z0-9]+", "-", stem).strip("-") or "reference"
    return f"{stem}-{int(time.time())}{suffix}"


def load_json(path, fallback):
    if not path.exists():
        return fallback
    return json.loads(path.read_text(encoding="utf-8"))


def save_inquiry(data):
    inquiries = load_json(INQUIRIES_FILE, [])
    record = {
        "createdAt": time.strftime("%Y-%m-%d %H:%M:%S"),
        "name": data.get("name", ""),
        "phone": data.get("phone", ""),
        "email": data.get("email", ""),
        "kind": data.get("kind", ""),
        "place": data.get("place", ""),
        "message": data.get("message", ""),
        "attachments": [item.get("filename", "") for item in data.get("attachments", [])],
    }
    inquiries.insert(0, record)
    INQUIRIES_FILE.write_text(
        json.dumps(inquiries, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def send_inquiry_email(data):
    if not SMTP_CONFIG_FILE.exists():
        return False, "smtp_config.json není nastavený, poptávka je jen uložená."

    config = load_json(SMTP_CONFIG_FILE, {})
    required = ["host", "port", "username", "password", "to_email"]
    missing = [key for key in required if not config.get(key)]
    if missing:
        return False, "V smtp_config.json chybí: " + ", ".join(missing)

    subject = f"Nová poptávka THERMOVAN - {data.get('kind', 'web')}"
    body = "\n".join([
        "Nová nezávazná poptávka z webu THERMOVAN",
        "",
        f"Jméno: {data.get('name', '')}",
        f"Telefon: {data.get('phone', '')}",
        f"E-mail: {data.get('email', '')}",
        f"Typ služby: {data.get('kind', '')}",
        f"Lokalita: {data.get('place', '')}",
        "",
        "Popis zakázky:",
        data.get("message", ""),
    ])

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = config.get("from_email") or config["username"]
    msg["To"] = config["to_email"]
    if data.get("email"):
        msg["Reply-To"] = data["email"]
    msg.set_content(body)

    for attachment in data.get("attachments", []):
        data_url = attachment.get("dataUrl", "")
        if "," in data_url:
            data_url = data_url.split(",", 1)[1]
        if not data_url:
            continue
        filename = attachment.get("filename") or "foto.jpg"
        mime = attachment.get("mimeType") or "application/octet-stream"
        maintype, _, subtype = mime.partition("/")
        msg.add_attachment(
            base64.b64decode(data_url),
            maintype=maintype or "application",
            subtype=subtype or "octet-stream",
            filename=filename,
        )

    with smtplib.SMTP(config["host"], int(config["port"]), timeout=20) as smtp:
        if config.get("starttls", True):
            smtp.starttls()
        smtp.login(config["username"], config["password"])
        smtp.send_message(msg)

    return True, "Poptávka byla odeslána e-mailem."


class AdminHandler(SimpleHTTPRequestHandler):
    def end_json(self, status=200):
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw or "{}")

    def do_GET(self):
        if self.path == "/admin":
            self.path = "/admin/"
        if self.path == "/api/content":
            self.end_json()
            self.wfile.write(CONTENT_FILE.read_bytes())
            return
        return super().do_GET()

    def do_POST(self):
        try:
            if self.path == "/api/content":
                data = self.read_json_body()
                CONTENT_FILE.write_text(
                    json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                self.end_json()
                self.wfile.write(json.dumps({"ok": True}, ensure_ascii=False).encode("utf-8"))
                return

            if self.path == "/api/upload":
                data = self.read_json_body()
                filename = safe_filename(data.get("filename", "reference.jpg"))
                data_url = data.get("dataUrl", "")
                if "," in data_url:
                    data_url = data_url.split(",", 1)[1]
                REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
                target = REFERENCE_DIR / filename
                target.write_bytes(base64.b64decode(data_url))
                self.end_json()
                self.wfile.write(
                    json.dumps(
                        {"ok": True, "path": f"assets/references/{filename}"},
                        ensure_ascii=False,
                    ).encode("utf-8")
                )
                return

            if self.path == "/api/inquiry":
                data = self.read_json_body()
                save_inquiry(data)
                sent, message = send_inquiry_email(data)
                self.end_json()
                self.wfile.write(
                    json.dumps(
                        {"ok": True, "emailSent": sent, "message": message},
                        ensure_ascii=False,
                    ).encode("utf-8")
                )
                return

            self.end_json(404)
            self.wfile.write(json.dumps({"ok": False, "error": "Neznámá API cesta"}, ensure_ascii=False).encode("utf-8"))
        except Exception as exc:
            self.end_json(500)
            self.wfile.write(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8090), AdminHandler)
    print("THERMOVAN editor běží na http://127.0.0.1:8090/admin/")
    print("Náhled webu je na http://127.0.0.1:8090/")
    server.serve_forever()
