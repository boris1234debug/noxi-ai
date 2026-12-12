import os, re, sys, time, requests

KEY = os.environ["GEMINI_API_KEY"]
MODEL = "gemini-2.5-flash"  # falls Fehler: aktuellen Namen in Google AI Studio nachsehen
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"


def ask(rolle, prompt, max_tokens):
    body = {
        "systemInstruction": {"parts": [{"text": rolle}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": max_tokens},
    }
    for _ in range(4):
        r = requests.post(URL, headers={"x-goog-api-key": KEY}, json=body, timeout=120)
        if r.status_code == 429:
            print("Gratis-Limit erreicht, warte 30 Sekunden ...")
            time.sleep(30)
            continue
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    sys.exit("Gratis-Limit dauerhaft erreicht. Versuche es später nochmal.")


def clean(text):
    m = re.search(r"```(?:html)?\s*(.*?)```", text, re.S)
    if m:
        return m.group(1).strip()
    return re.sub(r"^```(?:html)?\s*", "", text.strip())


aufgabe = sys.argv[1]

# Agent 1: Planer
plan = ask(
    "Du bist Planer für Websites. Hat die Aufgabe nichts mit dem Erstellen einer "
    "Website zu tun, antworte nur mit KEINE_WEBSITE. Sonst antworte auf Deutsch in "
    "höchstens 150 Wörtern: Abschnitte, Farben, Stil.",
    aufgabe, 500)
if "KEINE_WEBSITE" in plan:
    sys.exit("Noxi AI baut nur Websites.")

# Agent 2: Programmierer
code = clean(ask(
    "Du bist Programmierer. Schreibe EINE vollständige index.html mit eingebettetem "
    "CSS und JavaScript. Responsive, modernes Design, keine externen Dateien oder "
    "Bibliotheken. Antworte NUR mit dem Code.",
    f"Aufgabe: {aufgabe}\n\nPlan:\n{plan}", 8192))

# Agent 3: Prüfer
check = ask(
    "Du bist Prüfer. Prüfe den HTML-Code auf Fehler (kaputte Tags, fehlende Teile, "
    "Darstellung auf dem Handy). Passt alles, antworte nur mit dem Wort OK. Sonst "
    "antworte NUR mit dem vollständigen korrigierten Code.",
    code, 8192)
if not check.strip().upper().startswith("OK"):
    code = clean(check)

name = re.sub(r"[^a-z0-9]+", "-", aufgabe.lower()).strip("-")[:30] or "seite"
ordner = f"sites/{name}"
os.makedirs(ordner, exist_ok=True)
with open(f"{ordner}/index.html", "w", encoding="utf-8") as f:
    f.write(code)
print("Fertig:", ordner)
