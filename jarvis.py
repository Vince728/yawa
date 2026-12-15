import json, os, secrets, socket, subprocess, threading, webbrowser, shutil
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, quote_plus

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT / "JARVIS_Workspace"
WORKSPACE.mkdir(exist_ok=True)
PORT = int(os.getenv("JARVIS_PORT", "8765"))
PIN = os.getenv("JARVIS_PIN", "change-this-pin")
API_KEY = os.getenv("OPENAI_API_KEY", "")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
HOST = os.getenv("JARVIS_HOST", "0.0.0.0")  # LAN access for your phone; use 127.0.0.1 for PC-only.
lock = threading.Lock()
stopped = False
pending = {}

SYSTEM = """You are JARVIS, a practical personal AI assistant. Be concise and honest.
You may answer questions, explain steps, and suggest safe computer tasks.
This application only performs a small, explicit allowlist of local actions.
Never claim an action was completed unless the local app confirms it.
Never ask for passwords, API keys, or PINs in chat.
Do not encourage disabling security software, damaging the operating system,
corrupting files, bypassing permissions, or running arbitrary commands.
For risky or irreversible actions, explain why the app refuses."""

def get_stopped():
    with lock: return stopped

def set_stopped(v):
    global stopped
    with lock: stopped = v

def ip_addr():
    s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8",80)); return s.getsockname()[0]
    except Exception: return "127.0.0.1"
    finally: s.close()

def ai_reply(msg):
    if not API_KEY:
        return ("AI chat is not connected. Add your API key to .env and restart. "
                "The built-in approved local commands still work.")
    body={"model":MODEL,"instructions":SYSTEM,"input":msg,"max_output_tokens":600}
    req=__import__("urllib.request",fromlist=["Request"]).Request(
        "https://api.openai.com/v1/responses", data=json.dumps(body).encode(),
        headers={"Authorization":"Bearer "+API_KEY,"Content-Type":"application/json"})
    try:
        with __import__("urllib.request",fromlist=["urlopen"]).urlopen(req,timeout=45) as r:
            data=json.loads(r.read())
        out=[]
        for item in data.get("output",[]):
            if item.get("type")=="message":
                out += [x.get("text","") for x in item.get("content",[]) if x.get("type")=="output_text"]
        return "\n".join(out).strip() or "I couldn't create a response."
    except Exception as e:
        return "AI service error: "+str(e)

def approved_action(msg):
    m=msg.lower().strip()
    # Directly safe, allowlisted actions only.
    if m in ("open calculator","launch calculator","calculator"):
        subprocess.Popen(["calc.exe"]); return "Calculator opened."
    if m in ("open notepad","launch notepad","notepad"):
        subprocess.Popen(["notepad.exe"]); return "Notepad opened."
    if m in ("open browser","launch browser"):
        webbrowser.open("https://www.google.com"); return "Browser opened."
    if m in ("open downloads folder","open documents folder","open desktop"):
        import os
        folder={"open downloads folder":Path.home()/"Downloads",
                "open documents folder":Path.home()/"Documents",
                "open desktop":Path.home()/"Desktop"}[m]
        if folder.exists(): os.startfile(folder); return f"Opened {folder.name}."
        return "That folder was not found."
    if m.startswith("search the web for "):
        q=msg[len("search the web for "):].strip()
        if q: webbrowser.open("https://www.google.com/search?q="+quote_plus(q)); return "Opened a web search for: "+q
    if m in ("open windows settings","open settings"):
        subprocess.Popen(["cmd","/c","start","ms-settings:"]); return "Windows Settings opened."
    if m in ("open display settings","open sound settings","open bluetooth settings","open network settings"):
        uri={"open display settings":"ms-settings:display","open sound settings":"ms-settings:sound",
             "open bluetooth settings":"ms-settings:bluetooth","open network settings":"ms-settings:network"}[m]
        subprocess.Popen(["cmd","/c","start",uri]); return "Requested Windows settings page opened."
    if m in ("show workspace","open jarvis workspace"):
        import os
        os.startfile(WORKSPACE); return "Opened the JARVIS Workspace. File operations are limited to this folder."
    if m in ("list workspace files","what is in my workspace"):
        names=sorted(p.name for p in WORKSPACE.iterdir())
        return "JARVIS Workspace is empty." if not names else "Workspace files:\n"+"\n".join(names[:80])
    if m.startswith("create workspace folder "):
        name=msg[len("create workspace folder "):].strip()
        if not name or name in (".","..") or any(x in name for x in ("/","\\",":")):
            return "Use a simple folder name without path separators."
        target=WORKSPACE/name
        target.mkdir(exist_ok=True)
        return f"Created folder '{name}' inside JARVIS_Workspace."
    if any(term in m for term in ("delete system","disable defender","turn off defender","disable antivirus",
                                  "corrupt windows","damage windows","format drive","wipe disk",
                                  "delete system32","run powershell","run cmd","execute command",
                                  "install malware","disable firewall")):
        return "I won't perform destructive or security-disabling actions. Your Windows protection stays enabled."
    return None

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def sendj(self,code,obj):
        b=json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(b))); self.send_header("Cache-Control","no-store")
        self.end_headers(); self.wfile.write(b)
    def auth(self,data=None):
        p=self.headers.get("X-Jarvis-Pin","")
        if data and not p: p=str(data.get("pin",""))
        return secrets.compare_digest(p,PIN)
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/":
            b=(ROOT/"static"/"index.html").read_bytes()
            self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b); return
        if path=="/api/status":
            if not self.auth(): return self.sendj(401,{"error":"Wrong PIN."})
            return self.sendj(200,{"stopped":get_stopped(),"ai":bool(API_KEY)})
        self.send_error(404)
    def do_POST(self):
        try:
            n=int(self.headers.get("Content-Length","0")); d=json.loads(self.rfile.read(n) or b"{}")
        except Exception: return self.sendj(400,{"error":"Invalid request."})
        if not self.auth(d): return self.sendj(401,{"error":"Wrong PIN."})
        path=urlparse(self.path).path
        if path=="/api/stop":
            set_stopped(True); return self.sendj(200,{"reply":"Emergency stop active. New commands are blocked."})
        if path=="/api/resume":
            set_stopped(False); return self.sendj(200,{"reply":"JARVIS resumed and ready."})
        if path=="/api/command":
            if get_stopped(): return self.sendj(423,{"error":"JARVIS is stopped. Press Resume first."})
            msg=str(d.get("message","")).strip()[:2000]
            if not msg: return self.sendj(400,{"error":"Enter a command."})
            if msg.lower() in ("stop","jarvis stop","stop jarvis","jarvis shut down"):
                set_stopped(True); return self.sendj(200,{"reply":"Stopped."})
            result=approved_action(msg)
            if result: return self.sendj(200,{"reply":result})
            reply=ai_reply(msg)
            if get_stopped(): return self.sendj(423,{"error":"Stopped while the response was processing."})
            return self.sendj(200,{"reply":reply})
        self.sendj(404,{"error":"Not found."})

if __name__=="__main__":
    print("\nJARVIS Advanced starting")
    print("This PC: http://127.0.0.1:"+str(PORT))
    if HOST=="0.0.0.0": print("Phone on same Wi-Fi: http://"+ip_addr()+":"+str(PORT))
    print("Keep this terminal open. Ctrl+C or close this window to shut down.")
    ThreadingHTTPServer((HOST,PORT),Handler).serve_forever()
