"""Resumen de un pull request para Discord: embed con título, resumen e imagen, más el JSON adjunto.

Uso en GitHub Actions:
    python tools/discord_pr.py --event "$GITHUB_EVENT_PATH" --out pr-summary.json
Sin DISCORD_WEBHOOK_URL (o con --dry-run) solo genera el JSON y no envía nada.
DISCORD_USERNAME (opcional) es el nombre con el que publica; por defecto, el del repositorio.
"""
import argparse
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request
import uuid

# Límites de Discord para embeds.
TITLE_MAX = 256
DESC_MAX = 4096
FIELD_MAX = 1024
SUMMARY_MAX = 1500

COLORS = {"opened": 0x2ECC71, "draft": 0x95A5A6, "merged": 0x8957E5, "merged_main": 0xF1C40F,
          "closed": 0xE74C3C, "updated": 0x3498DB}
LABELS = {"opened": "🟢 PR abierto", "draft": "📝 PR en borrador", "merged": "🟣 PR fusionado",
          "merged_main": "🚀 FUSIONADO EN MAIN",
          "closed": "🔴 PR cerrado sin fusionar", "updated": "🔵 PR listo para revisión"}

IMG_RE = re.compile(r"!\[[^\]]*\]\((https?://[^)\s]+)|<img[^>]+src=[\"'](https?://[^\"']+)", re.I)
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
SUMMARY_RE = re.compile(r"^[ \t]*[-*]?[ \t]*(?:Administrative summary|Resumen(?: administrativo)?)[ \t]*:[ \t]*(\S.*)$",
                        re.I | re.M)


def cut(text, limit):
    text = (text or "").strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def status(action, pr, default_branch="main"):
    if pr.get("merged"):
        return "merged_main" if pr["base"]["ref"] == default_branch else "merged"
    if pr.get("state") == "closed":
        return "closed"
    if pr.get("draft"):
        return "draft"
    return "opened" if action in ("opened", "reopened") else "updated"


def summary_text(body):
    """Usa la línea 'Administrative summary:' de la plantilla si está llena; si no, el cuerpo del PR."""
    body = COMMENT_RE.sub("", body or "")
    m = SUMMARY_RE.search(body)
    if m:
        return cut(m.group(1), SUMMARY_MAX)
    text = IMG_RE.sub("", body)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return cut(text, SUMMARY_MAX) or "_Sin descripción._"


def first_image(body):
    m = IMG_RE.search(COMMENT_RE.sub("", body or ""))
    return (m.group(1) or m.group(2)) if m else None


def summarize(event, default_image=None):
    pr = event["pull_request"]
    body = pr.get("body") or ""
    user = pr.get("user") or {}
    merged_by = pr.get("merged_by") or {}
    repo = event.get("repository") or {}
    default_branch = repo.get("default_branch") or pr["base"]["repo"].get("default_branch") or "main"
    return {
        "schema": "axis-lab-inc/pr-summary/1",
        "repository": repo.get("full_name") or pr["base"]["repo"]["full_name"],
        "default_branch": default_branch,
        "number": pr["number"],
        "title": pr["title"],
        "url": pr["html_url"],
        "action": event.get("action"),
        "status": status(event.get("action"), pr, default_branch),
        "author": {"login": user.get("login"), "url": user.get("html_url"), "avatar": user.get("avatar_url")},
        "merged": bool(pr.get("merged")),
        "merged_by": merged_by.get("login"),
        "merge_commit": pr.get("merge_commit_sha") if pr.get("merged") else None,
        "base": pr["base"]["ref"],
        "head": pr["head"]["label"],
        "summary": summary_text(body),
        "labels": [label["name"] for label in pr.get("labels") or []],
        "commits": pr.get("commits"),
        "changed_files": pr.get("changed_files"),
        "additions": pr.get("additions"),
        "deletions": pr.get("deletions"),
        "created_at": pr.get("created_at"),
        "merged_at": pr.get("merged_at"),
        "closed_at": pr.get("closed_at"),
        "image": first_image(body) or default_image or None,
    }


def payload(s):
    fields = [
        {"name": "Estado", "value": LABELS[s["status"]], "inline": True},
        {"name": "Ramas", "value": cut(f"`{s['head']}` → `{s['base']}`", FIELD_MAX), "inline": True},
    ]
    if s["changed_files"] is not None:
        fields.append({"name": "Cambios", "inline": False, "value":
                       f"{s['commits']} commits · {s['changed_files']} archivos · +{s['additions']} / −{s['deletions']}"})
    if s["labels"]:
        fields.append({"name": "Etiquetas", "value": cut(", ".join(s["labels"]), FIELD_MAX), "inline": False})
    if s["merged"]:
        fields.append({"name": "Fusionado en", "value": f"`{s['base']}`", "inline": True})
        if s["merged_by"]:
            fields.append({"name": "Fusionado por", "value": s["merged_by"], "inline": True})
        if s["merge_commit"]:
            sha = s["merge_commit"]
            fields.append({"name": "Commit", "inline": True,
                           "value": f"[`{sha[:7]}`](https://github.com/{s['repository']}/commit/{sha})"})
    author = {k: v for k, v in {"name": s["author"]["login"], "url": s["author"]["url"],
                                "icon_url": s["author"]["avatar"]}.items() if v}
    embed = {
        "title": cut(("🚀 FUSIONADO EN MAIN · " if s["status"] == "merged_main" else "")
                     + f"#{s['number']} {s['title']}", TITLE_MAX),
        "url": s["url"],
        "description": cut(s["summary"], DESC_MAX),
        "color": COLORS[s["status"]],
        "author": author,
        "fields": fields,
        "footer": {"text": s["repository"]},
        "timestamp": s["merged_at"] or s["closed_at"] or s["created_at"],
    }
    if s["author"]["avatar"]:
        embed["thumbnail"] = {"url": s["author"]["avatar"]}
    if s["image"]:
        embed["image"] = {"url": s["image"]}
    return {
        "username": os.environ.get("DISCORD_USERNAME") or s["repository"].split("/")[-1],
        "content": content(s),
        "embeds": [{k: v for k, v in embed.items() if v}],
        # Nunca mencionar a @everyone/@here/usuarios aunque el texto del PR lo incluya.
        "allowed_mentions": {"parse": []},
    }


def content(s):
    if s["status"] == "merged_main":
        who = f" por **{s['merged_by']}**" if s["merged_by"] else ""
        return f"🚀 **FUSIONADO EN `{s['base']}`**{who} · **{s['repository']}** #{s['number']}"
    if s["status"] == "merged":
        return f"🟣 PR fusionado en `{s['base']}` · **{s['repository']}**"
    return f"{LABELS[s['status']]} en **{s['repository']}**"


def multipart(message, filename, data):
    boundary = uuid.uuid4().hex
    body = b"".join([
        (f'--{boundary}\r\nContent-Disposition: form-data; name="payload_json"\r\n'
         "Content-Type: application/json; charset=utf-8\r\n\r\n").encode()
        + json.dumps(message, ensure_ascii=False).encode("utf-8") + b"\r\n",
        (f'--{boundary}\r\nContent-Disposition: form-data; name="files[0]"; filename="{filename}"\r\n'
         "Content-Type: application/json; charset=utf-8\r\n\r\n").encode() + data + b"\r\n",
        f"--{boundary}--\r\n".encode(),
    ])
    return body, f"multipart/form-data; boundary={boundary}"


def send(url, message, filename, data):
    body, ctype = multipart(message, filename, data)
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(url + sep + "wait=true", data=body, method="POST",
                                 headers={"Content-Type": ctype, "User-Agent": "axis-ideas-lab-discord-notify/1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


def main(argv=None):
    ap = argparse.ArgumentParser(description="Envía a Discord el resumen de un pull request.")
    ap.add_argument("--event", required=True, help="JSON del evento pull_request")
    ap.add_argument("--out", default="pr-summary.json", help="dónde guardar el resumen JSON")
    ap.add_argument("--dry-run", action="store_true", help="no enviar, solo imprimir el mensaje")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # utf-8-sig: acepta el evento con o sin BOM (p. ej. guardado desde Windows).
    event = json.loads(pathlib.Path(a.event).read_text(encoding="utf-8-sig"))
    s = summarize(event, os.environ.get("DISCORD_PR_IMAGE_URL") or None)
    data = json.dumps(s, ensure_ascii=False, indent=2).encode("utf-8")
    pathlib.Path(a.out).write_bytes(data)
    message = payload(s)
    url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if a.dry_run or not url:
        if not url and not a.dry_run:
            print("::notice::DISCORD_WEBHOOK_URL no está configurado; no se envía nada.")
        print(json.dumps(message, ensure_ascii=False, indent=2))
        return 0
    try:
        code = send(url, message, f"pr-{s['number']}.json", data)
    except urllib.error.HTTPError as e:
        print(f"::error::Discord respondió {e.code}: {e.read()[:300].decode('utf-8', 'replace')}")
        return 1
    print(f"Enviado a Discord (HTTP {code}): PR #{s['number']} {s['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
