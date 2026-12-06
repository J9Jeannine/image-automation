#!/usr/bin/env python3
"""Drive-Helfer fuer den Konkurrenz-Bild-Import.

Wichtig: Der Service-Account kann Ordner anlegen, Dateien umbenennen und auflisten,
aber KEINE Dateien hochladen -- er hat kein Drive-Kontingent und antwortet mit
403 "Service Accounts do not have storage quota". Der Upload laeuft deshalb ueber
den Apps-Script-Endpunkt aus config/automation.config.json (CLAUDE.md 4b).

CLI:
  python3 agent/gdrive.py folder <parent_id> <name>        -> {"id": ...} (idempotent)
  python3 agent/gdrive.py upload <folder_id> <name> <url>   -> {"id": ..., "link": ...}
  python3 agent/gdrive.py rename <file_id> <neuer_name>     -> {"id": ..., "name": ...}
  python3 agent/gdrive.py list <folder_id>                  -> [{"id","name","size"}, ...]
"""
import json, os, sys, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gauth

SCOPES = ["https://www.googleapis.com/auth/drive"]
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_tok = None


def tok():
    global _tok
    if _tok is None:
        _tok, _ = gauth.get_token(SCOPES)
    return _tok


def api(url, method="GET", body=None):
    return gauth.api(tok(), url, method, body)


def endpoint():
    with open(os.path.join(REPO, "config", "automation.config.json")) as f:
        return json.load(f)["upload_method"]["endpoint"]


def find_child(parent, name, folder=True):
    esc = name.replace("'", "\\'")
    q = f"'{parent}' in parents and name = '{esc}' and trashed = false"
    if folder:
        q += " and mimeType = 'application/vnd.google-apps.folder'"
    u = ("https://www.googleapis.com/drive/v3/files?q=" + urllib.parse.quote(q)
         + "&fields=files(id,name)&supportsAllDrives=true")
    _, r = api(u)
    f = r.get("files", [])
    return f[0] if f else None


def folder(parent, name):
    """Legt den Ordner an, falls er fehlt. Gibt in jedem Fall die ID zurueck."""
    ex = find_child(parent, name)
    if ex:
        return {"id": ex["id"], "created": False}
    _, r = api("https://www.googleapis.com/drive/v3/files"
               "?fields=id&supportsAllDrives=true", "POST",
               {"name": name, "mimeType": "application/vnd.google-apps.folder",
                "parents": [parent]})
    return {"id": r["id"], "created": True}


def upload(folder_id, name, url):
    """Ein Aufruf pro Bild gegen den Apps-Script-Endpunkt.

    Der Endpunkt antwortet auch im Fehlerfall mit HTTP 200 und HTML, das
    "Exception" enthaelt -- deshalb wird die Antwort geprueft und der Aufrufer
    muss die Datei zusaetzlich im Zielordner verifizieren (list).
    """
    body = json.dumps({"folderId": folder_id, "name": name, "url": url}).encode()
    req = urllib.request.Request(endpoint(), data=body, method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        raw = r.read().decode("utf-8", "replace")
    if "Exception" in raw:
        raise SystemExit("Upload fehlgeschlagen: " + raw[:300])
    try:
        return json.loads(raw)
    except ValueError:
        raise SystemExit("Antwort war kein JSON: " + raw[:300])


def rename(file_id, new_name):
    _, r = api("https://www.googleapis.com/drive/v3/files/%s"
               "?fields=id,name&supportsAllDrives=true" % file_id,
               "PATCH", {"name": new_name})
    return r


def find(parent, name):
    """Unterordner suchen, ohne ihn anzulegen. Gibt None zurueck, wenn er fehlt."""
    ex = find_child(parent, name)
    return {"id": ex["id"]} if ex else None


def children(folder_id):
    """Alle Unterordner eines Ordners, neueste zuerst (Tagesordner heissen YYYY-MM-DD ...)."""
    q = (f"'{folder_id}' in parents and trashed = false "
         "and mimeType = 'application/vnd.google-apps.folder'")
    u = ("https://www.googleapis.com/drive/v3/files?q=" + urllib.parse.quote(q)
         + "&fields=files(id,name)&supportsAllDrives=true")
    _, r = api(u)
    return sorted(r.get("files", []), key=lambda x: x["name"], reverse=True)


def get(file_id, dest):
    """Datei herunterladen. Fuer Bilder und fuer locked_strings.md."""
    req = urllib.request.Request(
        "https://www.googleapis.com/drive/v3/files/%s?alt=media&supportsAllDrives=true"
        % file_id, headers={"Authorization": "Bearer " + tok()})
    with urllib.request.urlopen(req, timeout=180) as r:
        data = r.read()
    with open(dest, "wb") as f:
        f.write(data)
    return {"file": dest, "bytes": len(data)}


def put(file_id, src):
    """Inhalt einer BESTEHENDEN Drive-Datei ersetzen (z. B. flagged_for_regeneration.json).

    Geht mit dem Service-Account, weil keine neue Datei entsteht und damit kein
    Kontingent gebraucht wird -- anders als beim Anlegen (siehe upload).
    """
    with open(src, "rb") as f:
        data = f.read()
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/drive/v3/files/%s"
        "?uploadType=media&fields=id,name&supportsAllDrives=true" % file_id,
        data=data, method="PATCH",
        headers={"Authorization": "Bearer " + tok(),
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def listing(folder_id):
    q = f"'{folder_id}' in parents and trashed = false"
    u = ("https://www.googleapis.com/drive/v3/files?q=" + urllib.parse.quote(q)
         + "&fields=files(id,name,size,mimeType,modifiedTime)&supportsAllDrives=true")
    _, r = api(u)
    return sorted(r.get("files", []), key=lambda x: x["name"])


if __name__ == "__main__":
    cmd, args = sys.argv[1], sys.argv[2:]
    out = {"folder": folder, "upload": upload, "rename": rename,
           "list": listing, "find": find, "children": children,
           "get": get, "put": put}[cmd](*args)
    print(json.dumps(out, ensure_ascii=False, indent=2))
