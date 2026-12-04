from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    scenario_id: Optional[str] = Field(default=None, description="Optionale ID eines vordefinierten Szenarios")
    raw_text: str = Field(..., min_length=15, description="Unstrukturierter Schadenmeldungstext")
    enable_pii_masking: bool = Field(default=True, description="PII-Daten vor LLM-Call maskieren")
    strict_grounding: bool = Field(default=True, description="Strikter Abgleich mit AVB-Bedingungswerk")


class LLMClaimExtraction(BaseModel):
    sparte: Literal["Kfz", "Wohngebäude", "Industrie / Transport", "Sonstige"] = Field(
        description="Erkannte Versicherungssparte"
    )
    policen_nummer: str = Field(
        description="Extrahierte Policen- oder Vertragsnummer, falls vorhanden, sonst 'Nicht angegeben'"
    )
    schaden_datum_ort: str = Field(
        description="Zeitpunkt und Ort/Relation des Schadenereignisses"
    )
    schaden_ursache: str = Field(
        description="Kompakte fachliche Zusammenfassung des Schadenhergangs"
    )
    beteiligte: List[str] = Field(
        description="Beteiligte Parteien, Dienstleister oder Zeugen (anonymisierte Rollen/Bezeichnungen beibehalten)"
    )
    geschaetzte_schadenhoehe_eur: float = Field(
        description="Summierte geschätzte oder belegte Schadenhöhe in EUR (0.0 falls nicht bezifferbar)"
    )
    personenschaden_indikator: bool = Field(
        description="True, wenn körperliche Beschwerden, Verletzungen oder Arztbesuche erwähnt werden"
    )
    personenschaden_details: str = Field(
        description="Konkrete Textindikatoren für Personenschäden oder 'Keine Hinweise'"
    )
    obliegenheitsverletzung_indikator: bool = Field(
        description="True, wenn Hinweise auf grobe Fahrlässigkeit, Manipulation oder Pflichtverletzung vorliegen"
    )
    plausibilitaets_hinweise: List[str] = Field(
        description="Neutrale Prüfhinweise zu Plausibilität, fehlenden Unterlagen oder Betrugsindikatoren"
    )
    avb_referenz_paragraph: str = Field(
        description="Maßgeblicher Paragraf aus den hinterlegten Muster-AVB (z. B. 'AVB-KFZ § 15')"
    )
    avb_zitat_beleg: str = Field(
        description="Kurzes wörtliches Zitat oder Kernsatz aus dem AVB-Snippet als Grounding-Beleg"
    )
    deckungs_einschaetzung: Literal[
        "Gedeckt (Vorprüfung positiv)",
        "Prüfung erforderlich",
        "Kritisch / Ausschluss-Indikator",
    ] = Field(description="Fachliche Vorbewertung der Deckung")
    fachliche_begruendung: str = Field(
        description="Management-taugliche Begründung der Deckungseinschätzung in 2-3 Sätzen"
    )
    konfidenz_score: float = Field(
        ge=0.0, le=1.0, description="Selbsteinschätzung der Extraktionssicherheit (0.0 bis 1.0)"
    )


class GovernanceTelemetry(BaseModel):
    model_used: str
    latency_ms: int
    input_tokens: int
    output_tokens: int
    estimated_cost_cent: float
    pii_masked_count: int
    pii_redaction_log: List[str]
    masked_text_preview: str
    eu_ai_act_risk_level: str
    human_in_the_loop_required: bool
    governance_notes: List[str]


class AnalyzeResponse(BaseModel):
    routing_decision: Literal[
        "DUNKELVERARBEITUNG / FAST-TRACK",
        "ESKALATION: PERSONENSCHADEN",
        "DECKUNGSPRÜFUNG / SPEZIALIST",
    ]
    routing_badge_color: Literal["green", "red", "amber"]
    routing_reason: str
    applied_business_rules: List[str]
    extraction: LLMClaimExtraction
    telemetry: GovernanceTelemetry
    