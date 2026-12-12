import os, re, sys, time, requests

KEY = os.environ["GEMINI_API_KEY"]
MODELLE = ["gemini-3.5-flash-lite", "gemini-3-flash-preview", "gemini-2.5-flash-lite"]


def ask(rolle, prompt, max_tokens):
    body = {
        "systemInstruction": {"parts": [{"text": rolle}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"maxOutputTokens": max_tokens},
    }
    for modell in MODELLE:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{modell}:generateContent"
        for _ in range(3):
            r = requests.post(url, headers={"x-goog-api-key": KEY}, json=body, timeout=120)
            if r.status_code == 429:
                print(f"{modell}: Limit erreicht, warte 30 Sekunden ...")
                time.sleep(30)
                continue
            break
        if r.status_code == 404:
            print(f"{modell}: nicht gefunden, versuche das nächste Modell")
            continue
        if r.ok:
            return r.json()["candidates"][0]["content"]["parts"][0]["text"]
        print(modell, "Fehler:", r.status_code, r.text[:300])
    sys.exit("Kein Modell hat geantwortet. Siehe Meldungen oben.")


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
    "CSS und JavaScript, ohne externe Dateien oder Bibliotheken. Regeln: "
    "Nutze nur eine Schriftfamilie (system-ui). Jede Überschrift und jeder Text steht "
    "genau einmal, nichts darf sich überlappen. Der Startbereich ist höchstens 70vh hoch. "
    "Alle Abschnitte enthalten echte deutsche Beispieltexte, keine Platzhalter. "
    "Guter Kontrast, saubere Abstände, responsive für das Handy. "
    "Antworte NUR mit dem Code.",
    f"Aufgabe: {aufgabe}\n\nPlan:\n{plan}", 8192))

# Agent 3: Prüfer
check = ask(
    "Du bist Prüfer. Prüfe den HTML-Code nach dieser Liste: kaputte Tags, doppelte "
    "oder überlappende Texte, zu große leere Flächen, schlechter Kontrast, "
    "Platzhaltertexte, fehlende Abschnitte, Darstellung auf dem Handy. Passt alles, "
    "antworte nur mit dem Wort OK. Sonst antworte NUR mit dem vollständigen "
    "korrigierten Code.",
    code, 8192)
if not check.strip().upper().startswith("OK"):
    code = clean(check)

kurz = aufgabe.lower()
for a, b in {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}.items():
    kurz = kurz.replace(a, b)
name = re.sub(r"[^a-z0-9]+", "-", kurz).strip("-")[:30] or "seite"
ordner = f"sites/{name}"
os.makedirs(ordner, exist_ok=True)
with open(f"{ordner}/index.html", "w", encoding="utf-8") as f:
    f.write(code)
print("Fertig:", ordner)
