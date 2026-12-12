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


def ersetze_umlaute(text):
    for a, b in {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}.items():
        text = text.replace(a, b)
    return text


def feld(name):
    return os.environ.get(name, "").strip()[:1500]


name = feld("F_NAME")
if not name:
    sys.exit("Es fehlt der Name des Ladens.")

angaben = {
    "Name": name,
    "Art": feld("F_ART"),
    "Adresse": feld("F_ADRESSE"),
    "Kontakt": feld("F_KONTAKT"),
    "Öffnungszeiten": feld("F_OEFFNUNGSZEITEN"),
    "Angebot/Speisekarte": feld("F_ANGEBOT"),
    "Bewertungen": feld("F_BEWERTUNGEN"),
    "Stilwünsche": feld("F_STIL"),
}
daten = "\n".join(f"{k}: {v}" for k, v in angaben.items() if v)
if not angaben["Bewertungen"]:
    daten += "\nBewertungen: KEINE (zeige keinen Bewertungsabschnitt)"

# Agent 1: Planer
plan = ask(
    "Du bist Planer für Websites. Antworte auf Deutsch in höchstens 120 Wörtern: "
    "Abschnitte (nur solche, für die Angaben vorliegen), Farben, Stil.",
    daten, 400)

# Agent 2: Programmierer
code = clean(ask(
    "Du bist Programmierer. Schreibe EINE vollständige index.html mit eingebettetem "
    "CSS und JavaScript, ohne externe Dateien oder Bibliotheken. Verwende "
    "AUSSCHLIESSLICH die gelieferten Angaben. Erfinde nichts: keine Adressen, "
    "Telefonnummern, Preise, Öffnungszeiten, Gerichte oder Bewertungen. Fehlt eine "
    "Angabe, lass den Abschnitt weg. Bewertungen nur, wenn sie in den Angaben stehen. "
    "Regeln: Nur eine Schriftfamilie (system-ui). Jede Überschrift und jeder Text "
    "steht genau einmal, nichts überlappt. Der Startbereich ist höchstens 70vh hoch. "
    "Guter Kontrast, saubere Abstände, responsive für das Handy. Im Footer stehen "
    "Links zu Impressum und Datenschutz, mit je einem kurzen Abschnitt, der sagt, "
    "dass der Betreiber die Angaben ergänzen muss. Antworte NUR mit dem Code.",
    f"Angaben:\n{daten}\n\nPlan:\n{plan}", 8192))

# Agent 3: Prüfer
check = ask(
    "Du bist Prüfer. Prüfe den HTML-Code nach dieser Liste: kaputte Tags, doppelte "
    "oder überlappende Texte, zu große leere Flächen, schlechter Kontrast, "
    "erfundene Angaben, die NICHT in den Angaben stehen, fehlende Abschnitte, "
    "Darstellung auf dem Handy. Passt alles, antworte nur mit dem Wort OK. Sonst "
    "antworte NUR mit dem vollständigen korrigierten Code.",
    f"Angaben:\n{daten}\n\nCode:\n{code}", 8192)
if not check.strip().upper().startswith("OK"):
    code = clean(check)

ordner = re.sub(r"[^a-z0-9-]", "", feld("F_ORDNER").lower())[:50]
if not ordner:
    kurz = re.sub(r"[^a-z0-9]+", "-", ersetze_umlaute(name.lower())).strip("-")[:30]
    ordner = (kurz or "seite") + "-" + time.strftime("%d%H%M")
pfad = f"sites/{ordner}"
os.makedirs(pfad, exist_ok=True)
with open(f"{pfad}/index.html", "w", encoding="utf-8") as f:
    f.write(code)
print("Fertig:", pfad)
