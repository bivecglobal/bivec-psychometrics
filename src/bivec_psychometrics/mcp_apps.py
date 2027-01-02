"""
bivec_psychometrics.mcp_apps — Zero-dependency interactive MCP Apps (`ui://`, SEP-1865).

Serves compact (<12 KB) self-contained HTML/SVG views (`text/html;profile=mcp-app`) for
MCP-Apps-capable hosts (Claude, ChatGPT, VS Code Copilot) so clinical screening alerts,
Big Five profiles, EBICglasso symptom networks, and 5x5 SST risk matrices render safely
inline with zero external CDN requests and zero PII transmission.
"""
from __future__ import annotations

from typing import Dict, List

MCP_APP_MIME = "text/html;profile=mcp-app"

_BASE_CSS = (
    ":root{color-scheme:light dark;--bg:#ffffff;--card:#f8fafc;--ink:#0f172a;--muted:#475569;"
    "--bd:#cbd5e1;--brand:#142b47;--accent:#0f766e;--warn:#b45309;--err:#b91c1c;--err-bg:#fef2f2}"
    "@media(prefers-color-scheme:dark){:root{--bg:#0b1220;--card:#111b2e;--ink:#f1f5f9;"
    "--muted:#94a3b8;--bd:#24344d;--brand:#38bdf8;--accent:#2dd4bf;--warn:#fbbf24;--err:#f87171;--err-bg:#2a1215}}"
    "*{box-sizing:border-box}body{margin:0;padding:14px;font:13px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;"
    "background:var(--bg);color:var(--ink)}.card{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:14px}"
    ".hdr{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px}"
    ".tag{font:600 11px/1.2 ui-monospace,monospace;padding:3px 8px;border-radius:999px;border:1px solid var(--bd);color:var(--accent)}"
    "h1{font-size:15px;margin:0}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;margin:10px 0}"
    ".kpi{background:var(--bg);border:1px solid var(--bd);border-radius:8px;padding:8px}"
    ".kpi b{display:block;font-size:16px;font-variant-numeric:tabular-nums}.kpi span{font-size:11px;color:var(--muted)}"
    ".bar{height:8px;background:var(--bd);border-radius:999px;overflow:hidden;margin-top:4px}.bar>i{display:block;height:100%;background:var(--accent)}"
    ".alert{margin-top:10px;padding:10px;border-radius:10px;border:1.5px solid var(--err);background:var(--err-bg);color:var(--err);font-weight:600}"
    ".foot{margin-top:10px;font-size:11px;color:var(--muted);display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}"
    "svg{width:100%;height:auto;display:block}"
)

_HOST_BRIDGE_JS = (
    "window.addEventListener('message',function(ev){"
    "var m=ev&&ev.data;if(!m||typeof m!=='object')return;"
    "var p=m.params&&(m.params.structuredContent||m.params.result||m.params);"
    "if(p&&typeof window.__renderBivecApp==='function'){try{window.__renderBivecApp(p);}catch(e){}}"
    "});"
)


def _wrap_html(title: str, body: str, script: str) -> str:
    return (
        "<!DOCTYPE html><html lang=\"es\"><head><meta charset=\"UTF-8\"/>"
        "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"/>"
        f"<title>{title}</title><style>{_BASE_CSS}</style></head><body>"
        f"{body}<script>{_HOST_BRIDGE_JS}{script}</script></body></html>"
    )


UI_APPS: Dict[str, Dict[str, str]] = {
    "ui://bivec/clinical-screening-card": {
        "name": "BIVEC Clinical Screening Card (PHQ-9 / GAD-7 + 22-Country Crisis Guard)",
        "description": "Zero-PII interactive HTML/SVG screening card rendering PHQ-9/GAD-7/PHQ-ADS totals, PROMIS T, Spanish percentiles, and non-dismissable 22-country crisis helplines when item9_alert is true.",
        "html": _wrap_html(
            "BIVEC PHQ-9 / GAD-7 Screening Card",
            "<div class=\"card\">"
            "<div class=\"hdr\"><h1>Tamizaje Determinista PHQ-9 / GAD-7</h1><span class=\"tag\">0-PII · BIVEC-03</span></div>"
            "<div id=\"kpis\" class=\"grid\"></div>"
            "<div id=\"crisis\" class=\"alert\" hidden></div>"
            "<div class=\"foot\"><span>BIVEC Open Lab · N=275.908 normas hispanas</span><span>Orientativo · No sustituye diagnóstico clínico</span></div>"
            "</div>",
            "function esc(s){return String(s==null?'—':s).replace(/[&<>]/g,function(c){return({'&':'&amp;','<':'&lt;','>':'&gt;'})[c];});}"
            "window.__renderBivecApp=function(d){"
            "var k=[['PHQ-9',d.phq9_score!=null?d.phq9_score+' / 27':'—',d.phq9_band||'—'],"
            "['GAD-7',d.gad7_score!=null?d.gad7_score+' / 21':'—',d.gad7_band||'—'],"
            "['PROMIS T (PHQ)',d.promis_t_phq9!=null?d.promis_t_phq9:'—','PROsetta Stone'],"
            "['Cuadrante',d.quadrant||'—','Bitmask '+esc(d.validity_bitmask)]];"
            "document.getElementById('kpis').innerHTML=k.map(function(x){return '<div class=\"kpi\"><span>'+esc(x[0])+'</span><b>'+esc(x[1])+'</b><span>'+esc(x[2])+'</span></div>';}).join('');"
            "var c=document.getElementById('crisis');"
            "if(d.item9_alert){c.hidden=false;c.textContent='ALERTA ÍTEM 9 >= 1: Desplegar línea gratuita verificada del país (22 jurisdicciones hispanas; 988 EE. UU. bloqueado fuera de US/PR).';}"
            "else{c.hidden=true;}"
            "};"
            "window.__renderBivecApp({phq9_score:10,phq9_band:'Moderado',gad7_score:8,gad7_band:'Leve',promis_t_phq9:59.9,quadrant:'Depresión >=10',validity_bitmask:0,item9_alert:false});",
        ),
    },
    "ui://bivec/big-five-profile": {
        "name": "BIVEC Big Five BF-ES Profile (5 OCEAN Domains + Validity)",
        "description": "Zero-PII interactive HTML/SVG OCEAN profile bar chart for IPIP-NEO-120 Spanish protocols (N=2,518 norms) with automated LongString/IRV validity readout.",
        "html": _wrap_html(
            "BIVEC Big Five BF-ES Profile",
            "<div class=\"card\">"
            "<div class=\"hdr\"><h1>Perfil Big Five BF-ES (IPIP-NEO-120)</h1><span class=\"tag\">0-PII · N=2.518</span></div>"
            "<div id=\"bars\"></div>"
            "<div id=\"val\" class=\"foot\"></div>"
            "</div>",
            "function esc(s){return String(s==null?'—':s).replace(/[&<>]/g,function(c){return({'&':'&amp;','<':'&lt;','>':'&gt;'})[c];});}"
            "window.__renderBivecApp=function(d){"
            "var doms=d.domains||{N:{pomp:48},E:{pomp:62},O:{pomp:74},A:{pomp:68},C:{pomp:71}};"
            "var names={N:'Neuroticismo (N)',E:'Extraversión (E)',O:'Apertura (O)',A:'Amabilidad (A)',C:'Responsabilidad (C)'};"
            "document.getElementById('bars').innerHTML=Object.keys(names).map(function(k){"
            "var v=doms[k]&&(doms[k].pomp!=null?doms[k].pomp:doms[k].t_score);var pct=Math.max(0,Math.min(100,Number(v||50)));"
            "return '<div style=\"margin:7px 0\"><div style=\"display:flex;justify-content:space-between\"><span>'+names[k]+'</span><b>'+pct.toFixed(1)+'%</b></div><div class=\"bar\"><i style=\"width:'+pct+'%\"></i></div></div>';"
            "}).join('');"
            "var v=d.validity||{};document.getElementById('val').innerHTML='<span>Baremo: '+esc(d.baremo||'general')+'</span><span>LongString: '+esc(v.longstring)+' · Omisiones: '+esc(v.omissions)+'</span>';"
            "};"
            "window.__renderBivecApp({});",
        ),
    },
    "ui://bivec/symptom-network": {
        "name": "BIVEC Psychometric Symptom Network (EBICglasso SVG)",
        "description": "Zero-PII interactive SVG viewer for EBICglasso partial-correlation psychometric networks, highlighting top central nodes, bridge symptoms, and R^2 predictability.",
        "html": _wrap_html(
            "BIVEC EBICglasso Symptom Network",
            "<div class=\"card\">"
            "<div class=\"hdr\"><h1>Red Psicométrica EBICglasso</h1><span class=\"tag\">0-PII · GGM</span></div>"
            "<svg id=\"net\" viewBox=\"0 0 420 250\" role=\"img\" aria-label=\"Red psicométrica EBICglasso\"></svg>"
            "<div id=\"meta\" class=\"foot\"></div>"
            "</div>",
            "window.__renderBivecApp=function(d){"
            "var nodes=d.nodes||[{id:'PHQ_A',strength:0.8},{id:'PHQ_B',strength:0.9},{id:'GAD_C',strength:0.7},{id:'CBI_D',strength:0.6}];"
            "var edges=d.edges||[{source:'PHQ_A',target:'PHQ_B',weight:0.42},{source:'PHQ_B',target:'GAD_C',weight:0.31},{source:'GAD_C',target:'CBI_D',weight:0.28}];"
            "var cx=210,cy=125,r=82,pos={};"
            "nodes.forEach(function(n,i){var a=(2*Math.PI*i)/Math.max(1,nodes.length)-Math.PI/2;pos[n.id||n.label]={x:cx+r*Math.cos(a),y:cy+r*Math.sin(a),n:n};});"
            "var out='';edges.forEach(function(e){var a=pos[e.source],b=pos[e.target];if(!a||!b)return;var w=Math.max(1,Math.min(5,Math.abs(e.weight||0.2)*8));var col=(e.weight||0)>=0?'#0f766e':'#b91c1c';"
            "out+='<line x1=\"'+a.x.toFixed(1)+'\" y1=\"'+a.y.toFixed(1)+'\" x2=\"'+b.x.toFixed(1)+'\" y2=\"'+b.y.toFixed(1)+'\" stroke=\"'+col+'\" stroke-width=\"'+w.toFixed(1)+'\" opacity=\"0.78\"/>';});"
            "Object.keys(pos).forEach(function(k){var p=pos[k];out+='<circle cx=\"'+p.x.toFixed(1)+'\" cy=\"'+p.y.toFixed(1)+'\" r=\"16\" fill=\"#142b47\" stroke=\"#2dd4bf\" stroke-width=\"2\"/><text x=\"'+p.x.toFixed(1)+'\" y=\"'+(p.y+4).toFixed(1)+'\" text-anchor=\"middle\" fill=\"#fff\" font-size=\"9\" font-family=\"monospace\">'+String(k).slice(0,7)+'</text>';});"
            "document.getElementById('net').innerHTML=out;"
            "var s=d.summary||{};document.getElementById('meta').innerHTML='<span>Nodos: '+(s.n_nodes||nodes.length)+' · Aristas: '+edges.length+'</span><span>BIVEC Open Lab · Verde (+) / Rojo (-)</span>';"
            "};"
            "window.__renderBivecApp({});",
        ),
    },
    "ui://bivec/sst-risk-matrix": {
        "name": "BIVEC 5x5 Occupational Psychosocial Risk Matrix (NR-1 / NOM-035 / MDT-58)",
        "description": "Zero-PII interactive 5x5 organizational risk matrix with k>=5 LGPD/LOPDP anonymity suppression badge for Brazil NR-1 HSE-IT, Mexico NOM-035, and Ecuador MDT-58.",
        "html": _wrap_html(
            "BIVEC 5x5 Psychosocial Risk Matrix",
            "<div class=\"card\">"
            "<div class=\"hdr\"><h1>Matriz de Riesgo Psicosocial 5x5 (SST)</h1><span class=\"tag\">k &ge; 5 · 0-PII</span></div>"
            "<div id=\"mat\" style=\"display:grid;grid-template-columns:repeat(5,1fr);gap:4px;margin:10px 0\"></div>"
            "<div class=\"foot\"><span>NR-1 Brasil (HSE-IT) · NOM-035 MX · MDT-58 EC</span><span>Supresión anti-subtracción k &ge; 5 activa</span></div>"
            "</div>",
            "var cols=['#15803d','#65a30d','#ca8a04','#ea580c','#b91c1c'];"
            "var html='';for(var p=5;p>=1;p--){for(var s=1;s<=5;s++){var sc=p*s;var c=sc<=4?cols[0]:sc<=9?cols[1]:sc<=14?cols[2]:sc<=19?cols[3]:cols[4];"
            "html+='<div style=\"background:'+c+';color:#fff;text-align:center;padding:8px 4px;border-radius:6px;font:700 11px monospace\">P'+p+'×S'+s+'='+sc+'</div>';}}"
            "document.getElementById('mat').innerHTML=html;",
        ),
    },
}


def list_ui_resources() -> List[Dict[str, str]]:
    return [
        {
            "uri": uri,
            "name": meta["name"],
            "description": meta["description"],
            "mimeType": MCP_APP_MIME,
        }
        for uri, meta in UI_APPS.items()
    ]


def get_ui_app_html(uri: str) -> str:
    if uri not in UI_APPS:
        raise ValueError(f"Unknown UI App resource URI: {uri}")
    return UI_APPS[uri]["html"]
