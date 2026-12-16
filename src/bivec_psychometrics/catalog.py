"""
bivec_psychometrics.catalog — Canonical BIVEC Open Lab catalog, APA 7 citations,
CEISH/IRB ethics snippets, COPE/ICMJE transparency statement, and 10-country crisis lines.
"""
from __future__ import annotations

import importlib.resources as res
import json
from functools import lru_cache
from typing import Any, Dict, List


@lru_cache(maxsize=1)
def list_instruments(include_planned: bool = False) -> List[Dict[str, Any]]:
    data_file = res.files("bivec_psychometrics.data").joinpath("instruments.json")
    items = json.loads(data_file.read_text(encoding="utf-8"))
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
    if key in ("bf-es", "bf-es-1.3", "big-five", "ipip-neo-120"):
        return {
            "instrument_id": "bf-es-1.3",
            "apa7_bivec": "Imbaquingo Castro, J. A. (2026). Test de Personalidad Big Five (BF-ES): Manual del Cuestionario de los Cinco Factores (30 Facetas · IPIP-NEO-120). Edición Hispanohablante (Versión 1.3.0, pp. 1–39). BIVEC Open Lab. https://somosbivec.com/test-big-five-es/ · https://doi.org/10.5281/zenodo.25072172",
            "apa7_primary_sources": [
                "Johnson, J. A. (2014). Measuring thirty facets of the Five Factor Model with a 120-item public domain inventory: Development of the IPIP-NEO-120. Journal of Research in Personality, 51, 78–89. https://doi.org/10.1016/j.jrp.2014.05.003",
                "Goldberg, L. R., Johnson, J. A., Eber, H. W., Hogan, R., Ashton, M. C., Cloninger, C. R., & Gough, H. G. (2006). The international personality item pool and the future of public-domain personality measures. Journal of Research in Personality, 40(1), 84–96. https://doi.org/10.1016/j.jrp.2005.08.007",
            ],
            "ceish_irb_snippet": "Se aplicará el Test de Personalidad Big Five en Español (BF-ES v1.3.0; Imbaquingo Castro, 2026; DOI: 10.5281/zenodo.25072172), adaptación hispanohablante del inventario de dominio público IPIP-NEO-120 (Johnson, 2014; 120 reactivos, 30 facetas, licencia CC0 1.0 / CC BY-SA 4.0). La aplicación dura 8–12 minutos, conlleva riesgo mínimo y opera sin datos personales identificables obligatorios (0 PII), con consentimiento informado previo conforme a la Declaración de Helsinki y pautas CIOMS/OMS.",
            "verification_tier": "Nivel 1 — Código determinístico y baremo operativo de muestra de conveniencia (N = 2.518) 100 % auditables (documentación técnica abierta independiente).",
            "ai_disclosure_cope_icmje": "Asistencia técnica de IA declarada en software y edición bajo verificación determinística y autoría humana exclusiva (ORCID 0009-0001-3526-946X).",
            "docs_url": "https://somosbivec.com/test-big-five-es/recursos.html",
        }
    if key in ("phq-gad", "phq-gad-es-1.0", "phq-9", "phq9", "phq-8", "phq8", "gad-7", "gad7", "phq-ads"):
        return {
            "instrument_id": "phq-gad-es-1.0",
            "apa7_bivec": "Imbaquingo Castro, J. A. (2026). Escalas de Depresión y Ansiedad en Español (PHQ-9, PHQ-8, GAD-7 y PHQ-ADS): Guía Clínica, Baremos Hispanos (N = 275.908) y Protocolo de Seguimiento (Manual Técnico BIVEC-MT-02, Versión 1.0, pp. 1–37). BIVEC Open Lab. https://somosbivec.com/phq-gad/",
            "apa7_primary_sources": [
                "Kroenke, K., Spitzer, R. L., & Williams, J. B. W. (2001). The PHQ-9: Validity of a brief depression severity measure. Journal of General Internal Medicine, 16(9), 606–613. https://doi.org/10.1046/j.1525-1497.2001.016009606.x",
                "Spitzer, R. L., Kroenke, K., Williams, J. B. W., & Löwe, B. (2006). A brief measure for assessing generalized anxiety disorder: The GAD-7. Archives of Internal Medicine, 166(10), 1092–1097. https://doi.org/10.1001/archinte.166.10.1092",
                "Kroenke, K., Wu, J., Yu, Z., Bair, M. J., Kean, J., Stump, T., & Monahan, P. O. (2016). Patient Health Questionnaire Anxiety and Depression Scale: Initial validation in three clinical trials. Psychosomatic Medicine, 78(6), 716–727. https://doi.org/10.1097/PSY.0000000000000322",
            ],
            "ceish_irb_snippet": "Se aplicarán las escalas de cribado de Depresión (PHQ-9; Kroenke et al., 2001) y Ansiedad Generalizada (GAD-7; Spitzer et al., 2006) integradas en el índice combinado PHQ-ADS, empleando la documentación técnica, baremos hispanos estratificados (N = 275.908) y protocolos de calificación de BIVEC Open Lab (Manual Técnico BIVEC-MT-02 v1.0; Imbaquingo Castro, 2026; reactivos de uso libre sin permiso ni regalías de Pfizer Inc., 2010; manual CC BY 4.0). La aplicación dura 2–3 minutos, opera sin datos personales identificables obligatorios (0 PII) e incorpora protocolo de seguridad ante Ítem 9 >= 1 (o variante PHQ-8 en encuestas epidemiológicas sin guardia clínica).",
            "verification_tier": "Nivel 1 — Código determinístico (28/28 Vectores de Oro + 1.000 pruebas aleatorias, tolerancia 0,0000) y baremos sobre microdatos públicos primarios (ENDES, INE, NHIS/NHANES, Cali y México) 100 % auditables.",
            "ai_disclosure_cope_icmje": "Asistencia técnica de IA declarada en software y edición bajo verificación determinística y autoría humana exclusiva (ORCID 0009-0001-3526-946X).",
            "docs_url": "https://somosbivec.com/test-phq-gad-es/recursos.html",
        }
    raise ValueError(f"Unknown instrument_id '{instrument_id}'. Use 'bf-es-1.3' or 'phq-gad-es-1.0'.")
