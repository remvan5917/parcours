#!/usr/bin/env python3
"""Construit le livre « L'école d'Athéna » à partir de src/*.md :
- livre.json : les données lues par l'appli (rubrique Comprendre)
- livre.html : la version imprimable, transformée en PDF par Chrome sans interface
Contrôle aussi le format (fiches attendues du sommaire, sections, quiz)."""
import html, json, re, subprocess, sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
SRC = ICI / "src"
SECTIONS = ["En une phrase", "Ce qui se passe dans le corps", "À quoi ça sert", "La recette", "Une séance type",
            "Pour qui, quand", "Erreurs et sécurité", "Ce que dit la science", "Et pour toi", "Quiz", "À retenir", "Sources"]
NIV = {"B": "Bases", "I": "Intermédiaire", "A": "Avancé"}


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", t)
    return t


def md(text):
    """Markdown minimal : paragraphes, listes (2 niveaux), listes numérotées, tableaux, gras, italique."""
    out, lines, i = [], text.strip("\n").split("\n"), 0
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            i += 1; continue
        mh = re.match(r"^(#{2,4})\s+(.+)$", l.strip())
        if mh:
            out.append(f"<h{len(mh.group(1)) + 1} class=\"mh\">{inline(mh.group(2))}</h{len(mh.group(1)) + 1}>"); i += 1; continue
        if l.lstrip().startswith("|"):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append(lines[i].strip()); i += 1
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows if not re.match(r"^\|?\s*:?-{2,}", r)]
            if cells:
                h = "".join(f"<th>{inline(c)}</th>" for c in cells[0])
                b = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in cells[1:])
                out.append(f'<div class="tbl"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')
            continue
        m = re.match(r"^(\s*)([-*]|\d+[.)])\s+(.*)", l)
        if m:
            ordered = m.group(2)[0].isdigit()
            items = []
            while i < len(lines):
                m2 = re.match(r"^(\s*)([-*]|\d+[.)])\s+(.*)", lines[i])
                if not m2:
                    if lines[i].strip() and lines[i].startswith("  ") and items:
                        items[-1][1] += " " + lines[i].strip(); i += 1; continue
                    break
                items.append([len(m2.group(1)), m2.group(3)]); i += 1
            base, h, sub = items[0][0], [], []
            for ind, txt in items:
                if ind > base:
                    sub.append(f"<li>{inline(txt)}</li>")
                else:
                    if sub:
                        h[-1] = h[-1][:-5] + "<ul>" + "".join(sub) + "</ul></li>"; sub = []
                    h.append(f"<li>{inline(txt)}</li>")
            if sub:
                h[-1] = h[-1][:-5] + "<ul>" + "".join(sub) + "</ul></li>"
            tag = "ol" if ordered else "ul"
            out.append(f"<{tag}>{''.join(h)}</{tag}>")
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(r"^(\s*)([-*]|\d+[.)])\s+", lines[i]) and not lines[i].lstrip().startswith("|"):
            para.append(lines[i].strip()); i += 1
        out.append(f"<p>{inline(' '.join(para))}</p>")
    return "".join(out)


def parse_quiz(text, fid, err):
    q = []
    for l in text.split("\n"):
        l = l.strip()
        if not l.startswith("- Q:"):
            continue
        m = re.match(r"- Q:\s*(.+?)\s*\|\s*A\)\s*(.+?)\s*\|\s*B\)\s*(.+?)\s*\|\s*C\)\s*(.+?)\s*\|\s*bonne\s*:\s*([ABC])\s*\|\s*pourquoi\s*:\s*(.+)$", l)
        if not m:
            err.append(f"{fid} : question de quiz illisible : {l[:80]}"); continue
        q.append({"q": m.group(1), "c": [m.group(2), m.group(3), m.group(4)], "b": "ABC".index(m.group(5)), "why": m.group(6)})
    if len(q) != 3:
        err.append(f"{fid} : {len(q)} questions de quiz au lieu de 3")
    return q


def parse_chapitre(path, err):
    txt = path.read_text(encoding="utf-8")
    m = re.search(r"^# CHAPITRE:\s*(\d+)\s*\|\s*(.+)$", txt, re.M)
    if not m:
        err.append(f"{path.name} : ligne CHAPITRE manquante"); return None
    ch = {"n": int(m.group(1)), "titre": m.group(2).strip(), "fiches": []}
    head = txt[m.end():].split("\n## FICHE:")[0]
    ch["intro"] = md("\n".join(l[1:].strip() if l.startswith(">") else l for l in head.strip().split("\n")))
    for bloc in re.split(r"^## FICHE:", txt, flags=re.M)[1:]:
        first, _, body = bloc.partition("\n")
        parts = [p.strip() for p in first.split("|")]
        if len(parts) < 3:
            err.append(f"{path.name} : en-tête de fiche illisible : {first}"); continue
        fid, titre, niv = parts[0], parts[1], parts[2][:1].upper()
        f = {"id": fid, "titre": titre, "niv": niv, "sections": []}
        secs = re.split(r"^### +", body, flags=re.M)
        seen = []
        for s in secs[1:]:
            name, _, content = s.partition("\n")
            name = name.strip()
            content = content.strip()
            seen.append(name)
            if name == "Quiz":
                f["quiz"] = parse_quiz(content, fid, err)
            elif name == "À retenir":
                f["retenir"] = []
                for ln in content.split("\n"):
                    ln = re.sub(r"^[-*]\s*", "", ln.strip())
                    if ":" in ln:
                        t, _, d = ln.partition(":")
                        f["retenir"].append({"terme": t.strip().strip("*").strip(), "def": d.strip()})
            elif name == "Sources":
                f["sources"] = [re.sub(r"^[-*]\s*", "", l).strip() for l in content.split("\n") if l.strip()]
            elif name in SECTIONS:
                f["sections"].append({"t": name, "html": md(content)})
            else:
                err.append(f"{fid} : section inconnue « {name} »")
        attendu = [x for x in SECTIONS if x != "Et pour toi" or "Et pour toi" in seen]
        if seen != attendu:
            err.append(f"{fid} : sections {seen} (attendu {attendu})")
        f["mots"] = len([w for w in re.sub(r"<[^>]+>", " ", " ".join(x["html"] for x in f["sections"])).split() if re.search(r"\w", w)])
        ch["fiches"].append(f)
    return ch


def parse_annexes(path, err):
    A = {}
    if not path.exists():
        err.append("annexes manquantes"); return A
    for bloc in re.split(r"^# ANNEXE:", path.read_text(encoding="utf-8"), flags=re.M)[1:]:
        first, _, body = bloc.partition("\n")
        aid, _, titre = first.partition("|")
        aid = aid.strip()
        A[aid] = {"titre": titre.strip(), "md": body.strip()}
    for k in ["preface", "tableau", "parcours", "lexique", "bibliographie"]:
        if k not in A:
            err.append(f"annexe « {k} » manquante")
    return A


def sommaire_attendu():
    ids = {}
    for l in (ICI / "SOMMAIRE.md").read_text(encoding="utf-8").split("\n"):
        m = re.match(r"^- (c\d\d-[\w-]+) \| (.+?) \| ([BIA])$", l.strip())
        if m:
            ids[m.group(1)] = (m.group(2), m.group(3))
    return ids


def construire(pdf=True):
    err = []
    chapitres = [c for c in (parse_chapitre(p, err) for p in sorted(SRC.glob("[0-8]*.md"))) if c]
    chapitres.sort(key=lambda c: c["n"])
    ann = parse_annexes(SRC / "90-annexes.md", err)
    att = sommaire_attendu()
    vus = {f["id"] for c in chapitres for f in c["fiches"]}
    for fid in att:
        if fid not in vus:
            err.append(f"fiche manquante : {fid}")
    for c in chapitres:
        for f in c["fiches"]:
            if f["id"] not in att:
                err.append(f"fiche hors sommaire : {f['id']}")
    parcours = []
    if "parcours" in ann:
        for l in ann["parcours"]["md"].split("\n"):
            p = [x.strip() for x in l.lstrip("- ").split("|")]
            if len(p) == 3:
                ids = [x.strip() for x in p[2].split(",") if x.strip()]
                bad = [x for x in ids if x not in vus]
                if bad:
                    err.append(f"parcours « {p[0]} » : ids inconnus {bad}")
                parcours.append({"titre": p[0], "texte": p[1], "ids": [x for x in ids if x in vus]})
    lexique = []
    if "lexique" in ann:
        for l in ann["lexique"]["md"].split("\n"):
            m = re.match(r"^- \*\*(.+?)\*\*\s*:\s*(.+)$", l.strip())
            if m:
                lexique.append({"t": m.group(1), "d": m.group(2)})
    # les schémas, insérés après la section prévue
    from figures import FIGURES
    for c in chapitres:
        for f in c["fiches"]:
            if f["id"] in FIGURES:
                sec, fn = FIGURES[f["id"]]
                tgt = next((x for x in f["sections"] if x["t"] == sec), None)
                if tgt:
                    tgt["html"] += fn()
                else:
                    err.append(f"{f['id']} : section « {sec} » absente pour le schéma")
    livre = {"titre": "L'école d'Athéna", "chapitres": chapitres, "parcours": parcours, "lexique": lexique,
             "annexes": {k: {"titre": v["titre"], "html": md(v["md"])} for k, v in ann.items() if k not in ("parcours", "lexique")}}
    (ICI / "livre.json").write_text(json.dumps(livre, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    nf = sum(len(c["fiches"]) for c in chapitres)
    nm = sum(f["mots"] for c in chapitres for f in c["fiches"])
    print(f"{len(chapitres)} chapitres, {nf} fiches, environ {nm} mots, {len(lexique)} mots au lexique, {len(parcours)} parcours")
    for e in err:
        print("  ⚠", e)
    from mise_en_page import imprimer as mise_en_page
    mise_en_page(livre, inline)
    if pdf:
        out = ICI / "L'école d'Athéna.pdf"
        r = subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", f"--user-data-dir={ICI / '_apercu' / 'chrome'}", "--no-pdf-header-footer", "--virtual-time-budget=20000",
                            f"--print-to-pdf={out}", (ICI / "livre.html").as_uri()], capture_output=True, text=True, timeout=600)
        print("PDF :", out if out.exists() else "échec " + r.stderr[-400:])
    return err


if __name__ == "__main__":
    construire(pdf="--sans-pdf" not in sys.argv)
