"""
bivec_psychometrics.catalog: Canonical BIVEC Open Lab catalog, APA 7 citations,
CEISH/IRB ethics snippets, COPE/ICMJE transparency statement, and 22-jurisdiction crisis lines.
"""
from __future__ import annotations

import importlib.resources as res
import json
from functools import lru_cache
from typing import Any, Dict, List


@lru_cache(maxsize=1)
def list_instruments(include_planned: bool = False) -> List[Dict[str, Any]]:
    data_file = res.files("bivec_psychometrics.data").joinpath("instruments.json")
    raw = json.loads(data_file.read_text(encoding="utf-8"))
    items = raw.get("instruments", []) if isinstance(raw, dict) else raw
    if include_planned:
        return items
    return [i for i in items if i.get("status") == "active"]


@lru_cache(maxsize=1)
def get_crisis_lines() -> Dict[str, Any]:
    data_file = res.files("bivec_psychometrics.data").joinpath("crisis_lines.json")
    return json.loads(data_file.read_text(encoding="utf-8"))


def get_apa7_and_ethics(instrument_id: str) -> Dict[str, Any]:
    """Return verified APA 7 citation, primary scale references, CEISH/IRB snippet, and COPE/ICMJE notice."""
    key = instrument_id.strip().lower()
    if key in ("bf-es", "bf-es-1.3", "big-five", "ipip-neo-120", "bivec-mt-01"):
        return {
            "instrument_id": "bf-es-1.3",
            "doi": "10.5281/zenodo.25072172",
            "apa7_bivec": "Imbaquingo Castro, J. A. (2026). Test de Personalidad Big Five (BF-ES): Manual del Cuestionario de los Cinco Factores (30 Facetas · IPIP-NEO-120). Edición Hispanohablante (Versión 1.3.0, pp. 1–39). BIVEC Open Lab. https://doi.org/10.5281/zenodo.25072172",
            "apa7_primary_sources": [
                "Johnson, J. A. (2014). Measuring thirty facets of the Five Factor Model with a 120-item public domain inventory: Development of the IPIP-NEO-120. Journal of Research in Personality, 51, 78–89. https://doi.org/10.1016/j.jrp.2014.05.003",
                "Goldberg, L. R., Johnson, J. A., Eber, H. W., Hogan, R., Ashton, M. C., Cloninger, C. R., & Gough, H. G. (2006). The international personality item pool and the future of public-domain personality measures. Journal of Research in Personality, 40(1), 84–96. https://doi.org/10.1016/j.jrp.2005.08.007",
            ],
            "ceish_irb_snippet": "Se aplicará el Test de Personalidad Big Five en Español (BF-ES v1.3.0; Imbaquingo Castro, 2026; DOI: 10.5281/zenodo.25072172), adaptación hispanohablante del inventario de dominio público IPIP-NEO-120 (Johnson, 2014; 120 reactivos, 30 facetas, licencia CC0 1.0 / CC BY-SA 4.0). La aplicación dura 8–12 minutos, conlleva riesgo mínimo y opera sin datos personales identificables obligatorios (0 PII), con consentimiento informado previo conforme a la Declaración de Helsinki y pautas CIOMS/OMS.",
            "verification_tier": "Nivel 1: Código determinístico y baremo operativo de muestra de conveniencia (N = 2.518) 100 % auditables.",
            "ai_disclosure_cope_icmje": "Asistencia técnica de IA declarada en software y edición bajo verificación determinística y autoría humana exclusiva (ORCID 0009-0001-3526-946X).",
            "docs_url": "https://somosbivec.com/test-big-five-es/recursos",
        }
    if key in ("phq-gad", "phq-gad-es-1.0", "phq-9", "phq9", "phq-8", "phq8", "gad-7", "gad7", "phq-ads", "bivec-mt-02"):
        return {
            "instrument_id": "phq-gad-es-1.0",
            "doi": "10.6084/m9.figshare.35444722",
            "apa7_bivec": "Imbaquingo Castro, J. A. (2026). Escalas de Depresión y Ansiedad en Español (PHQ-9, PHQ-8, GAD-7 y PHQ-ADS): Manual Técnico, Baremos Hispanos (N = 275.908) y Seguimiento Longitudinal RCI/MCID (Manual Técnico BIVEC-MT-02, Versión 1.0, pp. 1–37). BIVEC Open Lab. https://doi.org/10.6084/m9.figshare.35444722",
            "apa7_primary_sources": [
                "Kroenke, K., Spitzer, R. L., & Williams, J. B. W. (2001). The PHQ-9: Validity of a brief depression severity measure. Journal of General Internal Medicine, 16(9), 606–613. https://doi.org/10.1046/j.1525-1497.2001.016009606.x",
                "Spitzer, R. L., Kroenke, K., Williams, J. B. W., & Löwe, B. (2006). A brief measure for assessing generalized anxiety disorder: The GAD-7. Archives of Internal Medicine, 166(10), 1092–1097. https://doi.org/10.1001/archinte.166.10.1092",
                "Kroenke, K., Wu, J., Yu, Z., Bair, M. J., Kean, J., Stump, T., & Monahan, P. O. (2016). Patient Health Questionnaire Anxiety and Depression Scale: Initial validation in three clinical trials. Psychosomatic Medicine, 78(6), 716–727. https://doi.org/10.1097/PSY.0000000000000322",
            ],
            "ceish_irb_snippet": "Se aplicarán las escalas de cribado de Depresión (PHQ-9; Kroenke et al., 2001) y Ansiedad Generalizada (GAD-7; Spitzer et al., 2006) integradas en el índice combinado PHQ-ADS, empleando la documentación técnica, baremos hispanos estratificados (N = 275.908) y protocolos de calificación de BIVEC Open Lab (Manual Técnico BIVEC-MT-02 v1.0; Imbaquingo Castro, 2026; DOI: 10.6084/m9.figshare.35444722; reactivos de uso libre sin permiso ni regalías de Pfizer Inc., 2010; manual CC BY 4.0).",
            "verification_tier": "Nivel 1: Código determinístico (28/28 Vectores de Oro + 1.000 pruebas aleatorias, tolerancia 0,0000) y baremos sobre microdatos públicos primarios 100 % auditables.",
            "ai_disclosure_cope_icmje": "Asistencia técnica de IA declarada en software y edición bajo verificación determinística y autoría humana exclusiva (ORCID 0009-0001-3526-946X).",
            "docs_url": "https://somosbivec.com/test-phq-gad-es/recursos",
        }
    if key in ("onet-mini-ip", "onet-mini-ip-es-1.0", "holland", "riasec", "vocacional", "bivec-mt-03"):
        return {
            "instrument_id": "onet-mini-ip-es-1.0",
            "doi": "10.6084/m9.figshare.35481298",
            "apa7_bivec": "Imbaquingo Castro, J. A. (2026). Orientación Vocacional de Holland en Español (O*NET® Mini-IP, 30 ítems RIASEC), Integración Big Five y Pasarela Ocupacional Hispana (Manual Técnico BIVEC-MT-03, Versión 1.0). BIVEC Open Lab. https://doi.org/10.6084/m9.figshare.35481298",
            "apa7_primary_sources": [
                "Rounds, J., Wee, C. J. M., Cao, M., Song, Q. C., & Lewis, P. (2016). Development of an O*NET Mini Interest Profiler (Mini-IP) for mobile devices: Psychometric characteristics. National Center for O*NET Development, U.S. Department of Labor.",
                "Holland, J. L. (1997). Making vocational choices: A theory of vocational personalities and work environments (3rd ed.). Psychological Assessment Resources.",
            ],
            "ceish_irb_snippet": "Se aplicará el Perfil de Intereses Vocacionales de Holland en su versión oficial en español O*NET Mini Interest Profiler (30 reactivos, 6 escalas RIASEC; Rounds et al., 2016) bajo el Manual Técnico BIVEC-MT-03 v1.0 (Imbaquingo Castro, 2026; DOI: 10.6084/m9.figshare.35481298; arquitectura 0 PII).",
            "verification_tier": "Nivel 1: Reactivos oficiales USDOL/ETA sin alteración, correlación de perfil determinística y crosswalk CINE-F/ISCO-08 abierto.",
            "ai_disclosure_cope_icmje": "Asistencia técnica de IA declarada en software y edición bajo verificación determinística y autoría humana exclusiva (ORCID 0009-0001-3526-946X).",
            "docs_url": "https://somosbivec.com/test-orientacion-vocacional/recursos",
        }
    if key in ("cbi", "cbi19", "cbi-19", "cbi-19-es", "cbi-19-es-1.0", "burnout", "bivec-mt-04"):
        return {
            "instrument_id": "cbi-19-es-1.0",
            "doi": "10.6084/m9.figshare.35481310",
            "apa7_bivec": "Imbaquingo Castro, J. A. (2026). Copenhagen Burnout Inventory en Español (CBI-19): Manual Técnico, Meta-Análisis REGEMA de Generalización de Fiabilidad (21 Cohortes) y Kit Determinista (Manual Técnico BIVEC-MT-04, Versión 1.0). BIVEC Open Lab. https://doi.org/10.6084/m9.figshare.35481310",
            "apa7_primary_sources": [
                "Kristensen, T. S., Borritz, M., Villadsen, E., & Christensen, K. B. (2005). The Copenhagen Burnout Inventory: A new tool for the assessment of burnout. Work & Stress, 19(3), 192–207. https://doi.org/10.1080/02678370500297720",
                "Molinero Ruiz, E., Basart Gómez-Quintero, H., & Moncada Lluís, S. (2013). Fiabilidad y validez del Copenhagen Burnout Inventory para su uso en España. Revista Española de Salud Pública, 87(2), 165–179. https://doi.org/10.4321/S1135-57272013000200006",
            ],
            "ceish_irb_snippet": "Se aplicará el Copenhagen Burnout Inventory en español (CBI-19; Kristensen et al., 2005; Molinero Ruiz et al., 2013; Manual Técnico y Meta-Análisis REGEMA BIVEC-MT-04 v1.0, Imbaquingo Castro, 2026; DOI: 10.6084/m9.figshare.35481310; libre uso académico y comercial NFA/AMI, arquitectura 0 PII).",
            "verification_tier": "Nivel 1: Motor determinístico (30/30 Vectores de Oro, paridad 0,0000) y síntesis REGEMA reproducible sobre 21 cohortes iberoamericanas.",
            "ai_disclosure_cope_icmje": "Asistencia técnica de IA declarada en software y edición bajo verificación determinística y autoría humana exclusiva (ORCID 0009-0001-3526-946X).",
            "docs_url": "https://somosbivec.com/test-burnout-cbi/recursos",
        }
    raise ValueError(f"Unknown instrument_id '{instrument_id}'. Use 'bf-es-1.3', 'phq-gad-es-1.0', 'onet-mini-ip-es-1.0', or 'cbi-19-es-1.0'.")
