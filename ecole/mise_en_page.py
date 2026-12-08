"""Mise en page imprimable du livre (HTML puis PDF par Chrome)."""
import html
from pathlib import Path

ICI = Path(__file__).resolve().parent
NIV = {"B": "Bases", "I": "Intermédiaire", "A": "Avancé"}
FAMILLES = [((1, 2, 3), "Comprendre son corps", "#4F3487"), ((4, 5, 6, 9), "La force", "#B5452B"), ((7, 8, 10), "Puissance et mouvement", "#94650F"),
            ((11, 12), "L'endurance", "#13777A"), ((13, 14), "Mobilité et technique", "#2E7A4B"), ((15,), "Planifier", "#2B4A86"),
            ((16, 17, 18, 19), "Prendre soin de soi", "#A23C62")]


def famille(n):
    return next(((nom, col) for ns, nom, col in FAMILLES if n in ns), ("", "#4F3487"))


ORBE = """<svg class="orbe" viewBox="0 0 400 400" aria-hidden="true"><defs><radialGradient id="og" cx="38%" cy="32%" r="70%"><stop offset="0" stop-color="#FFF2DE"/><stop offset=".28" stop-color="#F4A77F"/><stop offset=".58" stop-color="#C2557A"/><stop offset=".82" stop-color="#4B2A78"/><stop offset="1" stop-color="#1b1226"/></radialGradient>
<radialGradient id="gl" cx="50%" cy="50%" r="50%"><stop offset=".5" stop-color="#F08A6C" stop-opacity=".42"/><stop offset="1" stop-color="#F08A6C" stop-opacity="0"/></radialGradient></defs>
<circle cx="200" cy="200" r="195" fill="url(#gl)"/><circle cx="200" cy="200" r="116" fill="url(#og)"/>
<circle cx="200" cy="200" r="148" fill="none" stroke="#E8C68A" stroke-opacity=".55" stroke-width="1.2" stroke-dasharray="300 80 40 80"/>
<circle cx="200" cy="200" r="172" fill="none" stroke="#F4EDE4" stroke-opacity=".18" stroke-width="1"/>
<ellipse cx="200" cy="200" rx="194" ry="56" fill="none" stroke="#E8C68A" stroke-opacity=".38" stroke-width="1" transform="rotate(-18 200 200)"/><circle cx="374" cy="146" r="5" fill="#F08A6C"/></svg>"""

ANNEAUX = """<svg class="anx" viewBox="0 0 600 600" aria-hidden="true"><g fill="none" stroke="#fff"><circle cx="300" cy="300" r="290" stroke-opacity=".10"/><circle cx="300" cy="300" r="230" stroke-opacity=".16" stroke-dasharray="420 60 30 60"/><circle cx="300" cy="300" r="170" stroke-opacity=".2"/><circle cx="300" cy="300" r="105" stroke-opacity=".09" stroke-width="26"/></g></svg>"""


def imprimer(L, inline):
    e = html.escape
    lettres = "ABC"
    css_pages, toc, body = [], [], []
    for c in L["chapitres"]:
        fam, col = famille(c["n"])
        nn = f'{c["n"]:02d}'
        titre_page = c["titre"].replace('"', "")
        css_pages.append(f'@page ch{c["n"]}{{@top-left{{content:"{nn}  ·  {titre_page}";color:{col}}}}}')
        toc.append(f'<li style="--c:{col}"><a href="#ch{c["n"]}"><span class="tn">{nn}</span>{e(c["titre"])}</a><ol>'
                   + "".join(f'<li><a href="#{f["id"]}">{e(f["titre"])}</a> <span class="nv n{f["niv"]}">{f["niv"]}</span></li>' for f in c["fiches"]) + "</ol></li>")
        fiches, corr = [], []
        for k, f in enumerate(c["fiches"], 1):
            num = f"{nn}.{k:02d}"
            secs = []
            for s_ in f["sections"]:
                if s_["t"] == "En une phrase":
                    secs.append(f'<div class="phrase">{s_["html"]}</div>')
                else:
                    secs.append(f'<section class="s{" pt" if s_["t"] == "Et pour toi" else ""}"><h4>{e(s_["t"])}</h4>{s_["html"]}</section>')
            quiz = "".join(f'<li><p>{e(q["q"])}</p><ol type="A">' + "".join(f"<li>{e(x)}</li>" for x in q["c"]) + "</ol></li>" for q in f.get("quiz", []))
            corr.append(f'<li><b>{num} · {e(f["titre"])}</b><br>' + " · ".join(f'{i + 1}. <b>{lettres[q["b"]]}</b> — {e(q["why"])}' for i, q in enumerate(f.get("quiz", []))) + "</li>")
            ret = "".join(f'<p><b>{e(x["terme"])}</b> : {e(x["def"])}</p>' for x in (f.get("retenir") or []))
            src = "".join(f"<li>{e(x)}</li>" for x in f.get("sources", []))
            fiches.append(f'<article class="fiche" id="{f["id"]}" style="page:ch{c["n"]}"><header><span class="fnum">{num}</span><span class="nv n{f["niv"]}">{NIV.get(f["niv"], "")}</span><h3>{e(f["titre"])}</h3></header>'
                          f'{"".join(secs)}<div class="bas"><div class="quiz"><h4>Vérifie que tu as compris</h4><ol>{quiz}</ol><p class="rep">Réponses à la fin du chapitre.</p></div>'
                          f'<div class="ret"><h4>À retenir</h4>{ret}</div></div><footer class="src"><b>Sources</b><ul>{src}</ul></footer></article>')
        liste = "".join(f'<li><span>{nn}.{k:02d}</span>{e(f["titre"])} <span class="nv n{f["niv"]}">{f["niv"]}</span></li>' for k, f in enumerate(c["fiches"], 1))
        body.append(f'<section class="chap" id="ch{c["n"]}" style="--c:{col}"><div class="ouv"><div class="ouv-in">{ANNEAUX}<span class="fam">{e(fam)}</span>'
                    f'<span class="num">{nn}</span><h2>{e(c["titre"])}</h2><div class="intro">{c["intro"]}</div><ol class="ch-toc">{liste}</ol></div></div>'
                    f'{"".join(fiches)}<div class="corr" style="page:ch{c["n"]}"><h4>Réponses des quiz · {e(c["titre"])}</h4><ul>{"".join(corr)}</ul></div></section>')
    A = L["annexes"]
    titre_f = {f["id"]: f["titre"] for c in L["chapitres"] for f in c["fiches"]}
    ann = []
    if "tableau" in A:
        ann.append(f'<section class="ann" id="a-tableau"><span class="kick">Annexe</span><h2>{e(A["tableau"]["titre"])}</h2>{A["tableau"]["html"]}</section>')
    if L["parcours"]:
        ann.append('<section class="ann" id="a-parcours"><span class="kick">Annexe</span><h2>Les parcours de lecture</h2><div class="parcs">' + "".join(
            f'<div class="parc"><h3>{e(p["titre"])}</h3><p>{e(p["texte"])}</p><ol>' + "".join(f"<li>{e(titre_f.get(i, i))}</li>" for i in p["ids"]) + "</ol></div>"
            for p in L["parcours"]) + "</div></section>")
    if L["lexique"]:
        ann.append('<section class="ann lex" id="a-lexique"><span class="kick">Annexe</span><h2>Lexique</h2><dl>' + "".join(f"<dt>{e(x['t'])}</dt><dd>{inline(x['d'])}</dd>" for x in L["lexique"]) + "</dl></section>")
    if "bibliographie" in A:
        ann.append(f'<section class="ann biblio" id="a-biblio"><span class="kick">Annexe</span><h2>{e(A["bibliographie"]["titre"])}</h2>{A["bibliographie"]["html"]}</section>')
    nf = sum(len(c["fiches"]) for c in L["chapitres"])
    fams = "".join(f'<span style="--c:{col}"><i></i>{e(nom)}</span>' for _, nom, col in FAMILLES)
    pre = A.get("preface", {})
    css = (ICI / "livre.css").read_text(encoding="utf-8") + "\n" + "\n".join(css_pages)
    page = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>L'école d'Athéna</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@500;600;700;800&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,600;1,8..60,400;1,8..60,500&family=Barlow:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>{css}</style></head><body>
<section class="couv"><div class="cv-top"><span>L'école d'Athéna</span><span>{len(L["chapitres"])} chapitres · {nf} fiches</span></div>{ORBE}
<div class="cv-bas"><h1>Comprendre<br>l'entraînement</h1><p>Force, muscle, endurance, vitesse, mobilité, repos et progression : les méthodes, ce qui se passe dans le corps, et comment t'en servir.</p><div class="cv-fams">{fams}</div></div></section>
<section class="pre"><span class="kick">Préface</span><h2>{e(pre.get("titre", "Avant de commencer"))}</h2>{pre.get("html", "")}
<div class="niv-leg"><span class="nv nB">Bases</span><span class="nv nI">Intermédiaire</span><span class="nv nA">Avancé</span><span>: le niveau de chaque fiche</span></div></section>
<section class="toc"><span class="kick">Sommaire</span><h2>Ce que tu vas apprendre</h2><ol>{"".join(toc)}</ol></section>
{"".join(body)}{"".join(ann)}
<section class="dos">{ORBE}<p class="dos-c">« Quand on comprend pourquoi on fait un exercice, on le fait mieux, plus longtemps, et avec plus de plaisir. »</p><p class="dos-t">L'école d'Athéna</p></section></body></html>"""
    (ICI / "livre.html").write_text(page, encoding="utf-8")
