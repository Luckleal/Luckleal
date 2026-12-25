"""Capa do perfil: os mesmos pontos de dados se reorganizam para responder uma pergunta por projeto.
"""
import math, random

FONTE = "text{font-family:'Segoe UI',system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif}"
COR, CLARO, MEDIO, PONTO = "#ffae4a", "#f4f6f8", "#9aa5b4", "#cdd5df"
P = 11                                              # distancia entre pontos vizinhos
VEZ = 6.5                                           # segundos por missao
N = 130                                             # pontos do enxame

DEFS = ('<radialGradient id="l"><stop offset="0" stop-color="#ff9d3c" stop-opacity=".26"/><stop offset=".4" stop-color="#ff9d3c" stop-opacity=".1"/><stop offset=".72" stop-color="#ff9d3c" stop-opacity=".025"/><stop offset="1" stop-color="#ff9d3c" stop-opacity="0"/></radialGradient>'
        '<linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0c0f15"/><stop offset="1" stop-color="#151a23"/></linearGradient>')


def n(v):
    s = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if s == "-0" else s


def texto(x, y, s, tam, cor, peso=400, extra=""):
    return f'<text x="{n(x)}" y="{n(y)}" font-size="{tam}" font-weight="{peso}" fill="{cor}" {extra}>{s}</text>'


# ---------- figuras: listas de (x, y, destaque), centradas em zero; mira = (x, y, largura, altura) ----------

def radar():
    pts = [(0, 0, 0)]
    for r, q in ((34, 16), (66, 30), (98, 44)):
        pts += [(r * math.cos(2 * math.pi * k / q), r * math.sin(2 * math.pi * k / q), 0) for k in range(q)]
    ax, ay = 56, -58
    pts = [p for p in pts if math.hypot(p[0] - ax, p[1] - ay) > 21]
    pts += [(ax + dx * P, ay + dy * P, 1) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))]
    return pts, (ax, ay, 56, 56), []


def camiseta():
    linhas = ["...###..###...", "..##########..", ".############.", "##############", "##############", "##.########.##"] + ["...########..."] * 6
    pts = [((i - 6.5) * P * 1.25, (j - 5.5) * P * 1.25, 1) for j, l in enumerate(linhas) for i, c in enumerate(l) if c == "#"]
    return pts, (0, 0, 216, 186), []


def ondas():
    """Entradas A e B e a saida A e B, calculada de verdade."""
    c, pts = 30, []
    a = [(i // 8) % 2 for i in range(c)]
    b = [((i + 2) // 5) % 2 for i in range(c)]
    s = [x & y for x, y in zip(a, b)]
    for linha, (sinal, d) in enumerate(((a, 0), (b, 0), (s, 1))):
        y0 = -58 + linha * 66
        for i, v in enumerate(sinal):
            pts.append(((i - (c - 1) / 2) * P, y0 - v * 2 * P + P, d))
            if i and sinal[i - 1] != v:
                pts.append(((i - .5 - (c - 1) / 2) * P, y0, d))
    return pts, (0, -58 + 2 * 66, c * P + 18, 46), [(-c * P / 2 - 16, y, t) for y, t in ((-54, "A"), (12, "B"))]


def agenda():
    pts, rot, dx, dy = [], [], 38, 36
    for i in range(7):
        rot.append(((i - 3) * dx, -86, "STQQSSD"[i]))
        for j in range(4):
            x, y = (i - 3) * dx, (j - 1.5) * dy + 2
            pts += [(x + sx * P / 2, y + sy * P / 2, i == 3 and j == 2) for sx in (-1, 1) for sy in (-1, 1)]
    return pts, (0, .5 * dy + 2, 38, 38), rot


def capa(estreito):
    missoes = [
        ("CyberSentinel", "Tem alguém tentando invadir?", "Ataque de força bruta detectado", "Python, LocalStack, Docker", *radar()),
        ("Reconhecimento de roupas", "Que roupa é esta?", "Camiseta", "Python, TensorFlow, Gradio", *camiseta()),
        ("Circuit", "Quando este circuito liga?", "Só quando A e B estão ligados", "Python, ANTLR, JavaScript", *ondas()),
        ("Meu Cronograma", "Quando é o próximo plantão?", "Quinta-feira, com lembrete", "TypeScript, React Native, Expo", *agenda()),
    ]
    K, T = len(missoes), len(missoes) * VEZ
    L, A = (420, 580) if estreito else (846, 440)
    cx, cy = (210, 322) if estreito else (612, 222)
    r = random.Random(7)
    pct = lambda i, s: 100 * (i + s) / K
    css = f"@keyframes nada{{}}.d{{animation:{T}s ease-in-out infinite}}"
    tx = lambda: (r.uniform(18, L - 18), r.uniform(cy - 126, cy + 126)) if estreito else (r.uniform(405, 828), r.uniform(cy - 128, cy + 128))

    # cada ponto recebe um lugar em cada figura; os que sobram ficam ao fundo, apagados
    lugares = []
    for m in missoes:
        alvo = [(cx + x, cy + y, d) for x, y, d in m[4]]
        assert len(alvo) <= N, (m[0], len(alvo))
        lugar = alvo + [None] * (N - len(alvo))
        r.shuffle(lugar)
        lugares.append(lugar)
    pontos = ""
    for k in range(N):
        caos = [tx() for _ in range(K)]
        esc = [r.uniform(.35, .95) for _ in range(K)]
        rot = [r.uniform(-80, 80) for _ in range(K)]
        q_ = lambda t, x, y, e, g, o, cor=PONTO, curva="": (f"{t:.2f}%{{transform:translate({n(x)}px,{n(y)}px) rotate({g:.0f}deg) scale({e:.2f});opacity:{o};fill:{cor}" + (f";animation-timing-function:{curva}" if curva else "") + "}")
        qs, final = "", None
        for i in range(K):
            (ax, ay), e, g = caos[i], esc[i], rot[i]
            alvo = lugares[i][k]
            ini = pct(i, .035)
            if i == 0:
                qs += q_(0, ax, ay, e, g, .7)
            else:
                qs += q_(ini, ax, ay, e, g, .7)
            bx, by = ax + r.uniform(-20, 20), ay + r.uniform(-16, 16)
            if alvo is None:                         # ruido: descartado na limpeza
                qs += q_(pct(i, .3), bx, by, e * .8, g + 30, .5) + q_(pct(i, .42), bx, by + 8, e * .5, g + 40, 0) + q_(pct(i, .93), bx, by, e * .5, g, 0)
                final = None
                continue
            x, y, d = alvo
            h = math.hypot(bx - x, by - y) or 1
            at = .05 * (x - cx + 170) / 340 + r.uniform(0, .05)
            qs += q_(pct(i, .24 + at), bx, by, e, g + 20, .8)
            qs += q_(pct(i, .28 + at), bx + (bx - x) / h * 14, by + (by - y) / h * 14, e, g + 26, .95, PONTO, "cubic-bezier(.7,0,.1,1)")
            qs += q_(pct(i, .42 + at), x, y, 1, 0, 1)
            if d:
                qs += q_(pct(i, .56), x, y, 1, 0, 1, COR)
            qs += q_(pct(i, .93 + at * .3), x, y, 1, 0, 1, COR if d else PONTO, "cubic-bezier(.5,0,.4,1)")
            final = alvo
        qs += q_(100, *caos[0], esc[0], rot[0], .7)
        css += f"@keyframes p{k}{{{qs}}}"
        base = f'transform="translate({n(final[0])} {n(final[1])})" fill="{COR if final[2] else PONTO}"' if final else 'opacity="0"'
        pontos += f'<rect class="d" style="animation-name:p{k}" x="-4" y="-4" width="8" height="8" rx="1.6" {base}/>'

    # textos, mira, brilho e menu de cada missao
    c = ""
    for i, (nome, perg, resp, tec, _, mira, rotulos) in enumerate(missoes):
        ult = "" if i == K - 1 else ' opacity="0"'
        a, z = pct(i, 0), pct(i, 1)

        def aparece(nm, s0, s1, de, s2=.93):
            nonlocal css
            zero = "" if a + s0 == 0 else f"0%,"
            css += (f"@keyframes {nm}{i}{{{zero}{pct(i, s0):.2f}%{{opacity:0;transform:{de};animation-timing-function:cubic-bezier(.15,.8,.2,1)}}{pct(i, s1):.2f}%{{opacity:1;transform:none}}"
                    f"{pct(i, s2):.2f}%{{opacity:1;transform:none}}{min(pct(i, s2 + .05), 99.9):.2f}%,100%{{opacity:0;transform:none}}}}.{nm}{i}{{animation:{nm}{i} {T}s infinite}}")
            return f'class="{nm}{i}"{ult}'
        mx, my, w, h = cx + mira[0], cy + mira[1], mira[2] / 2, mira[3] / 2
        c0 = min(12, w * .5, h * .5)
        cantos = "".join(f"M{n(mx + sx * w)} {n(my + sy * (h - c0))}V{n(my + sy * h)}H{n(mx + sx * (w - c0))}" for sx in (-1, 1) for sy in (-1, 1))
        brilho = f'<ellipse cx="{n(mx)}" cy="{n(my)}" rx="{n(w + 95)}" ry="{n(h + 95)}" fill="url(#l)"/>'
        c = f'<g {aparece("l", .42, .6, "none")}>{brilho}</g>' + c
        c += f'<g {aparece("m", .5, .6, "scale(1.9)")} style="transform-origin:{n(mx)}px {n(my)}px"><path d="{cantos}" fill="none" stroke="{COR}" stroke-width="2"/></g>'
        c += f'<g {aparece("r", .46, .54, "none")}>' + "".join(texto(cx + x, cy + y, t, 14, MEDIO, 600, 'text-anchor="middle"') for x, y, t in rotulos) + "</g>"
        xt, yp, yr = (28, 172, 494) if estreito else (420, 62, 382)
        if estreito:
            c += f'<g {aparece("n", .02, .1, "translateY(8px)")}>{texto(xt, 144, nome, 17, MEDIO, 600)}</g>'
        c += f'<g {aparece("q", .02, .1, "translateY(10px)")}>{texto(xt, yp, perg, 24, CLARO, 600)}</g>'
        c += f'<g {aparece("s", .55, .64, "translateY(10px)")}>{texto(xt, yr, resp, 24, COR, 600)}{texto(xt, yr + 25, tec, 16, MEDIO)}</g>'
        # menu: linha de progresso enquanto resolve, marca de concluida ate o fim da rodada
        # no computador a linha se apaga e fica so a marca; no celular ela e a propria marca
        fica = 1 if estreito else 0
        fim = f"96.5%{{transform:scaleX(1);opacity:1}}" if fica else f"{min(pct(i, .99), 98):.2f}%{{transform:scaleX(1);opacity:0}}"
        css += (f"@keyframes g{i}{{0%,{a:.2f}%{{transform:scaleX(0);opacity:1;animation-timing-function:cubic-bezier(.4,0,.2,1)}}{pct(i, .56):.2f}%,{pct(i, .9):.2f}%{{transform:scaleX(1);opacity:1}}{fim}98.5%,100%{{transform:scaleX({1 - fica});opacity:{fica}}}}}.g{i}{{animation:g{i} {T}s infinite}}")
        if estreito:
            lw = (L - 56 - (K - 1) * 8) / K
            x = 28 + i * (lw + 8)
            c += f'<rect x="{n(x)}" y="548" width="{n(lw)}" height="4" fill="#ffffff26"/><rect class="g{i}" style="transform-origin:{n(x)}px 0" x="{n(x)}" y="548" width="{n(lw)}" height="4" fill="{COR}"/>'
        else:
            y = 204 + i * 48
            css += (f"@keyframes t{i}{{0%,{max(a - .2, 0):.2f}%{{fill:{MEDIO}}}{a + .8:.2f}%,{z - 1:.2f}%{{fill:{CLARO}}}{min(z + .2, 99.9):.2f}%,100%{{fill:{MEDIO}}}}}.t{i}{{animation:t{i} {T}s infinite}}"
                    f"@keyframes v{i}{{0%,{pct(i, .56):.2f}%{{stroke-dashoffset:28;animation-timing-function:cubic-bezier(.2,.8,.2,1)}}{pct(i, .64):.2f}%,96.5%{{stroke-dashoffset:0}}98.5%,100%{{stroke-dashoffset:28}}}}.v{i}{{stroke-dasharray:28;animation:v{i} {T}s infinite}}")
            c += f'<text class="t{i}" x="52" y="{y}" font-size="18" font-weight="600" fill="{MEDIO}">{nome}</text><path class="v{i}" d="M314 {y - 6}L320 {y}L331 {y - 13}" fill="none" stroke="{COR}" stroke-width="2.4"/>'
            c += f'<path d="M52 {y + 16}H332" stroke="#fff" stroke-opacity=".12"/><rect class="g{i}" style="transform-origin:52px 0" x="52" y="{y + 15}" width="280" height="2" fill="{COR}" opacity="0"/>'
    if estreito:
        c += texto(27, 66, "Lucas Leal", 50, CLARO, 600, 'letter-spacing="-1.2"') + texto(28, 98, "Analista de dados", 21, "#d5dbe2")
    else:
        c += texto(50, 92, "Lucas Leal", 56, CLARO, 600, 'letter-spacing="-1.4"') + texto(52, 125, "Analista de dados", 21, "#d5dbe2")
    t = "Lucas Leal, analista de dados. Pontos de dados se reorganizam para responder uma pergunta de cada projeto."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {L} {A}" role="img" aria-label="{t}"><title>{t}</title><style>{FONTE}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs>{DEFS}<clipPath id="q"><rect width="{L}" height="{A}" rx="10"/></clipPath></defs><g clip-path="url(#q)"><rect width="{L}" height="{A}" fill="url(#f)"/>{c}{pontos}</g></svg>\n')


# ---------- cartoes dos projetos ----------

PROJETOS = {
    "cybersentinel": ("CyberSentinel", ("Detecta ataques de força bruta", "e contas invadidas em tempo real."), "Python, LocalStack, Docker", radar),
    "roupas": ("Reconhecimento de roupas", ("Rede neural que classifica fotos", "em 10 tipos de peça."), "Python, TensorFlow, Gradio", camiseta),
    "circuit": ("Circuit", ("Linguagem própria para descrever", "e simular circuitos lógicos."), "Python, ANTLR, JavaScript", ondas),
    "cronograma": ("Meu Cronograma", ("Plantões, aulas e estágios", "em um só aplicativo."), "TypeScript, React Native, Expo", agenda),
}


def cartao(titulo, linhas, tec, figura):
    L, A, e, cx, cy = 410, 356, .82, 205, 104
    pts, (mx, my, w, h), rot = figura()
    sobe = 6 if rot and figura is agenda else 0
    c = f'<ellipse cx="{n(cx + mx * e)}" cy="{n(cy + my * e)}" rx="{n(w * e / 2 + 90)}" ry="{n(h * e / 2 + 80)}" fill="url(#l)"/>'
    c += f'<g transform="translate({cx} {cy + sobe}) scale({e})">'
    c += "".join(f'<rect x="{n(x - 4)}" y="{n(y - 4)}" width="8" height="8" rx="1.6" fill="{COR if d else PONTO}"/>' for x, y, d in pts)
    c += "".join(texto(x, y, t, 16, MEDIO, 600, 'text-anchor="middle"') for x, y, t in rot) + "</g>"
    c += f'<path d="M0 206H{L}V{A}H0z" fill="#0b0e14" fill-opacity=".55"/>'
    c += texto(26, 246, titulo, 25, CLARO, 600) + "".join(texto(26, 276 + i * 23, l, 18, "#d5dbe2") for i, l in enumerate(linhas)) + texto(26, 331, tec, 16, COR)
    t = f"{titulo}. {' '.join(linhas)} {tec}."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {L} {A}" role="img" aria-label="{t}"><title>{t}</title><style>{FONTE}</style><defs>{DEFS}<clipPath id="q"><rect width="{L}" height="{A}" rx="10"/></clipPath></defs>'
            f'<g clip-path="url(#q)"><rect width="{L}" height="{A}" fill="url(#f)"/>{c}</g></svg>\n')
