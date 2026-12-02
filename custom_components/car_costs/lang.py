"""Texts Home Assistant shows or sends from Python, in Home Assistant's own language.

The languages are those of ``LANGS``; any other one gets English. (Entity names, services and the
setup screens are translated by Home Assistant itself, from ``translations/``.)
"""

from __future__ import annotations

from homeassistant.core import HomeAssistant

LANGS = ("en", "it", "de", "cs")

TEXTS: dict[str, dict[str, str]] = {
    "en": {
        "app_name": "Car Costs",
        "request": "New phone “{name}” wants access – code {code}",
        "accept": "Accept",
        "reject": "Reject",
        "open_panel": "Open the Car Costs panel",
        "phone_linked": "Phone linked: {name} ({label})",
        "phone": "Phone",
        "car_not_found": "Car Costs: car not found.",
        "missing_file": "Missing file",
        "file_too_large": "File too large",
        "file_not_allowed": "File not allowed or missing: {path}",
        "ai_missing": "AI Task is not set up. Add an AI integration (OpenAI, Google Gemini, "
        "Anthropic, Ollama with a vision model…) and choose it in the Car Costs options.",
        "ai_no_data": "The AI did not return structured data",
    },
    "it": {
        "app_name": "Costi Auto",
        "request": "Nuovo telefono «{name}» vuole accedere – codice {code}",
        "accept": "Accetta",
        "reject": "Rifiuta",
        "open_panel": "Apri il pannello Costi Auto",
        "phone_linked": "Telefono collegato: {name} ({label})",
        "phone": "Telefono",
        "car_not_found": "Costi Auto: auto non trovata.",
        "missing_file": "Manca il file",
        "file_too_large": "File troppo grande",
        "file_not_allowed": "File non consentito o mancante: {path}",
        "ai_missing": "AI Task non è configurata. Aggiungi un'integrazione AI (OpenAI, Google "
        "Gemini, Anthropic, Ollama con un modello vision…) e scegliela nelle opzioni di Car Costs.",
        "ai_no_data": "L'AI non ha restituito dati strutturati",
    },
    "de": {
        "app_name": "Autokosten",
        "request": "Neues Handy „{name}“ möchte zugreifen – Code {code}",
        "accept": "Annehmen",
        "reject": "Ablehnen",
        "open_panel": "Panel Autokosten öffnen",
        "phone_linked": "Handy verbunden: {name} ({label})",
        "phone": "Handy",
        "car_not_found": "Autokosten: Auto nicht gefunden.",
        "missing_file": "Datei fehlt",
        "file_too_large": "Datei zu groß",
        "file_not_allowed": "Datei nicht erlaubt oder nicht vorhanden: {path}",
        "ai_missing": "AI Task ist nicht eingerichtet. Füge eine KI-Integration hinzu (OpenAI, "
        "Google Gemini, Anthropic, Ollama mit Vision-Modell…) und wähle sie in den "
        "Car-Costs-Optionen.",
        "ai_no_data": "Die KI hat keine strukturierten Daten geliefert",
    },
    "cs": {
        "app_name": "Náklady na auto",
        "request": "Nový telefon „{name}“ žádá o přístup – kód {code}",
        "accept": "Přijmout",
        "reject": "Odmítnout",
        "open_panel": "Otevřít panel Náklady na auto",
        "phone_linked": "Telefon připojen: {name} ({label})",
        "phone": "Telefon",
        "car_not_found": "Náklady na auto: auto nenalezeno.",
        "missing_file": "Chybí soubor",
        "file_too_large": "Soubor je příliš velký",
        "file_not_allowed": "Soubor není povolen nebo chybí: {path}",
        "ai_missing": "AI Task není nastaven. Přidejte integraci AI (OpenAI, Google Gemini, "
        "Anthropic, Ollama s vision modelem…) a vyberte ji v možnostech Car Costs.",
        "ai_no_data": "AI nevrátila strukturovaná data",
    },
}


def language(hass: HomeAssistant) -> str:
    """Home Assistant's language (Settings → System → General), or English."""
    code = (hass.config.language or "en")[:2].lower()
    return code if code in LANGS else "en"


def text(hass: HomeAssistant, key: str, **values: str) -> str:
    return TEXTS[language(hass)][key].format(**values)
