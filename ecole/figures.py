"""Les schémas du livre, tracés à partir des modèles (forme-fatigue de Banister, relation force-vitesse de Hill,
recharge de la phosphocréatine…). SVG sans police ni couleur imposée pour le texte (currentColor) :
lisibles dans le livre imprimé et dans l'appli, en clair comme en sombre."""
import math

VIO, COR, TEAL, GOLD, GREEN, ROSE = "#7E5CC6", "#E0775A", "#23A0A0", "#D3A24E", "#4FAE78", "#D9628E"
FONT = 'font-family="Barlow, Arial, sans-serif"'


def svg(w, h, body, titre):
    return (f'<svg class="fig-svg" viewBox="0 0 {w} {h}" role="img" aria-label="{titre}" xmlns="http://www.w3.org/2000/svg" {FONT}>'
            f'<style>.ax{{stroke:currentColor;stroke-opacity:.45;stroke-width:1.2;fill:none}}.gr{{stroke:currentColor;stroke-opacity:.12;stroke-width:1}}'
            f'.t{{fill:currentColor;font-size:13px}}.ts{{fill:currentColor;font-size:11.5px;fill-opacity:.75}}.tb{{fill:currentColor;font-size:13px;font-weight:700}}</style>{body}</svg>')


def path(pts, color, w=3, dash=None, fill=None, op=1):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    if fill:
        return f'<path d="{d} Z" fill="{fill}" fill-opacity="{op}" stroke="none"/>'
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>'


def txt(x, y, s, cls="t", anchor="start", color=None):
    c = f' style="fill:{color}"' if color else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="{anchor}"{c}>{s}</text>'


def fig(id_, titre, legende, body):
    return f'<figure class="fig" id="fig-{id_}">{body}<figcaption><b>{titre}.</b> {legende}</figcaption></figure>'


# ---------- modèle forme-fatigue (réponse impulsionnelle) ----------
def reponse(t, k1=1.0, t1=6.0, k2=1.4, t2=3.0):
    return k1 * math.exp(-t / t1) - k2 * math.exp(-t / t2) if t >= 0 else 0.0


def f_cycle():
    W, H, L, R, T, B = 640, 300, 96, 20, 34, 70
    ts = [i / 10 for i in range(0, 241)]
    ys = [reponse(t) for t in ts]
    lo, hi = -0.5, 0.32
    X = lambda t: L + t / 24 * (W - L - R)
    Y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    pts = [(X(-2), Y(0)), (X(0), Y(0))] + [(X(t), Y(v)) for t, v in zip(ts, ys)]
    tmin = min(ts, key=reponse); tpk = max(ts, key=reponse); tz = next(t for t in ts if t > 0.3 and reponse(t) >= 0)
    b = f'<line class="ax" x1="{L - 10}" y1="{Y(0)}" x2="{W - R}" y2="{Y(0)}" stroke-dasharray="5 5"/>'
    b += txt(W - R, Y(0) + 18, "niveau de départ", "ts", "end")
    b += path([(X(t), Y(v)) for t, v in zip(ts, ys) if reponse(t) > 0] + [(X(24), Y(0)), (X(tz), Y(0))], None, fill=GREEN, op=.16)
    b += path(pts, VIO, 3.5)
    b += f'<path d="M{X(0)},{T - 4} L{X(0)},{Y(0) - 8}" stroke="{COR}" stroke-width="2.5"/><circle cx="{X(0)}" cy="{T - 8}" r="5" fill="{COR}"/>'
    b += txt(X(0) - 9, T - 4, "la séance", "tb", "end", COR)
    b += txt(X(tmin) + 14, Y(reponse(tmin)) + 4, "fatigue : tu es moins forte", "t")
    b += f'<circle cx="{X(tz)}" cy="{Y(0)}" r="4.5" fill="{VIO}"/>' + txt(X(tz) + 8, Y(0) + 18, "compensation", "ts")
    b += f'<circle cx="{X(tpk)}" cy="{Y(reponse(tpk))}" r="5.5" fill="{GREEN}"/>' + txt(X(tpk) + 12, Y(reponse(tpk)) - 10, "surcompensation : plus forte qu'avant", "tb", "start", GREEN)
    phases = [(0, tz, "1. Fatigue"), (tz, 12, "2. Surcompensation"), (12, 24, "3. Décompensation : le gain s'efface")]
    for a, c, s in phases:
        b += f'<rect x="{X(a) + 2}" y="{H - B + 22}" width="{X(c) - X(a) - 4}" height="26" rx="6" fill="{VIO}" fill-opacity=".12"/>' + txt((X(a) + X(c)) / 2, H - B + 39, s, "ts", "middle")
    b += txt(W - R, H - B + 14, "temps →", "ts", "end")
    return fig("cycle", "Le cycle de la surcompensation", "Une séance fait d'abord baisser tes capacités (fatigue), puis le corps répare et dépasse un peu son niveau de départ. Sans nouvelle séance, ce gain s'efface. Schéma tiré du modèle forme-fatigue ; les durées réelles vont de quelques heures à plusieurs jours selon la séance.", svg(W, H, b, "Le cycle de la surcompensation"))


def f_moment():
    W, H = 660, 250
    panels = [("Trop rapprochées", 1.2, COR, "la fatigue s'empile : ça baisse"), ("Au bon moment", 5.0, GREEN, "chaque séance part plus haut"), ("Trop espacées", 15.0, GOLD, "on repart du même niveau")]
    b = ""
    pw, gap, T, B = 196, 26, 34, 58
    for i, (nom, intervalle, col, sous) in enumerate(panels):
        x0 = 14 + i * (pw + gap)
        S = [k * intervalle for k in range(60) if k * intervalle <= 28]
        K = [1.6 * (1 + 0.9 * sum(math.exp(-(s_ - S[j]) / 3.0) for j in range(n))) for n, s_ in enumerate(S)]
        rep_ = lambda t: sum(math.exp(-(t - s_) / 7.0) - K[n] * math.exp(-(t - s_) / 2.0) for n, s_ in enumerate(S) if t >= s_)
        ts = [k / 5 for k in range(0, 141)]
        ys = [rep_(t) for t in ts]
        lo, hi = min(min(ys), -0.7) * 1.08, max(max(ys), 0.5) * 1.25
        X = lambda t: x0 + t / 28 * pw
        Y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
        b += f'<rect x="{x0 - 6}" y="{T - 26}" width="{pw + 12}" height="{H - T - B + 40}" rx="12" fill="{col}" fill-opacity=".07"/>'
        b += txt(x0 + pw / 2, T - 8, nom, "tb", "middle", col)
        b += f'<line class="ax" x1="{x0}" y1="{Y(0)}" x2="{x0 + pw}" y2="{Y(0)}" stroke-dasharray="4 4"/>'
        b += path([(X(t), Y(v)) for t, v in zip(ts, ys)], col, 2.6)
        for s_ in S:
            b += f'<line x1="{X(s_)}" y1="{H - B + 2}" x2="{X(s_)}" y2="{H - B + 10}" stroke="{col}" stroke-width="2.5"/>'
        b += txt(x0 + pw / 2, H - B + 28, sous, "ts", "middle")
    b += txt(W / 2, H - 6, "Petits traits = les séances. Pointillés = niveau de départ. Échelles différentes d'un cadre à l'autre.", "ts", "middle")
    return fig("moment", "Le bon moment pour la séance suivante", "Même séance, seul l'espacement change. Trop rapprochées, la fatigue s'empile (décompensation au sens 2) ; trop espacées, le gain s'efface entre deux séances (décompensation au sens 1). Schéma tiré du modèle forme-fatigue, dans sa version où la fatigue d'une séance augmente quand la précédente est récente (Busso).", svg(W, H, b, "Le bon moment pour la séance suivante"))


def f_forme_fatigue():
    W, H, L, R, T, B = 640, 320, 46, 20, 26, 54
    jours = 84
    charge = []
    for d in range(jours):
        sem = d // 7
        base = 0 if d % 7 in (2, 6) else (1.0 + 0.12 * (sem % 4)) * (0.55 if sem % 4 == 3 else 1)
        if sem >= 10:
            base = base * 0.45
        charge.append(base)
    k1, t1, k2, t2 = 1.0, 42.0, 2.0, 7.0
    forme, fat, perf = [], [], []
    for d in range(jours):
        f = sum(charge[i] * math.exp(-(d - i) / t1) for i in range(d + 1)) * k1
        g = sum(charge[i] * math.exp(-(d - i) / t2) for i in range(d + 1)) * k2
        forme.append(f); fat.append(g); perf.append(f - g)
    hi = max(max(forme), max(fat)) * 1.4
    lo = min(perf) - 2
    X = lambda d: L + d / (jours - 1) * (W - L - R)
    Y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    b = f'<line class="ax" x1="{L}" y1="{Y(0)}" x2="{W - R}" y2="{Y(0)}"/>'
    for d in range(jours):
        if charge[d]:
            b += f'<rect x="{X(d) - 2}" y="{H - B + 6}" width="4" height="{charge[d] * 14:.1f}" fill="currentColor" fill-opacity=".35"/>'
    b += txt(L, H - 6, "charges quotidiennes (3 semaines de travail, 1 allégée, puis affûtage)", "ts")
    b += f'<rect x="{X(70)}" y="{T}" width="{X(83) - X(70)}" height="{H - T - B}" fill="{GOLD}" fill-opacity=".1"/>' + txt((X(70) + X(83)) / 2, T + 14, "affûtage", "ts", "middle")
    b += path([(X(d), Y(v)) for d, v in enumerate(forme)], GREEN, 3)
    b += path([(X(d), Y(v)) for d, v in enumerate(fat)], COR, 2.2)
    b += path([(X(d), Y(v)) for d, v in enumerate(perf)], VIO, 3.5)
    for k, (col, s_) in enumerate([(GREEN, "forme : monte et s'efface lentement"), (COR, "fatigue : monte et retombe vite"), (VIO, "performance = forme − fatigue")]):
        b += f'<line x1="{L + 4}" y1="{T + 6 + k * 18}" x2="{L + 26}" y2="{T + 6 + k * 18}" stroke="{col}" stroke-width="3.5" stroke-linecap="round"/>' + txt(L + 34, T + 10 + k * 18, s_, "tb", "start", col)
    pk = max(range(70, jours), key=lambda d: perf[d])
    b += f'<circle cx="{X(pk)}" cy="{Y(perf[pk])}" r="5.5" fill="{VIO}"/>' + txt(X(pk) - 6, Y(perf[pk]) - 12, "pic", "tb", "end", VIO)
    return fig("forme-fatigue", "Le modèle forme-fatigue", "Chaque séance ajoute de la forme et de la fatigue. La fatigue est plus forte mais disparaît vite ; la forme est plus faible mais dure. Quand on allège (affûtage), la fatigue tombe et la performance monte. Simulation du modèle de Banister avec des constantes usuelles (42 et 7 jours).", svg(W, H, b, "Le modèle forme-fatigue"))


def f_force_vitesse():
    W, H, L, R, T, B = 640, 300, 56, 30, 24, 52
    F0, a = 1.0, 0.25
    vmax = a * F0 / a  # normalisé : v = b (F0 - F) / (F + a), avec b = a pour vmax = 1
    bb = a
    pts, pw = [], []
    for i in range(0, 101):
        F = i / 100
        v = bb * (F0 - F) / (F + a) / bb * a / a
        v = (F0 - F) / (F + a) * a
        pts.append((v / (F0 * 1.0), F))
    vm = max(p[0] for p in pts)
    pts = [(v / vm, F) for v, F in pts]
    pw = [(v, F * v) for v, F in pts]
    pmax = max(p[1] for p in pw)
    X = lambda v: L + v * (W - L - R)
    Y = lambda f: T + (1 - f) * (H - T - B)
    b = f'<line class="ax" x1="{L}" y1="{T}" x2="{L}" y2="{H - B}"/><line class="ax" x1="{L}" y1="{H - B}" x2="{W - R}" y2="{H - B}"/>'
    b += txt(L - 8, T + 6, "force", "ts", "end") + txt(W - R, H - B + 18, "vitesse →", "ts", "end")
    b += path([(X(v), Y(F)) for v, F in sorted(pts)], COR, 3.5)
    b += path([(X(v), Y(p / pmax * 0.62)) for v, p in sorted(pw)], VIO, 3, "7 6")
    vp, pp = max(pw, key=lambda p: p[1])
    fp = pp / vp
    b += f'<circle cx="{X(vp)}" cy="{Y(0.62)}" r="5.5" fill="{VIO}"/>' + txt(X(vp) + 10, Y(0.62) - 8, f"puissance maximale (vers {round(fp * 100)} % de la force max)", "tb", "start", VIO)
    b += f'<line x1="{X(vp)}" y1="{Y(0.62)}" x2="{X(vp)}" y2="{Y(fp)}" stroke="{VIO}" stroke-opacity=".5" stroke-dasharray="3 4"/>'
    b += txt(X(0.03), Y(0.96), "lourd et lent", "tb", "start", COR) + txt(X(0.55), Y(0.22), "léger et rapide", "tb", "middle", COR)
    b += f'<line x1="{X(0.62)}" y1="{Y(0.97)}" x2="{X(0.68)}" y2="{Y(0.97)}" stroke="{COR}" stroke-width="3.5"/>' + txt(X(0.7), Y(0.97) + 4, "force", "ts")
    b += f'<line x1="{X(0.62)}" y1="{Y(0.89)}" x2="{X(0.68)}" y2="{Y(0.89)}" stroke="{VIO}" stroke-width="3" stroke-dasharray="7 6"/>' + txt(X(0.7), Y(0.89) + 4, "puissance = force × vitesse", "ts")
    return fig("force-vitesse", "La relation force-vitesse", "Plus la charge est lourde, plus le mouvement est lent. La puissance (force × vitesse) culmine entre les deux, souvent autour de 30 % de la force maximale pour un muscle isolé, davantage pour des mouvements complets comme l'épaulé. Courbe de Hill, forme générale.", svg(W, H, b, "La relation force-vitesse"))


def f_energie():
    W, H, L, R, T, B = 640, 290, 50, 24, 24, 62
    xs = [0, 5, 10, 20, 30, 60, 120, 180, 300]
    # parts approximatives de chaque filière selon la durée d'un effort maximal (ordres de grandeur)
    pcr = [85, 66, 42, 25, 17, 9, 5, 3, 2]
    gly = [10, 26, 40, 48, 47, 42, 30, 22, 13]
    aer = [100 - a - b for a, b in zip(pcr, gly)]
    lx = lambda t: math.log10(t + 3)
    X = lambda t: L + (lx(t) - lx(0)) / (lx(300) - lx(0)) * (W - L - R)
    Y = lambda p: T + (100 - p) / 100 * (H - T - B)
    b = ""
    for p in (0, 25, 50, 75, 100):
        b += f'<line class="gr" x1="{L}" y1="{Y(p)}" x2="{W - R}" y2="{Y(p)}"/>' + txt(L - 8, Y(p) + 4, f"{p} %", "ts", "end")
    for t, s in [(0, "0"), (10, "10 s"), (30, "30 s"), (60, "1 min"), (120, "2 min"), (300, "5 min")]:
        b += txt(X(t), H - B + 18, s, "ts", "middle")
    b += path([(X(t), Y(v)) for t, v in zip(xs, pcr)], COR, 3.5)
    b += path([(X(t), Y(v)) for t, v in zip(xs, gly)], GOLD, 3.5)
    b += path([(X(t), Y(v)) for t, v in zip(xs, aer)], TEAL, 3.5)
    b += txt(X(4), Y(80), "phosphocréatine (l'explosion)", "tb", "start", COR)
    b += txt(X(28), Y(52), "glycolyse (l'effort qui brûle)", "tb", "middle", GOLD)
    b += txt(X(300), Y(93), "aérobie (l'effort qui dure)", "tb", "end", TEAL)
    b += txt(L, H - 8, "Part de chaque filière dans l'énergie d'un effort à fond, selon sa durée (ordres de grandeur).", "ts")
    return fig("energie", "Les trois filières d'énergie", "Elles travaillent toujours ensemble ; seule leur part change avec la durée de l'effort. Pour un effort maximal, l'aérobie devient majoritaire au-delà d'une minute environ (Gastin, 2001). Schéma : les proportions exactes varient selon les études et les personnes.", svg(W, H, b, "Les trois filières d'énergie"))


def f_pcr():
    W, H, L, R, T, B = 640, 270, 56, 24, 26, 50
    th = 30.0
    X = lambda s: L + s / 300 * (W - L - R)
    Y = lambda p: T + (100 - p) / 100 * (H - T - B)
    pts = [(X(s), Y(100 * (1 - math.exp(-s * math.log(2) / th)))) for s in range(0, 301, 3)]
    b = ""
    for p in (0, 50, 100):
        b += f'<line class="gr" x1="{L}" y1="{Y(p)}" x2="{W - R}" y2="{Y(p)}"/>' + txt(L - 8, Y(p) + 4, f"{p} %", "ts", "end")
    b += path(pts + [(X(300), Y(0)), (X(0), Y(0))], None, fill=TEAL, op=.12) + path(pts, TEAL, 3.5)
    for s, lab, use in [(30, "30 s", "environ la moitié"), (60, "1 min", ""), (90, "1 min 30", "l'endurance musculaire"), (180, "3 min", "la force, la puissance"), (300, "5 min", "charges maximales")]:
        p = 100 * (1 - math.exp(-s * math.log(2) / th))
        b += f'<line x1="{X(s)}" y1="{Y(p)}" x2="{X(s)}" y2="{H - B}" stroke="currentColor" stroke-opacity=".3" stroke-dasharray="3 4"/><circle cx="{X(s)}" cy="{Y(p)}" r="4.5" fill="{TEAL}"/>'
        b += txt(X(s), H - B + 18, lab, "ts", "middle")
        if use:
            b += txt(X(s) + (6 if s < 300 else -6), Y(p) + (22 if s <= 30 else 20), use, "ts", "start" if s < 300 else "end")
    b += txt(L, T - 8, "réserve de phosphocréatine rechargée", "ts")
    return fig("pcr", "Combien de repos entre deux séries", "La réserve d'énergie « explosive » du muscle se recharge vite au début, puis de plus en plus lentement : environ la moitié en 30 s, presque tout en 3 à 5 min. Plus la série doit être lourde ou rapide, plus le repos compte. Courbe exponentielle, ordre de grandeur.", svg(W, H, b, "La recharge entre deux séries"))


def f_zones():
    W, H = 660, 262
    zones = [("1", "Récupération", "50–60 %", "tu parles sans effort", "#7FC8A9"), ("2", "Endurance fond.", "60–70 %", "tu parles en phrases", GREEN), ("3", "Tempo", "70–80 %", "quelques mots", GOLD), ("4", "Seuil", "80–90 %", "parler devient dur", COR), ("5", "VMA, VO2max", "90–100 %", "impossible de parler", "#B5476E")]
    L, w, y0, h = 20, (W - 40) / 5, 46, 92
    b = txt(L, 24, "Modèle à 5 zones (en % de ta fréquence cardiaque maximale, repères indicatifs)", "ts")
    for i, (n, nom, pc, talk, col) in enumerate(zones):
        x = L + i * w
        b += f'<rect x="{x + 2}" y="{y0}" width="{w - 4}" height="{h}" rx="10" fill="{col}" fill-opacity=".85"/>'
        b += f'<text x="{x + 14}" y="{y0 + 30}" style="fill:#fff;font-size:24px;font-weight:700">{n}</text>'
        b += f'<text x="{x + 14}" y="{y0 + 52}" style="fill:#fff;font-size:12.5px;font-weight:700">{nom}</text>'
        b += f'<text x="{x + 14}" y="{y0 + 72}" style="fill:#fff;font-size:12px">{pc}</text>'
        b += txt(x + w / 2, y0 + h + 20, talk, "ts", "middle")
    y1 = 196
    b += txt(L, y1 - 7, "Modèle à 3 zones (Seiler)", "ts")
    for x1, x2, s, col in [(0, 2.15, "Zone 1 : facile, en dessous du 1er seuil", GREEN), (2.15, 3.55, "Zone 2 : entre les seuils", GOLD), (3.55, 5, "Zone 3 : au-dessus du 2e seuil", COR)]:
        b += f'<rect x="{L + x1 * w + 2}" y="{y1}" width="{(x2 - x1) * w - 4}" height="30" rx="8" fill="{col}" fill-opacity=".18" stroke="{col}" stroke-opacity=".6"/>' + txt(L + (x1 + x2) / 2 * w, y1 + 20, s, "ts", "middle")
    b += txt(W / 2, 256, "Les limites varient selon les auteurs et les personnes : mieux vaut les régler sur tes propres seuils.", "ts", "middle")
    return fig("zones", "Les zones d'intensité", "Deux façons de découper l'intensité. Le test de la parole est un repère simple et fiable pour courir en endurance fondamentale.", svg(W, H, b, "Les zones d'intensité"))


def f_decharge():
    W, H, L, R, T, B = 640, 250, 40, 20, 30, 56
    charges = [70, 78, 86, 50, 74, 82, 90, 54, 78, 86, 94, 56]
    bw = (W - L - R) / len(charges)
    Y = lambda v: T + (100 - v) / 100 * (H - T - B)
    b = f'<line class="ax" x1="{L}" y1="{H - B}" x2="{W - R}" y2="{H - B}"/>'
    for i, c in enumerate(charges):
        dech = (i + 1) % 4 == 0
        col = GOLD if dech else VIO
        b += f'<rect x="{L + i * bw + 6}" y="{Y(c)}" width="{bw - 12}" height="{H - B - Y(c)}" rx="6" fill="{col}" fill-opacity="{.55 if dech else .85}"/>'
        b += txt(L + i * bw + bw / 2, H - B + 18, f"S{i + 1}", "ts", "middle")
        if dech:
            b += txt(L + i * bw + bw / 2, Y(c) - 8, "décharge", "tb", "middle", GOLD)
    b += path([(L + i * bw + bw / 2, Y(c) - 26) for i, c in enumerate(charges) if (i + 1) % 4 != 0][::3] + [], VIO, 0)
    b += txt(L, H - 8, "Charge de chaque semaine. Chaque bloc repart un peu plus haut que le précédent.", "ts")
    return fig("decharge", "Trois semaines de travail, une semaine de décharge", "La semaine allégée laisse la fatigue retomber : c'est souvent juste après qu'on se sent le plus forte. Le rythme 3 + 1 est un repère courant, pas une règle : certaines s'en passent plus longtemps, d'autres en ont besoin plus tôt.", svg(W, H, b, "La décharge"))


def f_affutage():
    W, H, L, R, T, B = 640, 250, 40, 20, 34, 56
    vol = [80, 88, 95, 100, 92, 100, 60, 45]
    bw = (W - L - R) / len(vol)
    Y = lambda v: T + (110 - v) / 110 * (H - T - B)
    b = f'<line class="ax" x1="{L}" y1="{H - B}" x2="{W - R}" y2="{H - B}"/>'
    for i, v in enumerate(vol):
        tap = i >= 6
        b += f'<rect x="{L + i * bw + 8}" y="{Y(v)}" width="{bw - 16}" height="{H - B - Y(v)}" rx="6" fill="{GOLD if tap else TEAL}" fill-opacity=".8"/>'
        b += txt(L + i * bw + bw / 2, H - B + 18, "J" if i == 7 else f"S{i + 1}", "ts", "middle")
    b += path([(L + i * bw + bw / 2, Y(104)) for i in range(8)], COR, 3, "8 6")
    b += txt(W - R, Y(104) - 9, "intensité : on la garde", "tb", "end", COR)
    b += txt(L + 7 * bw, Y(72) - 10, "volume −40 à 60 %", "tb", "middle", GOLD)
    b += txt(L, H - 8, "Barres = volume d'entraînement par semaine ; pointillés = intensité des séances.", "ts")
    return fig("affutage", "L'affûtage", "Avant une échéance, on réduit nettement le volume mais on garde des séances courtes à l'allure ou à la charge de l'épreuve. La fatigue disparaît plus vite que la forme. Repères de la méta-analyse de Bosquet et coll. (2007) : volume réduit de 40 à 60 % sur environ 8 à 14 jours.", svg(W, H, b, "L'affûtage"))


def f_reps():
    W, H, L, R = 640, 236, 30, 30
    X = lambda r: L + (math.log(r) / math.log(35)) * (W - L - R)
    b = ""
    for r in (1, 3, 5, 8, 12, 20, 30):
        b += f'<line class="gr" x1="{X(r)}" y1="34" x2="{X(r)}" y2="186"/>' + txt(X(r), 204, str(r), "ts", "middle")
    b += txt(W - R, 224, "répétitions possibles par série (échelle étirée) →", "ts", "end")
    bands = [(1, 6, 52, COR, "Force maximale : 1 à 5", "start"), (5, 30, 104, VIO, "Prise de muscle : 6 à 30 environ, si la série finit près de l'échec", "end"), (15, 35, 156, TEAL, "Endurance musculaire : 15 et plus", "end")]
    for a, c, y, col, s_, an in bands:
        b += f'<rect x="{X(a)}" y="{y}" width="{X(c) - X(a)}" height="20" rx="10" fill="{col}" fill-opacity=".8"/>'
        b += txt(X(a) if an == "start" else X(c), y - 7, s_, "tb", an, col)
    b += txt(L, 18, "Ce que chaque zone développe le mieux (les zones se recouvrent)", "ts")
    return fig("reps", "Le continuum des répétitions", "Il n'y a pas de frontière nette : la force progresse surtout avec des charges lourdes, la masse musculaire progresse de façon semblable dans une large plage tant que la série finit près de l'échec, et l'endurance musculaire avec des séries longues (Schoenfeld et coll., 2017 et 2021).", svg(W, H, b, "Le continuum des répétitions"))


def f_cycles():
    W, H, L, R = 640, 224, 20, 20
    w = W - L - R
    b = f'<rect x="{L}" y="14" width="{w}" height="34" rx="10" fill="{VIO}" fill-opacity=".85"/><text x="{L + 14}" y="36" style="fill:#fff;font-size:13px;font-weight:700">Macrocycle : la saison ou l’année, jusqu’à l’objectif</text>'
    blocs = [("Fondations", 4, COR), ("Développement", 4, GOLD), ("Spécifique", 4, TEAL), ("Affûtage", 2, GREEN)]
    tot, x = 14, L
    for nom, n, col in blocs:
        bw = w * n / tot
        b += f'<rect x="{x + 2}" y="62" width="{bw - 4}" height="30" rx="9" fill="{col}" fill-opacity=".85"/><text x="{x + 12}" y="82" style="fill:#fff;font-size:12px;font-weight:700">{nom}</text>'
        if nom == "Développement":
            bx, bwd = x, bw
        x += bw
    sw = w / 4
    b += f'<path d="M{bx + 2},94 L{L},124 M{bx + bwd - 2},94 L{L + w},124" stroke="{GOLD}" stroke-opacity=".55" stroke-width="1.2" fill="none"/>'
    for k in range(4):
        b += f'<rect x="{L + k * sw + 2}" y="124" width="{sw - 4}" height="28" rx="8" fill="{GOLD}" fill-opacity="{.3 if k == 3 else .6}"/>' + txt(L + k * sw + sw / 2, 143, "semaine allégée" if k == 3 else f"semaine {k + 1}", "ts", "middle")
    dw = sw / 7
    b += f'<path d="M{L + 2},154 L{L},180 M{L + sw - 2},154 L{L + w},180" stroke="{GOLD}" stroke-opacity=".55" stroke-width="1.2" fill="none"/>'
    jours = [("L", "force"), ("M", "course"), ("M", "repos"), ("J", "fractionné"), ("V", "force"), ("S", "sortie longue"), ("D", "repos")]
    dww = w / 7
    for k, (j_, s_) in enumerate(jours):
        on = s_ != "repos"
        b += f'<rect x="{L + k * dww + 2}" y="180" width="{dww - 4}" height="36" rx="8" fill="{TEAL if on else "currentColor"}" fill-opacity="{.75 if on else .1}"/>'
        b += f'<text x="{L + k * dww + dww / 2}" y="196" text-anchor="middle" style="fill:{"#fff" if on else "currentColor"};font-size:12px;font-weight:700">{j_}</text>'
        b += f'<text x="{L + k * dww + dww / 2}" y="210" text-anchor="middle" style="fill:{"#fff" if on else "currentColor"};font-size:10.5px">{s_}</text>'
    return fig("cycles", "Les trois échelles de la planification", "En haut la saison entière (macrocycle) ; dessous, ses blocs de 3 à 6 semaines (mésocycles) ; un bloc ouvert en semaines ; une semaine ouverte en séances et jours de repos (microcycle, exemple). Planifier, c'est décider ce que chaque échelle doit apporter.", svg(W, H, b, "Les échelles de la planification"))


def f_periodisations():
    W, H = 660, 220
    pw, gap = 192, 30
    data = [("Linéaire", [55, 60, 65, 70, 75, 80, 85, 90, 92], TEAL, "l'intensité monte bloc après bloc"),
            ("Ondulante", [65, 85, 75, 67, 87, 77, 69, 89, 79], COR, "l'intensité change à chaque séance"),
            ("Par blocs", [60, 60, 62, 78, 80, 80, 92, 93, 70], VIO, "un objectif concentré par bloc")]
    b = ""
    for i, (nom, v, col, s) in enumerate(data):
        x0 = 14 + i * (pw + gap)
        b += f'<rect x="{x0 - 6}" y="10" width="{pw + 12}" height="176" rx="12" fill="{col}" fill-opacity=".07"/>' + txt(x0 + pw / 2, 30, nom, "tb", "middle", col)
        bw = pw / len(v)
        for k, val in enumerate(v):
            hgt = (val - 40) / 60 * 120
            b += f'<rect x="{x0 + k * bw + 3}" y="{170 - hgt}" width="{bw - 6}" height="{hgt}" rx="4" fill="{col}" fill-opacity=".8"/>'
        b += txt(x0 + pw / 2, 204, s, "ts", "middle")
    return fig("periodisations", "Trois façons d'organiser l'intensité", "Chaque barre est une séance ou une semaine. Les études montrent des résultats proches entre ces modèles : la régularité et la progression comptent plus que le modèle choisi.", svg(W, H, b, "Trois périodisations"))


def f_polarise():
    W, H, L = 640, 200, 124
    rows = [("Polarisé", [(80, GREEN, "facile ≈ 80 %"), (5, GOLD, ""), (15, COR, "dur ≈ 15 %")]),
            ("Au seuil", [(50, GREEN, "facile"), (40, GOLD, "moyen ≈ 40 %"), (10, COR, "")]),
            ("Tout en moyen", [(20, GREEN, ""), (70, GOLD, "« ni facile ni dur »"), (10, COR, "")])]
    w = W - L - 20
    b = txt(L, 22, "Répartition du temps d'entraînement entre les zones 1 (facile), 2 (moyen) et 3 (dur)", "ts")
    for i, (nom, parts) in enumerate(rows):
        y = 38 + i * 46
        b += txt(L - 12, y + 22, nom, "tb", "end")
        x = L
        for p, col, s in parts:
            b += f'<rect x="{x}" y="{y}" width="{w * p / 100 - 2}" height="32" rx="7" fill="{col}" fill-opacity=".85"/>'
            if s:
                b += f'<text x="{x + 8}" y="{y + 21}" style="fill:#fff;font-size:11px;font-weight:700">{s}</text>'
            x += w * p / 100
    b += txt(L, 192, "Les athlètes d'endurance de haut niveau s'entraînent le plus souvent selon le premier modèle.", "ts")
    return fig("polarise", "L'entraînement polarisé", "Beaucoup de facile, un peu de vraiment dur, peu de « moyen ». C'est la répartition observée chez la plupart des athlètes d'endurance de haut niveau (Seiler, 2010) ; chez les débutantes, l'essentiel est surtout d'avoir assez de facile.", svg(W, H, b, "L'entraînement polarisé"))


FIGURES = {  # fiche → (section après laquelle insérer, fonction)
    "c03-cycle": ("Ce qui se passe dans le corps", f_cycle),
    "c03-moment": ("Ce qui se passe dans le corps", f_moment),
    "c02-fitness-fatigue": ("Ce qui se passe dans le corps", f_forme_fatigue),
    "c04-force-vitesse": ("Ce qui se passe dans le corps", f_force_vitesse),
    "c01-energie": ("Ce qui se passe dans le corps", f_energie),
    "c03-repos-series": ("Ce qui se passe dans le corps", f_pcr),
    "c11-zones": ("Ce qui se passe dans le corps", f_zones),
    "c03-decharge": ("Ce qui se passe dans le corps", f_decharge),
    "c03-affutage": ("Ce qui se passe dans le corps", f_affutage),
    "c06-reps": ("Ce qui se passe dans le corps", f_reps),
    "c15-pourquoi": ("Ce qui se passe dans le corps", f_cycles),
    "c15-ondulante": ("Ce qui se passe dans le corps", f_periodisations),
    "c11-polarise": ("Ce qui se passe dans le corps", f_polarise),
}


def apercu(out):
    html = "".join(f() for _, f in FIGURES.values())
    open(out, "w").write(f'<!doctype html><meta charset="utf-8"><style>body{{font-family:Barlow,sans-serif;max-width:720px;margin:20px auto;color:#1d1a24}}.fig{{margin:0 0 30px}}figcaption{{font-size:13px;color:#555}}</style>{html}')


if __name__ == "__main__":
    import sys
    apercu(sys.argv[1] if len(sys.argv) > 1 else "/tmp/figures.html")
