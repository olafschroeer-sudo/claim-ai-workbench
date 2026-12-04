import os
import re
import time
from typing import List, Tuple

from fastapi import HTTPException
from google import genai
from google.genai import types

from app.knowledge_base import AVB_KNOWLEDGE_BASE
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    GovernanceTelemetry,
    LLMClaimExtraction,
)

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
FALLBACK_MODELS = [
    m.strip()
    for m in os.getenv("GEMINI_FALLBACK_MODELS", "gemini-3.5-flash").split(",")
    if m.strip()
]


def mask_pii(text: str) -> Tuple[str, List[str]]:
    """
    Deterministischer Privacy-by-Design-Filter vor der Übergabe an externe LLM-APIs.
    Ersetzt IBANs, Kfz-Kennzeichen, Adressen und Personennamen durch Platzhalter.
    """
    masked = text
    redaction_log: List[str] = []

    # 1. Deutsche IBANs
    iban_pattern = r"\bDE\d{2}(?:\s?\d{4}){4}\s?\d{2}\b"
    ibans = re.findall(iban_pattern, masked)
    for idx, val in enumerate(ibans, 1):
        masked = masked.replace(val, f"[IBAN_{idx}]")
        redaction_log.append(f"IBAN maskiert -> [IBAN_{idx}]")

    # 2. Deutsche Kfz-Kennzeichen (z. B. K-MW 4092, BM-RT 771)
    plate_pattern = r"\b[A-ZÄÖÜ]{1,3}-[A-Z]{1,2}\s?\d{1,4}[EH]?\b"
    plates = re.findall(plate_pattern, masked)
    for idx, val in enumerate(plates, 1):
        masked = masked.replace(val, f"[KENNZEICHEN_{idx}]")
        redaction_log.append(f"Kfz-Kennzeichen '{val}' -> [KENNZEICHEN_{idx}]")

    # 3. Straßenadressen mit deutscher PLZ (z. B. Birkenweg 14, 50935 Köln)
    addr_pattern = r"\b[A-ZÄÖÜ][a-zäöüß]+(?:straße|str\.|weg|platz|allee)\s+\d+[a-z]?(?:,\s*\d{5}\s+[A-ZÄÖÜ][a-zäöüß]+)?\b"
    addrs = re.findall(addr_pattern, masked)
    for idx, val in enumerate(addrs, 1):
        masked = masked.replace(val, f"[ADRESSE_{idx}]")
        redaction_log.append(f"Adresse maskiert -> [ADRESSE_{idx}]")

    # 4. Typische Namensnennungen ("hier ist Vorname Nachname", "Grüßen, Vorname und Vorname Nachname")
    name_intro_pattern = r"(?<=hier ist\s)[A-ZÄÖÜ][a-zäöüß]+\s+[A-ZÄÖÜ][a-zäöüß]+"
    for idx, match in enumerate(re.findall(name_intro_pattern, masked), 1):
        masked = masked.replace(match, f"[KUNDE_{idx}]")
        redaction_log.append(f"Personenname maskiert -> [KUNDE_{idx}]")

    signoff_pattern = r"(?<=Grüßen,\s)[A-ZÄÖÜ][a-zäöüß]+(?:\s+und\s+[A-ZÄÖÜ][a-zäöüß]+)?\s+[A-ZÄÖÜ][a-zäöüß]+"
    for idx, match in enumerate(re.findall(signoff_pattern, masked), 1):
        masked = masked.replace(match, f"[VERSICHERUNGSNEHMER_{idx}]")
        redaction_log.append(f"Signatur-Name maskiert -> [VERSICHERUNGSNEHMER_{idx}]")

    return masked, redaction_log


def apply_deterministic_rules(
    extraction: LLMClaimExtraction,
    strict_grounding: bool,
    pii_masked: bool,
) -> Tuple[str, str, str, List[str], bool, str, List[str]]:
    """
    Trennt die LLM-Analyse strikt von verbindlichen Geschäfts- und Governance-Regeln.
    Gibt Routing-Entscheidung, Badge-Farbe, Begründung, angewandte Regeln, HITL-Flag,
    EU-AI-Act-Einstufung und Governance-Hinweise zurück.
    """
    applied_rules: List[str] = []
    governance_notes: List[str] = []

    if pii_masked:
        governance_notes.append("DSGVO / Privacy-by-Design: Personenbezogene Daten wurden vor API-Transfer pseudonymisiert.")
    else:
        governance_notes.append("WARNUNG: PII-Maskierung deaktiviert – im Produktivbetrieb nur mit AVV / Zero-Data-Retention zulässig.")

    if strict_grounding:
        governance_notes.append(f"RAG-Grounding aktiv: Deckungsaussage auf '{extraction.avb_referenz_paragraph}' verankert.")

    # Regel 1: Personenschaden hat höchste Eskalationspriorität (AKB § 15)
    if extraction.personenschaden_indikator:
        applied_rules.append("REGEL-01 (AKB § 15): Personenschaden-Indikator erkannt -> Dunkelverarbeitung gesperrt.")
        governance_notes.append("EU AI Act / Compliance: Verarbeitung sensibler Gesundheitsdaten erfordert zwingend menschliche Fachprüfung (HITL).")
        return (
            "ESKALATION: PERSONENSCHADEN",
            "red",
            f"Sofortige Aussteuerung an Spezialisten-Team Personenschaden ({extraction.personenschaden_details}).",
            applied_rules,
            True,
            "Erhöhte Sorgfaltspflicht (Gesundheitsdaten / Personenschaden)",
            governance_notes,
        )

    # Regel 2: Obliegenheitsverletzung oder kritische Deckungseinschätzung
    if (
        extraction.obliegenheitsverletzung_indikator
        or extraction.deckungs_einschaetzung != "Gedeckt (Vorprüfung positiv)"
    ):
        applied_rules.append("REGEL-02 (Governance): Potenzielle Obliegenheitsverletzung / Deckungsvorbehalt -> Vier-Augen-Prinzip.")
        governance_notes.append("EU AI Act Art. 14: Leistungsablehnungen oder Quotelungen dürfen nicht vollautomatisiert durch KI erfolgen.")
        return (
            "DECKUNGSPRÜFUNG / SPEZIALIST",
            "amber",
            "Manuelle Deckungsprüfung erforderlich: Hinweise auf Obliegenheitsverletzung oder klärungsbedürftigen Sachverhalt.",
            applied_rules,
            True,
            "Transparenz- & Vier-Augen-Prinzip (Kein automatisierter Ausschluss)",
            governance_notes,
        )

    # Regel 3: Großschadengrenze Industrie / Sach (> 25.000 EUR)
    if extraction.geschaetzte_schadenhoehe_eur > 25000.0:
        applied_rules.append(
            f"REGEL-03 (Großschaden): Schadenhöhe ({extraction.geschaetzte_schadenhoehe_eur:,.2f} EUR) > 25.000 EUR -> Sachverständiger."
        )
        governance_notes.append("Kompetenzgrenze überschritten: Automatische Beauftragung eines Havariekommissars / Regulierers empfohlen.")
        return (
            "DECKUNGSPRÜFUNG / SPEZIALIST",
            "amber",
            "Großschaden-Schwelle überschritten: Freigabe durch Senior-Regulierer / Sachverständigen erforderlich.",
            applied_rules,
            True,
            "Geringes Risiko (Assistenzsystem mit Kompetenzschwelle)",
            governance_notes,
        )

    # Regel 4: Fast-Track-Limit (2.500 EUR gem. VGB § 8)
    if extraction.geschaetzte_schadenhoehe_eur > 2500.0:
        applied_rules.append(
            f"REGEL-04 (VGB § 8): Schadenhöhe ({extraction.geschaetzte_schadenhoehe_eur:,.2f} EUR) übersteigt Fast-Track-Limit (2.500 EUR)."
        )
        return (
            "DECKUNGSPRÜFUNG / SPEZIALIST",
            "amber",
            "Fast-Track-Limit von 2.500 EUR überschritten – Übergabe an Sachbearbeitung zur Belegprüfung.",
            applied_rules,
            True,
            "Geringes Risiko (Schwellenwert-Routing)",
            governance_notes,
        )

    # Regel 5: Modell-Konfidenz prüfen
    if extraction.konfidenz_score < 0.80:
        applied_rules.append(
            f"REGEL-05 (Quality Gate): Konfidenz-Score ({extraction.konfidenz_score:.2f}) < 0.80 -> Manuelle Nachbearbeitung."
        )
        return (
            "DECKUNGSPRÜFUNG / SPEZIALIST",
            "amber",
            "Extraktionssicherheit unter Schwellenwert – manuelle Vervollständigung erforderlich.",
            applied_rules,
            True,
            "Geringes Risiko (Confidence-Fallback)",
            governance_notes,
        )

    # Alle Checks bestanden -> Dunkelverarbeitung / Fast-Track
    applied_rules.append("REGEL-06 (VGB § 8): Alle Fast-Track-Kriterien erfüllt (< 2.500 EUR, keine Ausschlüsse, hohe Konfidenz).")
    governance_notes.append("Audit-Trail: Vollständige Entscheidungsbegründung inkl. AVB-Referenz wird im Kernsystem (z. B. Guidewire/SAP) archiviert.")
    return (
        "DUNKELVERARBEITUNG / FAST-TRACK",
        "green",
        "Schadenfall erfüllt alle Kriterien für automatisierte Schnellregulierung und Auszahlungsfreigabe.",
        applied_rules,
        False,
        "Minimales Risiko (Stichproben-Audit im Nachgang)",
        governance_notes,
    )


def run_claim_pipeline(request: AnalyzeRequest) -> AnalyzeResponse:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY ist nicht in der Server-Umgebung (.env) konfiguriert.",
        )

    # 1. Optionales PII-Masking
    if request.enable_pii_masking:
        processed_text, redaction_log = mask_pii(request.raw_text)
    else:
        processed_text = request.raw_text
        redaction_log = []

    # 2. System-Prompt & Structured Output Call mit Model-Fallback
    grounding_instruction = (
        "Nutze AUSSCHLIESSLICH die folgenden Muster-Bedingungswerke (AVB) für deine Deckungsprüfung "
        "und zitiere den exakten Paragrafen:\n" + AVB_KNOWLEDGE_BASE
        if request.strict_grounding
        else "Bewerte den Schadenfall nach allgemeinen versicherungsfachlichen Maßstäben unter Einbezug der AVB:\n"
        + AVB_KNOWLEDGE_BASE
    )

    system_prompt = (
        "Du bist ein Senior-Schadenanalyst und KI-Architektur-Assistent für einen großen deutschen "
        "Versicherungskonzern (Privat-, Firmen- und Industrieversicherung). "
        "Analysiere die folgende unstrukturierte Schadenmeldung präzise, objektiv und ohne Spekulationen. "
        "Achte besonders auf versteckte Hinweise zu Personenschäden (z. B. Nackenschmerzen, Schwindel) "
        "sowie auf mögliche Obliegenheitsverletzungen (z. B. deaktivierte Warnsysteme, grobe Fahrlässigkeit).\n\n"
        f"{grounding_instruction}"
    )

    # Primärmodell bei kurzzeitigen 503-Spitzen zweimal wiederholen, danach auf 3.5-flash ausweichen
    attempt_plan = [
        (MODEL_NAME, 0.8),
        (MODEL_NAME, 1.8),
        *[(m, 1.0) for m in FALLBACK_MODELS if m != MODEL_NAME],
    ]
    client = genai.Client(api_key=api_key)

    start_time = time.perf_counter()
    response = None
    active_model = MODEL_NAME
    attempt_errors: List[str] = []

    for idx, (candidate, wait_sec) in enumerate(attempt_plan):
        try:
            response = client.models.generate_content(
                model=candidate,
                contents=f"Schadenmeldung zur Analyse:\n\n{processed_text}",
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=LLMClaimExtraction,
                    temperature=0.1,
                ),
            )
            active_model = candidate
            break
        except Exception as exc:
            err_msg = str(exc)
            attempt_errors.append(f"{candidate}: {err_msg}")
            is_transient = any(
                code in err_msg for code in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "404", "NOT_FOUND")
            )
            if is_transient and idx < len(attempt_plan) - 1:
                time.sleep(wait_sec)
                continue
            raise HTTPException(
                status_code=502,
                detail=f"Gemini-Anfrage nach {idx + 1} Versuchen fehlgeschlagen ({' | '.join(attempt_errors)})",
            ) from exc

    latency_ms = int((time.perf_counter() - start_time) * 1000)

    if not response or not response.parsed:
        raise HTTPException(
            status_code=502,
            detail="Das Sprachmodell konnte keine schemakonforme Struktur erzeugen.",
        )

    extraction: LLMClaimExtraction = response.parsed

    usage = response.usage_metadata
    input_tokens = getattr(usage, "prompt_token_count", 0) or 0
    output_tokens = getattr(usage, "candidates_token_count", 0) or 0
    estimated_cost_cent = round(((input_tokens * 0.075) + (output_tokens * 0.30)) / 1_000_000 * 92, 4)

    # 3. Deterministische Regel-Engine anwenden
    (
        routing_decision,
        badge_color,
        routing_reason,
        applied_rules,
        hitl_required,
        ai_act_level,
        governance_notes,
    ) = apply_deterministic_rules(
        extraction=extraction,
        strict_grounding=request.strict_grounding,
        pii_masked=request.enable_pii_masking,
    )

    if active_model != MODEL_NAME:
        governance_notes.append(
            f"Resilienz-Routing: Primärmodell '{MODEL_NAME}' ausgelastet – automatisches Fallback auf '{active_model}'."
        )

    telemetry = GovernanceTelemetry(
        model_used=active_model,
        latency_ms=latency_ms,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        estimated_cost_cent=estimated_cost_cent,
        pii_masked_count=len(redaction_log),
        pii_redaction_log=redaction_log,
        masked_text_preview=processed_text,
        eu_ai_act_risk_level=ai_act_level,
        human_in_the_loop_required=hitl_required,
        governance_notes=governance_notes,
    )

    return AnalyzeResponse(
        routing_decision=routing_decision,
        routing_badge_color=badge_color,
        routing_reason=routing_reason,
        applied_business_rules=applied_rules,
        extraction=extraction,
        telemetry=telemetry,
    )

