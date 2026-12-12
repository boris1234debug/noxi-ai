"""Erzeugt eine Übersicht aller Websites mit anklickbaren Links.

Ergebnis:
  sites/README.md  -> wird auf GitHub unter der Ordnerliste angezeigt
  sites/index.html -> Übersichtsseite, erreichbar über GitHub Pages
  .nojekyll        -> sagt GitHub Pages, dass es die Dateien unverändert ausliefern soll
"""
import html, os, re

repo = os.environ.get("GITHUB_REPOSITORY", "boris1234debug/noxi-ai")
besitzer, repo_name = repo.split("/", 1)
BASIS = f"https://{besitzer.lower()}.github.io/{repo_name}/sites"


def titel(ordner):
    try:
        with open(f"sites/{ordner}/index.html", encoding="utf-8") as f:
            m = re.search(r"<title>(.*?)</title>", f.read(), re.S | re.I)
        if m and m.group(1).strip():
            return " ".join(html.unescape(m.group(1)).split())
    except OSError:
        pass
    return ordner


def md_text(text):
    for zeichen in "\\[]|`*_":
        text = text.replace(zeichen, "\\" + zeichen)
    return text


if not os.path.isdir("sites"):
    raise SystemExit("Es gibt noch keinen Ordner 'sites'.")

seiten = sorted(o for o in os.listdir("sites")
                if os.path.isfile(f"sites/{o}/index.html"))

# README.md: Links mit vollständiger Adresse
zeilen = [
    "# Websites",
    "",
    "Klicke auf einen Link, um die Website zu öffnen.",
    "",
]
if seiten:
    for o in seiten:
        zeilen.append(f"- [{md_text(titel(o))}]({BASIS}/{o}/) (Ordner `{o}`)")
else:
    zeilen.append("Noch keine Websites vorhanden.")
zeilen += [
    "",
    "Zeigt ein Link „404“, ist GitHub Pages noch nicht aktiviert "
    "(Settings → Pages → Branch `main`, Ordner `/ (root)`) "
    "oder die Seite wird gerade veröffentlicht (dauert ca. 1 Minute).",
    "",
]
with open("sites/README.md", "w", encoding="utf-8") as f:
    f.write("\n".join(zeilen))

# index.html: Übersichtsseite mit relativen Links
karten = "\n".join(
    f'    <li><a href="{html.escape(o, quote=True)}/">{html.escape(titel(o))}</a></li>'
    for o in seiten
) or "    <li>Noch keine Websites vorhanden.</li>"
seite = f"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Alle Websites</title>
  <style>
    body {{ margin: 0; font-family: system-ui, sans-serif; background: #0f0f1a; color: #fff; }}
    main {{ max-width: 640px; margin: 0 auto; padding: 48px 20px; }}
    h1 {{ color: #8b7cff; }}
    ul {{ list-style: none; padding: 0; }}
    li {{ margin: 12px 0; }}
    a {{ display: block; padding: 14px 18px; background: #1b1b2e; color: #fff;
        border-radius: 8px; text-decoration: none; }}
    a:hover {{ background: #8b7cff; }}
  </style>
</head>
<body>
  <main>
    <h1>Alle Websites</h1>
    <ul>
{karten}
    </ul>
  </main>
</body>
</html>
"""
with open("sites/index.html", "w", encoding="utf-8") as f:
    f.write(seite)

# Jekyll abschalten (schneller, Dateien kommen unverändert an)
open(".nojekyll", "a").close()

print(f"Übersicht erstellt: {len(seiten)} Website(n), Basis {BASIS}")
