"""Desenha as maquinas do perfil em assets/.

As doze laminas nas costas do felino sao os ultimos doze meses de contribuicoes.

  python scripts/maquinas.py               busca os dados (usa GITHUB_TOKEN)
  python scripts/maquinas.py dados.json    usa uma resposta da API salva em arquivo
"""
import json
import math
import os
import random
import re
import sys
import urllib.request
from html import escape
from pathlib import Path

from movimento import Felino, cervo, curva, junta

ASSETS = Path(__file__).resolve().parent.parent / "assets"
USUARIO = "Luckleal"

LUZ = "#7fd3dc"                                  # unica cor de destaque
LUAR = '<radialGradient id="luz"><stop offset="0" stop-color="#cfe3e2" stop-opacity=".5"/><stop offset=".45" stop-color="#a9c6c8" stop-opacity=".2"/><stop offset="1" stop-color="#a9c6c8" stop-opacity="0"/></radialGradient>'
CLARO, MEDIO = "#eef2f2", "#a9b8bb"
PASSOS = 30                                      # quadros gravados por ciclo

# arquivo, titulo, descricao, tecnologias
PROJETOS = [
    ("cybersentinel", "CyberSentinel", ["Detecta ataques de força bruta e", "contas invadidas em tempo real."], "Python, LocalStack, Docker"),
    ("roupas", "Reconhecimento de roupas", ["Rede neural que classifica fotos", "em 10 tipos de peça."], "Python, TensorFlow, Gradio"),
    ("circuit", "Circuit", ["Linguagem própria para descrever e", "simular circuitos lógicos."], "Python, ANTLR, JavaScript"),
    ("cronograma", "Meu Cronograma", ["Plantões, aulas e estágios em um", "só aplicativo, com lembretes."], "TypeScript, React Native, Expo"),
]

ESTILO = """
text{font-family:'Segoe UI',system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif}
.ap{animation:ap .8s ease-out both}
@keyframes ap{from{opacity:0}}
"""
DEFS = """
<linearGradient id="chapa" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#dfe5e5"/><stop offset=".45" stop-color="#96a4a8"/><stop offset="1" stop-color="#4d5b61"/></linearGradient>
<linearGradient id="chapal" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#4b5a61"/><stop offset="1" stop-color="#27333a"/></linearGradient>
<linearGradient id="casco" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a474e"/><stop offset=".5" stop-color="#1d272d"/><stop offset="1" stop-color="#0d1317"/></linearGradient>
<linearGradient id="fundo" gradientUnits="userSpaceOnUse" x1="0" y1="-205" x2="0" y2="0"><stop offset="0" stop-color="#38454c"/><stop offset=".5" stop-color="#1d272d"/><stop offset="1" stop-color="#141c21"/></linearGradient>
<linearGradient id="fundol" gradientUnits="userSpaceOnUse" x1="0" y1="-160" x2="0" y2="0"><stop offset="0" stop-color="#11181c"/><stop offset="1" stop-color="#1b252b"/></linearGradient>
<linearGradient id="pele" gradientUnits="userSpaceOnUse" x1="0" y1="-195" x2="0" y2="0"><stop offset="0" stop-color="#5d6b71"/><stop offset=".35" stop-color="#93a1a5"/><stop offset=".62" stop-color="#a7b4b7"/><stop offset="1" stop-color="#76858a"/></linearGradient>
<linearGradient id="peleL" gradientUnits="userSpaceOnUse" x1="0" y1="-160" x2="0" y2="0"><stop offset="0" stop-color="#1a2429"/><stop offset=".45" stop-color="#2b383f"/><stop offset="1" stop-color="#3c4a51"/></linearGradient>
<linearGradient id="pata" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a9b6b9"/><stop offset="1" stop-color="#3b484e"/></linearGradient>
<linearGradient id="patal" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3d4a51"/><stop offset="1" stop-color="#1b252a"/></linearGradient>
<linearGradient id="cascol" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c262c"/><stop offset="1" stop-color="#10171b"/></linearGradient>
"""


# ---------- formas ----------

def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".").replace("-0", "0") if abs(v) < .05 else f"{v:.1f}".rstrip("0").rstrip(".")


def liso(pts, fecha=True, tensao=6):
    """Curva suave que passa por todos os pontos."""
    k = len(pts)
    p = (lambda i: pts[i % k]) if fecha else (lambda i: pts[max(0, min(k - 1, i))])
    d = f"M{n(pts[0][0])} {n(pts[0][1])}"
    for i in range(k if fecha else k - 1):
        a, b, c, e = p(i - 1), p(i), p(i + 1), p(i + 2)
        d += f"C{n(b[0] + (c[0] - a[0]) / tensao)} {n(b[1] + (c[1] - a[1]) / tensao)} {n(c[0] - (e[0] - b[0]) / tensao)} {n(c[1] - (e[1] - b[1]) / tensao)} {n(c[0])} {n(c[1])}"
    return d + ("Z" if fecha else "")


def forma(pts, cor, extra=""):
    return f'<path d="{liso(pts)}" fill="{cor}" {extra}/>'


def risco(pts, cor, w, extra=""):
    return f'<path d="{liso(pts, False)}" fill="none" stroke="{cor}" stroke-width="{w}" stroke-linecap="round" {extra}/>'


def osso(c, perfil, longe=False, chapa=(.08, .84), recuo=.74):
    """Segmento de perna: casco escuro com uma chapa clara por cima. perfil = (posicao, frente, tras)."""
    def corte(s):
        for (a, f0, t0), (b, f1, t1) in zip(perfil, perfil[1:]):
            if a <= s <= b:
                r = (s - a) / (b - a)
                return s, f0 + (f1 - f0) * r, t0 + (t1 - t0) * r
        return perfil[0] if s < perfil[0][0] else perfil[-1]

    def borda(pontos, f):
        return [(fr * f, p * c) for p, fr, _ in pontos] + [(-tr * f, p * c) for p, _, tr in reversed(pontos)]
    a, b = chapa
    dentro = [corte(a), *(p for p in perfil if a + .06 < p[0] < b - .06), corte(b)]
    return (forma(borda(perfil, 1), "url(#cascol)" if longe else "url(#casco)", 'stroke="#0a0f12" stroke-width="1"')
            + forma(borda(dentro, recuo), "url(#chapal)" if longe else "url(#chapa)"))


def texto(x, y, s, tam, cor=CLARO, peso=400, ancora="start", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" font-weight="{peso}" fill="{cor}" text-anchor="{ancora}" {extra}>{escape(s)}</text>'


# ---------- animacao ----------

class Cena:
    """Junta as animacoes gravadas quadro a quadro em CSS, que o GitHub aceita em imagens."""

    def __init__(self):
        self.css, self.defs = "", ""

    def grava(self, nome, func, dur):
        """func(u) devolve (x, y, graus) para u de 0 a 1."""
        quadros = [func(i / PASSOS) for i in range(PASSOS + 1)]
        saida, volta = [], 0
        for i, (x, y, g) in enumerate(quadros):
            if i:
                while g + volta - saida[-1][2] > 180:
                    volta -= 360
                while g + volta - saida[-1][2] < -180:
                    volta += 360
            saida.append((x, y, g + volta))
        passos = "".join(f"{n(100 * i / PASSOS)}%{{transform:translate({n(x)}px,{n(y)}px) rotate({n(g)}deg)}}" for i, (x, y, g) in enumerate(saida))
        self.css += f"@keyframes {nome}{{{passos}}}.{nome}{{animation:{nome} {dur}s linear infinite}}\n"
        return lambda fase=0: self._grupo(nome, func, dur, fase)

    def _grupo(self, nome, func, dur, fase):
        x, y, g = func(-fase % 1)
        atraso = (fase % 1 - 1) * dur if fase % 1 else 0
        return f'<g class="{nome}" style="animation-delay:{atraso:.3f}s" transform="translate({n(x)} {n(y)}) rotate({n(g)})">'

    def rola(self, conteudo, l, dur):
        """Repete o conteudo a cada l e o faz correr para a direita, pois os animais andam para a esquerda."""
        nome = f"r{l}"
        if f"@keyframes {nome}{{" not in self.css:
            self.css += f"@keyframes {nome}{{from{{transform:translateX(-{l}px)}}}}\n"
        return f'<g style="animation:{nome} {dur:.2f}s linear infinite">{conteudo}</g>'

    def svg(self, l, a, descricao, corpo, ceu):
        d = escape(descricao, quote=True)
        paradas = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in ceu)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {l} {a}" role="img" aria-label="{d}"><title>{d}</title><style>{ESTILO}{self.css}'
                f'@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style><defs>{DEFS}{self.defs}<linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1">{paradas}</linearGradient>'
                f'<clipPath id="q"><rect width="{l}" height="{a}" rx="10"/></clipPath></defs><g clip-path="url(#q)"><rect width="{l}" height="{a}" fill="url(#ceu)"/>' + "\n".join(corpo) + "</g></svg>\n")


def giro(a, b):
    """Rotacao que leva um segmento desenhado para baixo ate a direcao a->b (y para cima)."""
    return math.degrees(math.atan2(-(b[0] - a[0]), -(b[1] - a[1])))


def membro(cena, prefixo, pose, dur):
    """Grava uma perna inteira: a raiz anda, cada junta so gira. Devolve funcao que monta a perna."""
    def raiz(u):
        p = pose(u)
        return p[0][0], -p[0][1], giro(p[0], p[1])

    def dobra(i):
        return lambda u: (0, comprimentos[i - 1], giro(pose(u)[i], pose(u)[i + 1]) - giro(pose(u)[i - 1], pose(u)[i]))
    p0 = pose(0)
    comprimentos = [math.dist(p0[i], p0[i + 1]) for i in range(len(p0) - 1)]
    juntas = [cena.grava(prefixo + "0", raiz, dur)] + [cena.grava(f"{prefixo}{i}", dobra(i), dur) for i in range(1, len(comprimentos))]

    def monta(fase, desenhos, ordem_inversa=True):
        s = ""
        for g, des in reversed(list(zip(juntas, desenhos))):
            s = g(fase) + s + des + "</g>"       # o osso de cima cobre a junta do de baixo
        return s
    return monta, comprimentos


# ---------- pele: contorno unico que se deforma com as juntas ----------

QUADROS = 20


def molda(func, dur, cor, fase=0, extra=""):
    """Forma cujo contorno e redesenhado a cada quadro. func(u) devolve sempre o mesmo numero de pontos."""
    ds = [liso(func(i / QUADROS - fase)) for i in range(QUADROS)]
    return f'<path d="{ds[0]}" fill="{cor}" {extra}><animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="{";".join(ds + ds[:1])}"/></path>'


def traca(func, dur, cor, largura, fase=0, extra=""):
    """Linha aberta que acompanha o corpo, para frisos e gomos."""
    ds = ["M" + "L".join(f"{n(x)} {n(y)}" for x, y in func(i / QUADROS - fase)) for i in range(QUADROS)]
    return f'<path d="{ds[0]}" fill="none" stroke="{cor}" stroke-width="{largura}" {extra}><animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="{";".join(ds + ds[:1])}"/></path>'


def friso(juntas, perfil, s, f=.82, t=.74):
    p = faixa(juntas, perfil, f, t, (s - .01, s + .01))
    return [p[1], p[-2]]


def eixo(juntas, s):
    """Ponto e normal da linha central na posicao s (0 = raiz, 1 = primeira junta...), com cantos arredondados."""
    k = len(juntas) - 1

    def reta(v):
        i = max(0, min(k - 1, int(math.floor(v))))
        (x0, y0), (x1, y1) = juntas[i], juntas[i + 1]
        return x0 + (x1 - x0) * (v - i), y0 + (y1 - y0) * (v - i)
    r = .2
    pts = [reta(s + d * r) for d in (-1, -.5, 0, .5, 1)]
    x, y = (sum(p[i] for p in pts) / 5 for i in (0, 1))
    dx, dy = pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]
    c = math.hypot(dx, dy) or 1
    return x, y, -dy / c, dx / c                  # normal aponta para a frente do animal


def faixa(juntas, perfil, frente=1, tras=1, corte=None, ponta=0, passo=.24):
    """Contorno da perna; frente e tras (0 a 1, ou negativos) recortam uma chapa dentro dela."""
    a, b = corte or (perfil[0][0], perfil[-1][0])

    def larg(s):
        for (s0, f0, t0), (s1, f1, t1) in zip(perfil, perfil[1:]):
            if s <= s1:
                r = max(0, (s - s0) / (s1 - s0))
                r = r * r * (3 - 2 * r)
                return f0 + (f1 - f0) * r, t0 + (t1 - t0) * r
        return perfil[-1][1:]
    n = max(3, round((b - a) / passo))
    ida, volta = [], []
    for i in range(n + 1):
        s = a + (b - a) * i / n
        x, y, nx, ny = eixo(juntas, s)
        f, t = larg(s)
        if ponta:                                # extremidades arredondadas em vez de corte reto
            e = min(1, i / n / ponta, (n - i) / n / (ponta * .5))
            e = .1 + .9 * math.sqrt(1 - (1 - e) ** 2)
            f, t = f * e, t * e
        ida.append((x + nx * f * frente, -(y + ny * f * frente)))
        volta.append((x - nx * t * tras, -(y - ny * t * tras)))
    return ida + volta[::-1]


def pata(juntas, t=1):
    """Pata larga e baixa, apoiada nos dedos."""
    (x0, y0), (x1, y1) = juntas[-2], juntas[-1]
    c = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / c, (y1 - y0) / c
    molde = [(-11, 2), (-7, 11), (4, 13), (15, 11.5), (25, 6), (28, 0), (25, -5), (12, -5.5), (-3, -5.5), (-10, -4)]
    return [(x0 + (p * ux - q * uy) * t, -(y0 + (p * uy + q * ux) * t)) for p, q in molde]


# ---------- felino ----------

CICLO = 1.5
# posicao ao longo da perna, largura a frente, largura atras
PELE = {
    "tras": [(-.42, 24, 30), (0, 41, 38), (.45, 44, 36), (.85, 31, 29), (1.1, 21, 28), (1.45, 13, 20), (1.8, 9.5, 11), (2.02, 10, 13), (2.3, 8.5, 9), (2.7, 8.5, 8), (3.02, 10, 8)],
    "frente": [(-.42, 26, 28), (0, 30, 32), (.5, 27, 32), (.9, 19, 25), (1.15, 15.5, 18), (1.5, 13, 14), (1.85, 10.5, 11), (2.1, 10.5, 11), (2.5, 9.5, 9.5), (3.02, 10.5, 9)],
}
COSTAS = [(-50, -160), (-44, -182), (-14, -197), (40, -201), (95, -197), (145, -194)]


def desenha_felino(cena, meses):
    b = Felino()
    qx = {"tras": 0, "frente": b.tronco}

    def juntas(qual, u):
        return [(x + qx[qual], y) for x, y in b.pose(qual, u)]
    fase = {("tras", 0): 0, ("frente", 0): b.fases["frente"], ("tras", 1): .5, ("frente", 1): .5 + b.fases["frente"]}

    def perna(qual, longe):
        f, pele = fase[qual, longe], PELE[qual]
        casco = "url(#fundol)" if longe else "url(#fundo)"
        m = lambda g, cor, extra="": molda(g, CICLO, cor, f, extra)
        s = m(lambda u: pata(juntas(qual, u)), "url(#patal)" if longe else "url(#pata)", 'stroke="#0a0f12" stroke-width=".8"')
        if not longe:                            # vincos entre os dedos
            for k in (13, 19):
                def vinco(u, k=k):
                    (x0, y0), (x1, y1) = juntas(qual, u)[-2:]
                    c = math.hypot(x1 - x0, y1 - y0)
                    ux, uy = (x1 - x0) / c, (y1 - y0) / c
                    return [(x0 + p * ux - q * uy, -(y0 + p * uy + q * ux)) for p, q in ((k, 7), (k + 1.6, 2), (k + 1, -4.5), (k, 1))]
                s += m(vinco, "#0a0f12")
        s += m(lambda u: faixa(juntas(qual, u), pele), casco)
        # uma so chapa flexivel, da coxa ou do ombro ate perto da pata
        alto = -.3 if qual == "tras" else -.38
        s += m(lambda u: faixa(juntas(qual, u), pele, .8, .72, (alto, 2.96), .2), "url(#peleL)" if longe else "url(#pele)")
        if not longe:                            # luz na borda da frente e frisos finos nas dobras
            s += m(lambda u: faixa(juntas(qual, u), pele, .74, -.34, (alto + .3, 1.9), .3), "#eef3f3", 'opacity=".22"')
            for k in (.74, .9, 1.06, 1.9, 2.06):
                s += traca(lambda u, k=k: friso(juntas(qual, u), pele, k), CICLO, "#1a2429", 1.8, f)
        return s

    def cernelha(u):
        """Quanto cada escapula empurra a linha das costas: sobe sob a perna que carrega o peso."""
        return [max(0, math.cos(2 * math.pi * (u - fase["frente", k] - .33))) for k in (0, 1)]

    def corpo(u):
        p, l = cernelha(u)
        y = 1.6 * math.cos(4 * math.pi * (u - .33))
        k = 1.5 * math.sin(2 * math.pi * (u - .1))   # a coluna ondula de leve
        alto = 7 * max(p, l)
        return ([(x, yy - y - k * x / 145) for x, yy in COSTAS]
                + [(185, -198 - alto * .7), (212, -204 - alto), (240, -203 - alto * .4), (266, -206), (288, -212), (294, -184), (276, -158), (262, -132), (246, -104), (216, -84), (172, -78 + k), (112, -88 + 1.6 * k), (60, -106 + k), (22, -118), (-22, -128), (-46, -142)])

    s = [perna("tras", 1), perna("frente", 1)]
    # cauda: cai junto das pernas e a onda chega atrasada na ponta
    def cauda(u):
        x, y, ang, linha = -40, -176, -34, []
        for i in range(13):
            linha.append((x, y, ang))
            onda = (.3 + i * .32) * math.sin(2 * math.pi * (u - .06 * i))
            ang += [10, 8, 6, 4, 2, 0, -3, -7, -11, -14, -15, -14, -12][i] + onda
            x, y = x + 14.5 * math.sin(ang * math.pi / 180), y + 14.5 * math.cos(ang * math.pi / 180)
        w = lambda i: 9.5 - i * .42
        lado = lambda sg: [(px + sg * math.cos(g * math.pi / 180) * w(i), py - sg * math.sin(g * math.pi / 180) * w(i)) for i, (px, py, g) in enumerate(linha)]
        return lado(1) + lado(-1)[::-1]
    s.append(molda(cauda, CICLO, "url(#fundo)"))

    def meio_cauda(u):
        c = cauda(u)
        return [((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) for p, q in zip(c[:13], c[:12:-1])]
    s.append(traca(meio_cauda, CICLO, "#7f8d92", 9, 0, 'stroke-dasharray="11 3.5" opacity=".75"'))
    # laminas dorsais, uma por mes, inclinadas para tras
    maior = max(q for _, q in meses) or 1
    topo = lambda x: -198 - 3 * math.sin(math.pi * (x + 20) / 190)
    laminas = ""
    for i, (_, q) in enumerate(reversed(meses)):
        x = 160 - i * 14.6
        h, y = 4 + 21 * q / maior, topo(x) + 8
        laminas += f'<path d="M{x - 6:.1f} {y:.1f}Q{x - 8 - h * .3:.1f} {y - h * .55 - 3:.1f} {x - 9 - h * .7:.1f} {y - h - 5:.1f}Q{x + 1:.1f} {y - h * .7 - 3:.1f} {x + 7:.1f} {y:.1f}Z" fill="{LUZ if q else "#33424a"}"/>'
    balanco = cena.grava("b", lambda u: (0, -1.6 * math.cos(4 * math.pi * (u - .33)), 0), CICLO)
    s += [balanco() + laminas + "</g>", molda(corpo, CICLO, "url(#casco)")]
    # costelas: a caixa toracica sobe e desce com o corpo
    costelas = ""
    for k in range(6):
        x = 40 + k * 21.5
        y1 = -108 + k * 3.4
        costelas += f'<path d="M{x} -188C{x + 6} -186 {x + 12} -186 {x + 17} -188C{x + 22} -165 {x + 18} -140 {x + 8} {y1 + 5}C{x + 2} {y1 + 6} {x - 4} {y1 + 3} {x - 8} {y1}C{x + 1} -140 {x + 5} -165 {x} -188Z" fill="url(#pele)" opacity="{.5 + k * .05:.2f}"/>'
    s.append(balanco() + costelas + risco([(24, -122), (70, -104), (130, -90), (196, -84)], LUZ, 1.2, 'opacity=".5"') + "</g>")
    # cabeca e pescoco: quase parados, com atraso; o olhar fica firme
    s.append(cena.grava("h", lambda u: (0, -1.1 * math.cos(4 * math.pi * (u - .42)), .8 * math.sin(4 * math.pi * (u - .42))), CICLO)())
    for k in range(3):
        x = 232 + k * 16
        s.append(forma([(x, -200 - k * 3), (x + 12, -203 - k * 4), (x + 21, -186 - k * 4), (x + 13, -158 - k * 6), (x + 2, -144 - k * 9), (x + 5, -172 - k * 4)], "url(#chapa)", f'opacity="{.66 + .09 * k:.2f}"'))
    cabeca = (forma([(276, -232), (276, -246), (283, -248), (291, -240), (292, -231)], "url(#chapal)")
             + forma([(268, -206), (274, -226), (290, -238), (310, -239), (327, -230), (340, -219), (350, -212), (353, -202), (350, -190), (342, -178), (328, -173), (308, -172), (288, -176), (272, -188)], "url(#casco)", 'stroke="#0a0f12"')
             + forma([(284, -226), (296, -235), (311, -235), (326, -226), (339, -215), (348, -208), (347, -200), (336, -199), (324, -204), (306, -212)], "url(#chapa)")
             + forma([(277, -206), (290, -210), (304, -203), (313, -193), (311, -181), (296, -178), (281, -186)], "url(#chapa)", 'opacity=".78"')
             + forma([(322, -183), (334, -184), (343, -186), (338, -177), (326, -176)], "url(#chapa)", 'opacity=".7"')
             + forma([(285, -232), (284, -249), (293, -250), (302, -241), (304, -232)], "url(#chapa)") + forma([(289, -234), (289, -244), (296, -240), (298, -234)], "#1b252a")
             + risco([(350, -193), (338, -190), (322, -191)], "#05080a", 1.8) + forma([(346, -210), (353, -206), (351, -200), (346, -203)], "#0a0f12")
             + f'<path d="M311 -215L326 -210L322 -206.5L313 -209Z" fill="{LUZ}"/><path d="M308 -217L329 -208" stroke="{LUZ}" stroke-width="7" opacity=".14" stroke-linecap="round"/>')
    s.append(f'<g transform="translate(4 12)">{cabeca}</g></g>')
    s += [perna("tras", 0), perna("frente", 0)]
    return "".join(s)


# ---------- cervo ----------

def desenha_cervo(cena):
    bicho, dur = cervo(), .78
    ft, ff, lt, lf = bicho.fases

    pele = {"tras": [(-.4, 14, 20), (0, 27, 26), (.45, 24, 24), (.85, 13, 15), (1.1, 9, 14), (1.45, 5.5, 8.5), (1.85, 4.6, 6), (2.02, 5, 7), (2.3, 4, 4.4), (2.8, 3.8, 3.8), (3.02, 5, 4.4)],
            "frente": [(-.4, 16, 16), (0, 20, 20), (.5, 15, 18), (.9, 9, 12), (1.15, 8, 9), (1.5, 6, 6.4), (1.85, 5, 5), (2.05, 5.6, 5.2), (2.3, 4, 4), (2.8, 3.6, 3.6), (3.02, 4.8, 4.2)]}

    def perna(qual, longe):
        fase = {("tras", 0): ft, ("frente", 0): ff, ("tras", 1): lt, ("frente", 1): lf}[qual, longe]
        base, p = (ft if qual == "tras" else ff), pele[qual]
        juntas = lambda u: bicho.quadro(u + base)["perto_" + qual]
        m = lambda g, cor: molda(g, dur, cor, fase)

        def casco(u):
            (x0, y0), (x1, y1) = juntas(u)[-2:]
            c = math.hypot(x1 - x0, y1 - y0)
            ux, uy = (x1 - x0) / c, (y1 - y0) / c
            return [(x0 + a * ux - b * uy, -(y0 + a * uy + b * ux)) for a, b in ((-4, 6), (5, 6), (14, -1), (14, -4.5), (0, -4.5), (-4, 0))]
        r = m(casco, "#0c1114" if longe else "#1a2429") + m(lambda u: faixa(juntas(u), p), "url(#fundol)" if longe else "url(#fundo)")
        r += m(lambda u: faixa(juntas(u), p, .76, .7, (-.3, 2.94), .2), "url(#peleL)" if longe else "url(#pele)")
        return r + ("" if longe else "".join(traca(lambda u, k=k: friso(juntas(u), p, k), dur, "#1a2429", 1.5, fase) for k in (.8, .98, 1.94, 2.08)))

    def tronco(u):
        q = bicho.quadro(u)
        return 0, -q["quadril"][1], giro(q["quadril"], q["peito"]) - giro((0, bicho.quadril), (bicho.tronco, bicho.ombro))
    corpo = cena.grava("c", tronco, dur)
    cabeca = cena.grava("h", lambda u: (1.5 * math.sin(4 * math.pi * (u - .1)), -.4 * (bicho.quadro(u - .08)["peito"][1] - bicho.ombro), 1.3 * math.sin(4 * math.pi * (u - .12))), dur)
    h, o = bicho.quadril, bicho.ombro
    s = [perna("tras", 1), perna("frente", 1), corpo() + f'<g transform="translate(0 {h:.1f})">']
    cima, L = -h, bicho.tronco
    contorno = [(-30, cima - 6), (-18, cima - 26), (20, cima - 32), (70, cima - 27), (L - 24, cima - 30), (L + 8, cima - 38), (L + 30, cima - 14), (L + 24, -o + 18), (L - 8, -o + 40), (80, -o + 38), (30, -o + 20), (-16, cima + 18)]
    s.append(forma([(-28, cima - 16), (-44, cima - 12), (-42, cima + 4), (-30, cima)], "url(#chapa)"))
    s.append(forma(contorno, "url(#casco)", 'stroke="#0a0f12"'))
    for k in range(5):
        x = 34 + k * 22
        s.append(forma([(x, cima - 27), (x + 17, cima - 27), (x + 19, cima), (x + 9, -o + 25 + k), (x - 5, -o + 22 + k), (x + 2, cima)], "url(#chapa)", f'opacity="{.62 + .07 * k:.2f}"'))
    # pescoco, cabeca e galhada
    s.append(forma([(L - 6, cima - 34), (L + 22, cima - 62), (L + 38, cima - 94), (L + 58, cima - 90), (L + 54, cima - 56), (L + 40, cima - 16), (L + 16, cima + 14)], "url(#casco)", 'stroke="#0a0f12"'))
    s += [forma([(L + 6 + k * 10, cima - 38 - k * 19), (L + 17 + k * 9, cima - 50 - k * 17), (L + 44 + k * 4, cima - 28 - k * 18), (L + 38 + k * 5, cima - 14 - k * 18)], "url(#chapa)", f'opacity="{.7 + .08 * k:.2f}"') for k in range(3)]
    x, y = L + 46, cima - 96
    galho = [[(0, -8), (-16, -30), (-20, -58), (-6, -84)], [(-15, -28), (2, -36), (12, -50)], [(-20, -54), (-36, -66), (-40, -82)], [(-17, -66), (4, -72), (12, -86)]]
    desloca = lambda pts, dx: [(x + px + dx, y + py) for px, py in pts]
    s.append(cabeca() + "".join(risco(desloca(g, 9), "#3f4e55", 3.4) for g in galho) + forma([(x - 6, y - 4), (x - 26, y - 14), (x - 22, y - 2)], "url(#chapa)")
             + forma([(x - 12, y + 2), (x - 6, y - 11), (x + 12, y - 12), (x + 30, y + 3), (x + 46, y + 13), (x + 44, y + 22), (x + 24, y + 21), (x + 4, y + 18)], "url(#casco)", 'stroke="#0a0f12"')
             + forma([(x - 4, y - 8), (x + 12, y - 10), (x + 30, y + 4), (x + 43, y + 13), (x + 24, y + 11), (x + 6, y + 5)], "url(#chapa)")
             + "".join(risco(desloca(g, 0), "#c5cfd0", 3.8) for g in galho) + f'<ellipse cx="{x + 12}" cy="{y + 1}" rx="4" ry="2" fill="{LUZ}"/></g></g></g>')
    return "".join(s) + perna("tras", 0) + perna("frente", 0), bicho.tras.passada / dur


# ---------- aranha e besouro, vistos de cima, andando para cima ----------

def molda_d(func, dur, cor, extra=""):
    """Como molda, mas func(u) ja devolve o desenho pronto."""
    ds = [func(i / QUADROS) for i in range(QUADROS)]
    return f'<path d="{ds[0]}" fill="{cor}" {extra}><animate attributeName="d" dur="{dur}s" repeatCount="indefinite" values="{";".join(ds + ds[:1])}"/></path>'


def andarilho(pernas, apoio, passada, dur, corpo, perfil, altura, ergue, tomba, fim=2.5, frisos=(.84, 1.1, 1.92)):
    """Pernas de aranha ou besouro vistas de cima, resolvidas em tres dimensoes.

    pernas: (quadril x, y, pe x, y, (femur, tibia, tarso), inclinacao do tarso, fase). A pata fica
    presa ao chao no apoio; o corpo oscila por cima dela. O joelho fica no alto, por isso a perna
    encurta ao erguer e a sombra se afasta dela.
    """
    def juntas(perna, lado, u):
        qx, qy, px, py, (l1, l2, l3), incl, fase = perna
        cx, cy, g = corpo(u)
        g = math.radians(g)
        x, y = lado * qx, qy
        q = (cx + x * math.cos(g) - y * math.sin(g), cy + x * math.sin(g) + y * math.cos(g))
        r = (u + fase + (.5 if lado < 0 else 0)) % 1
        z, dentro = 0, 0
        if r < apoio:
            yy = py + passada * (r - apoio / 2)
        else:                                    # balanco: sai e chega ja na velocidade do chao
            k = (r - apoio) / (1 - apoio)
            m = -(1 - apoio) / apoio
            j = (k**3 - 2 * k * k + k) * m + 3 * k * k - 2 * k**3 + (k**3 - k * k) * m
            yy = py + passada * apoio * (.5 - j)
            z = ergue * math.sin(math.pi * k**.8) ** 1.3
            dentro = .1 * math.sin(math.pi * k)
        p = (lado * px * (1 - dentro), yy)
        dx, dy = p[0] - q[0], p[1] - q[1]
        d = math.hypot(dx, dy) or 1
        ux, uy = dx / d, dy / d
        i = math.radians(incl - 16 * z / ergue)  # a ponta se solta por ultimo
        torn = (d - l3 * math.cos(i), z + l3 * math.sin(i))
        joelho = junta((0, altura), torn, l1, l2, 1)
        nx, ny = -uy, ux
        if (nx * p[0] + ny * p[1]) * 1 < 0:
            nx, ny = -nx, -ny
        sinal = tomba if ny * p[1] > 0 else -tomba

        def topo(ponto, esc=1):
            r, h = ponto
            acima = h - altura * (1 - r / d) - z * r / d
            return (q[0] + ux * r + nx * sinal * acima, q[1] + uy * r + ny * sinal * acima, h)
        return [topo((0, altura)), topo(joelho), topo(torn), topo((d, z))]
    plano = lambda js: [(x, -y) for x, y, _ in js]

    def sombra(js):
        chao_ = [(x + h * .5, -(y + h * .28)) for x, y, h in js]
        return [(x, -y) for x, y, *_ in (eixo(chao_, i * .25) for i in range(13))]
    fundo = frente = ""
    for perna in pernas:
        for lado in (1, -1):
            jj = lambda u, p=perna, l=lado: juntas(p, l, u)
            fundo += traca(lambda u: sombra(jj(u)), dur, "#0a1013", 7, 0, 'stroke-linejoin="round" stroke-linecap="round" opacity=".3"')
            frente += molda(lambda u: faixa(plano(jj(u)), perfil, passo=.22), dur, "#141c21")
            frente += molda(lambda u: faixa(plano(jj(u)), perfil, .66, .66, (.12, fim), .16, .3), dur, "url(#chapa)")
            frente += "".join(traca(lambda u, k=k: friso(plano(jj(u)), perfil, k, .9, .9), dur, "#141c21", 2) for k in frisos)
            if fim < 2:                          # tarso fino, de varias pecas, que se arrasta atras
                frente += traca(lambda u: [eixo(plano(jj(u)), 2.1 + .16 * i)[:2] for i in range(6)], dur, "#a3b0b4", 2.6, 0, 'transform="scale(1 -1)" stroke-dasharray="4.6 1.4"')
    return fundo, frente, passada / dur


def desenha_aranha(cena):
    # pata no chao em 65% do passo, como medido em Grammostola; pernas 1 e 3 de um lado com 2 e 4 do outro
    dur = 1.25
    corpo = lambda u: (1.5 * math.sin(2 * math.pi * u), .9 * math.cos(4 * math.pi * u), 1.6 * math.sin(2 * math.pi * (u + .1)))
    atraso = .055                                # a onda corre de tras para a frente
    pernas = [(9, -15, 46, -100, (46, 46, 34), 58, 0), (13, -8, 86, -48, (42, 40, 32), 58, .5 + atraso),
              (13, 1, 82, 22, (36, 34, 28), 58, 2 * atraso), (10, 9, 60, 98, (50, 50, 36), 56, .5 + 3 * atraso)]
    perfil = [(-.1, 5, 5), (.35, 6.4, 6.4), (.9, 5, 5), (1.05, 5.4, 5.4), (1.5, 4.6, 4.6), (1.95, 3.4, 3.4), (2.1, 3.4, 3.4), (2.7, 2.2, 2.2), (3, .9, .9)]
    fundo, frente, v = andarilho(pernas, .65, 62, dur, corpo, perfil, 13, 17, .42)
    tronco = cena.grava("c", corpo, dur)
    # o abdome pesa: acompanha o corpo com atraso
    abdome = cena.grava("ab", lambda u: (0, 9, -3.4 * math.sin(2 * math.pi * (u - .08))), dur)
    palpo = [cena.grava(f"pp{k}", lambda u, k=k: (k * 5, -25, k * 10 + 9 * math.sin(2 * math.pi * (u * 2 + (.25 if k > 0 else 0)))), dur) for k in (1, -1)]
    s = '<ellipse cx="9" cy="24" rx="27" ry="56" fill="#0a1013" opacity=".35"/>' + fundo + frente + tronco()
    s += "".join(g() + '<path d="M-2.6 2Q-3.4 -9 -1 -17Q0 -19 1 -17Q3.4 -9 2.6 2Z" fill="#8b999d" stroke="#141c21"/></g>' for g in palpo)
    s += abdome() + forma([(0, -3), (17, 5), (26, 30), (17, 57), (0, 68), (-17, 57), (-26, 30), (-17, 5)], "url(#casco)", 'stroke="#0a0f12"')
    s += "".join(forma([(0, 5 + k * 14), (15 - abs(k - 1) * 2, 10 + k * 14), (16 - k * 2, 19 + k * 13), (0, 16 + k * 14), (-16 + k * 2, 19 + k * 13), (-15 + abs(k - 1) * 2, 10 + k * 14)], "url(#chapa)", f'opacity="{.95 - .12 * k:.2f}"') for k in range(4)) + "</g>"
    s += forma([(0, -30), (12, -24), (17, -6), (10, 10), (0, 13), (-10, 10), (-17, -6), (-12, -24)], "url(#casco)", 'stroke="#0a0f12"') + forma([(0, -22), (8, -17), (11, -4), (0, 6), (-11, -4), (-8, -17)], "url(#chapa)")
    s += "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{LUZ}"/>' for x, y, r in ((-3.6, -26, 1.9), (3.6, -26, 1.9), (-8.4, -21.5, 1.3), (8.4, -21.5, 1.3)))
    return s + "</g>", v


def desenha_besouro(cena):
    # tripe alternado: frente e tras de um lado com a do meio do outro; o corpo gira de leve a cada troca
    dur = 1.0
    corpo = lambda u: (1.7 * math.sin(2 * math.pi * u), .8 * math.cos(4 * math.pi * u), 2.4 * math.sin(2 * math.pi * (u + .08)))
    pernas = [(17, -34, 60, -92, (37, 34, 25), 30, 0), (24, -10, 90, -2, (40, 38, 28), 30, .54), (22, 14, 78, 84, (48, 46, 32), 28, .06)]
    perfil = [(-.1, 5.4, 5.4), (.45, 7.6, 7.6), (.88, 5.2, 5.2), (1.02, 4.8, 4.8), (1.7, 5.8, 5.8), (1.98, 5.4, 5.4), (2.1, 2.6, 2.6), (2.85, 2.2, 2.2), (3, 1, 1)]
    fundo, frente, v = andarilho(pernas, .6, 56, dur, corpo, perfil, 9, 13, .6, 1.93, (.94, 1.06))
    tronco = cena.grava("c", corpo, dur)
    cabeca = cena.grava("cb", lambda u: (0, -46, -2.6 * math.sin(2 * math.pi * (u - .02))), dur)
    s = '<ellipse cx="9" cy="14" rx="38" ry="66" fill="#0a1013" opacity=".35"/>' + fundo + frente + tronco()

    def antena(u, lado):                         # a base se move e a ponta vai atras
        x, y, g, pts = lado * 7, -62, lado * 24, [(lado * 7, -62)]
        for i in range(7):
            onda = 7 * math.sin(2 * math.pi * (u + (.5 if lado < 0 else 0) - .09 * i))
            g += lado * 6 + onda * (.5 + i * .12)
            x, y = x + 6.4 * math.sin(math.radians(g)), y - 6.4 * math.cos(math.radians(g))
            pts.append((x, y))
        return pts
    s += "".join(traca(lambda u, l=l: antena(u, l), dur, "#8b999d", 2.4, 0, 'stroke-linejoin="round" stroke-linecap="round"') for l in (1, -1))
    s += cabeca() + forma([(0, -22), (12, -17), (15, -3), (0, 4), (-15, -3), (-12, -17)], "url(#casco)", 'stroke="#0a0f12"') + f'<circle cx="-10" cy="-12" r="2.4" fill="{LUZ}"/><circle cx="10" cy="-12" r="2.4" fill="{LUZ}"/></g>'
    s += forma([(0, -54), (24, -46), (31, -26), (0, -20), (-31, -26), (-24, -46)], "url(#chapa)", 'stroke="#0a0f12"')
    for e in (1, -1):
        s += forma([(e * 1, -20), (e * 24, -21), (e * 35, 4), (e * 31, 38), (e * 14, 62), (e * 1, 68)], "url(#casco)", 'stroke="#0a0f12"') + forma([(e * 4, -14), (e * 22, -15), (e * 30, 5), (e * 26, 35), (e * 12, 54), (e * 4, 58)], "url(#chapa)", 'opacity=".9"')
        s += risco([(e * 12, -10), (e * 16, 14), (e * 10, 48)], "#3c494f", 1.4) + risco([(e * 21, -8), (e * 25, 12), (e * 18, 40)], "#3c494f", 1.4)
    return s + "</g>", v


# ---------- gaviao de frente ----------

def desenha_gaviao(cena):
    """O ombro puxa e o resto da asa vem atras: antebraco, mao e, por ultimo, a ponta das penas.

    A asa desce de uma vez e sobe devagar, dobrada e mais curta, para nao empurrar o ar para baixo.
    """
    dur = 1.3
    batida = [(0, -40), (.1, -33), (.24, 6), (.36, 27), (.46, 26), (.62, 6), (.8, -24), (.92, -39)]
    A = lambda u: curva(batida, u)
    dobra = lambda u: curva([(0, .1), (.12, 0), (.34, 0), (.48, .45), (.64, 1), (.8, .7), (.92, .25)], u)
    giro_ = lambda u: (A(u + .02) - A(u - .02)) / .04 / 360    # velocidade da batida
    corpo = lambda u: 6 * math.cos(2 * math.pi * (u - .04))

    def braco(u):
        d = dobra(u)
        angs = (A(u) - 4 * d, A(u - .045) * .85 + 20 * d, A(u - .09) * 1.1 + 40 * d)
        comps = (40, 54 * (1 - .14 * d), 40 * (1 - .22 * d))
        x, y, pts = 9, -8, [(9, -8)]
        for g, c in zip(angs, comps):
            x, y = x + c * math.cos(math.radians(g)), y + c * math.sin(math.radians(g))
            pts.append((x, y))
        return pts, angs

    def pena(x, y, comp, graus, curvar, w):
        """Pena que se curva ao longo do comprimento."""
        def eixo_(r):
            g = math.radians(graus + curvar * r * .5)
            return x + comp * r * math.cos(g), y + comp * r * math.sin(g)
        (bx, by), (mx, my), (tx, ty) = eixo_(0), eixo_(.62), eixo_(1)
        g0, g1 = math.radians(graus), math.radians(graus + curvar * .62)
        lado = lambda px, py, g, q: f"{n(px - q * math.sin(g))} {n(py + q * math.cos(g))}"
        return f"M{lado(bx, by, g0, -w * .4)}Q{lado(mx, my, g1, -w * 1.05)} {n(tx)} {n(ty)}Q{lado(mx, my, g1, w)} {lado(bx, by, g0, w * .4)}Z"

    def na_asa(k):
        """k de 0 (junto ao corpo) a 17 (ponta)."""
        r = k / 17

        def f(u):
            pts, (g1, g2, g3) = braco(u)
            curvar = -9.5 * giro_(u - .06 - .05 * r) * (.35 + r)
            d = dobra(u)
            if k < 9:                            # secundarias, no umero e antebraco
                q = k / 9
                s_ = q * 2
                i = int(s_)
                (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                x, y = x0 + (x1 - x0) * (s_ - i), y0 + (y1 - y0) * (s_ - i)
                graus = 96 + (g2 * .75 - 14) * q
                return pena(x, y, 42 + 8 * q, graus, curvar, 5.4)
            q = (k - 9) / 8                      # primarias, na mao: abrem em leque e fecham na subida
            (x0, y0), (x1, y1) = pts[2], pts[3]
            x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q
            abre = (76 - 70 * q**.85) * (1 - .1 * d) + 16 * d * q
            return pena(x, y, 56 + 20 * math.sin(math.pi * (.2 + .55 * q)), g3 + abre, curvar, 5 - q)
        return f
    contorno = 'stroke="#141c21" stroke-width=".8"'
    larg = [(-.1, 8, 9), (.5, 8, 9), (1, 7, 7), (1.5, 6, 6.4), (2, 6, 5), (2.6, 4, 4), (3, 1.4, 1.4)]
    osso_ = lambda u: [(x, -y) for x, y in braco(u)[0]]
    asa = "".join(molda_d(na_asa(k), dur, "url(#chapa)", contorno) for k in range(17, -1, -1))
    asa += molda(lambda u: faixa(osso_(u), larg), dur, "url(#casco)", 0, 'stroke="#0a0f12"')
    asa += molda(lambda u: faixa(osso_(u), larg, .5, .5, (.25, 2.8), .2), dur, "url(#chapa)")
    pos = cena.grava("c", lambda u: (0, corpo(u), 0), dur)
    # a cauda abre na descida e segue o corpo com atraso; a cabeca quase nao sai do lugar
    abre = lambda u: 8 + 3.4 * math.sin(2 * math.pi * (u - .12))
    cauda = "".join(molda_d(lambda u, k=k: pena(k * 2.2, 20, 50 - abs(k) * 2, 90 - k * abre(u - .03 * abs(k)), -k * 3 * math.sin(2 * math.pi * (u - .25)), 8), dur, "url(#chapa)", contorno) for k in (-3, 3, -2, 2, -1, 1, 0))
    cabeca = cena.grava("cb", lambda u: (0, -.7 * corpo(u - .03), 0), dur)
    s = pos() + cauda + asa + f'<g transform="scale(-1 1)">{asa}</g>'
    s += forma([(0, -22), (15, -14), (18, 4), (10, 26), (0, 34), (-10, 26), (-18, 4), (-15, -14)], "url(#casco)", 'stroke="#0a0f12"')
    s += "".join(forma([(0, -8 + k * 11), (11 - k * 2, -12 + k * 11), (8 - k * 2, -2 + k * 11), (0, 4 + k * 11), (-8 + k * 2, -2 + k * 11), (-11 + k * 2, -12 + k * 11)], "url(#chapa)", f'opacity="{.95 - k * .15:.2f}"') for k in range(3))
    s += '<path d="M-9 -26L9 -26L12 -10L-12 -10Z" fill="#1a2329"/>' + cabeca() + forma([(0, -39), (9, -35), (11, -25), (6, -15), (0, -11), (-6, -15), (-11, -25), (-9, -35)], "url(#chapa)", 'stroke="#0a0f12"')
    s += f'<path d="M-3 -24L0 -13L3 -24Z" fill="#1a2329"/><path d="M-9 -29L-3 -26L-8 -24Z M9 -29L3 -26L8 -24Z" fill="{LUZ}"/></g>'
    return s + "</g>", 0


# ---------- cenario ----------

CEU = [(0, "#10181d"), (.45, "#1f2e35"), (.78, "#4a6168"), (1, "#7d9496")]


def serra(cena, l, base, altura, cor, semente, fundo, dur=0):
    r = random.Random(semente)
    fases = [(k, r.random() * 6.28, r.uniform(.5, 1) / k) for k in (1, 2, 3, 5, 8, 13, 21)]
    y = lambda x: base - altura * (.5 + .5 * sum(a * math.sin(2 * math.pi * k * x / l + f) for k, f, a in fases) / 1.6)
    d = f"M0 {fundo}" + "".join(f"L{x} {y(x):.0f}" for x in range(0, 2 * l + 1, 9 if l % 9 == 0 else 6)) + f"L{2 * l} {fundo}Z"
    p = f'<path d="{d}" fill="{cor}"/>'
    return cena.rola(p, l, dur) if dur else p


def pinheiros(cena, l, base, alt, cor, semente, dur, qtd):
    r, d = random.Random(semente), ""
    for i in range(qtd):
        x, h = (i + r.uniform(.05, .95)) * l / qtd, alt * r.uniform(.5, 1)
        g = 13
        lados = [(h * (.015 + .15 * ((k + 1) / g) ** .85) * r.uniform(.72, 1.12), h * (1 - (k + 1) / (g + 1.2))) for k in range(g)]
        for dx in (0, l):
            p = x + dx
            d += f"M{p:.0f} {base - h:.0f}" + "".join(f"L{p + w:.1f} {base - y:.1f}l{-w * .6:.1f} {-h * .012:.1f}" for w, y in lados)
            d += f"L{p + 2:.0f} {base + 4}H{p - 2:.0f}" + "".join(f"L{p - w * .4:.1f} {base - y - h * .012:.1f}l{-w * .6:.1f} {h * .012:.1f}" for w, y in reversed(lados)) + "Z"
    p = f'<path d="{d}" fill="{cor}"/>'
    return cena.rola(p, l, dur) if dur else p


def chao(cena, l, y, fundo, cor, tufo, semente, dur, qtd=26, alt=12):
    """Terreno com tufos e pedras: e nele que se ve se a pata escorrega."""
    r, d, pedras = random.Random(semente), "", ""
    for i in range(qtd):
        x, h = (i + r.random()) * l / qtd, alt * r.uniform(.5, 1.2)
        for dx in (0, l):
            for k in range(-2, 3):
                d += f"M{x + dx + k * 1.6 - .9:.1f} {y + 2}Q{x + dx + k * 2:.1f} {y - h * .5:.1f} {x + dx + k * 3.6:.1f} {y - h * (1 - abs(k) * .16):.1f}Q{x + dx + k * 2.4 + .8:.1f} {y - h * .4:.1f} {x + dx + k * 1.6 + .9:.1f} {y + 2}Z"
        px, py, pw = r.uniform(0, l), y + r.uniform(8, fundo - y), r.uniform(3, 12)
        for dx in (0, l):
            pedras += f"M{px + dx:.0f} {py:.0f}h{pw:.0f}"
    s = f'<rect y="{y}" width="{2 * l}" height="{fundo - y}" fill="{cor}"/><path d="{d}" fill="{tufo}"/><path d="{pedras}" stroke="{tufo}" stroke-width="1.6" stroke-linecap="round"/>'
    return cena.rola(s, l, dur) if dur else s


def nevoa(cena, l, y, h, i, op=.5):
    cena.defs += f'<linearGradient id="n{i}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a8bcbd" stop-opacity="0"/><stop offset="1" stop-color="#a8bcbd" stop-opacity="{op}"/></linearGradient>'
    return f'<rect y="{y}" width="{l}" height="{h}" fill="url(#n{i})"/>'


def rotulo(x, y, titulo, valor, alvo, atraso, ancora="start"):
    ax, ay = alvo
    return (f'<g class="ap" style="animation-delay:{atraso}s"><path d="M{x} {y + 9}L{ax} {ay}" stroke="{CLARO}" stroke-width="1" opacity=".7"/><circle cx="{ax}" cy="{ay}" r="2.6" fill="{CLARO}"/>'
            + texto(x, y - 17, titulo, 13.5, MEDIO, 400, ancora) + texto(x, y, valor, 15.5, CLARO, 600, ancora) + "</g>")


def capa(dias, total, estreito):
    meses = {}
    for data, q in dias:
        meses[data[:7]] = meses.get(data[:7], 0) + q
    meses = sorted(meses.items())[-12:]
    cena = Cena()
    l, a, esc, mx, solo = (420, 560, .72, 288, 500) if estreito else (846, 440, .94, 664, 378)
    v = Felino().passada / CICLO * esc      # velocidade do chao = velocidade da pata
    cena.defs += LUAR
    luz = f'<ellipse cx="{mx - 190 * esc:.0f}" cy="{solo - 120 * esc:.0f}" rx="{360 * esc:.0f}" ry="{210 * esc:.0f}" fill="url(#luz)"/>'
    s = [serra(cena, l, solo - 70, 120, "#56707680", 4, a), luz, nevoa(cena, l, solo - 130, 90, 1, .3), pinheiros(cena, l, solo - 26, 120, "#2c3f46", 8, l / (v * .12), 16 if estreito else 34),
         nevoa(cena, l, solo - 90, 80, 2, .34), pinheiros(cena, l, solo - 4, 190, "#17232a", 5, l / (v * .3), 5 if estreito else 9),
         chao(cena, l, solo - 6, a, "#0e161a", "#223138", 3, l / v),
         f'<ellipse cx="{mx - 120 * esc:.0f}" cy="{solo + 3}" rx="{190 * esc:.0f}" ry="7" fill="#05090b" opacity=".6"/>',
         f'<g transform="translate({mx} {solo}) scale({-esc} {esc})">{desenha_felino(cena, meses)}</g>']
    na = lambda x, y: (round(mx - x * esc, 1), round(solo + y * esc, 1))
    alvo = na(144, -216)
    if estreito:
        s += [texto(28, 74, "Lucas Leal", 50, CLARO, 600, extra='letter-spacing="-1"'), texto(28, 110, "Analista de dados", 23, CLARO), texto(28, 137, "Palmas, Tocantins", 17, MEDIO)]
        s += [rotulo(28, 226, "Análise", "SQL, Power BI", na(322, -226), .6), rotulo(196, 226, "Contribuições em 12 meses", str(total), alvo, .9)]
    else:
        s += [texto(44, 96, "Lucas Leal", 60, CLARO, 600, extra='letter-spacing="-1.5"'), texto(46, 134, "Analista de dados", 25, CLARO), texto(46, 163, "Palmas, Tocantins", 18, MEDIO)]
        s += [rotulo(392, 92, "Análise", "SQL e Power BI", na(312, -236), .6), rotulo(548, 92, "Contribuições em 12 meses", str(total), alvo, .9), rotulo(746, 92, "Automação", "Python", na(-6, -196), 1.2)]
    return cena.svg(l, a, f"Lucas Leal, analista de dados em Palmas, Tocantins. Um felino mecânico caminha; as doze lâminas nas costas mostram {total} contribuições no GitHub em um ano.", s, CEU)


def projeto(p):
    arquivo, titulo, linhas, tec = p
    cena = Cena()
    l, a, cx, cy, faixa = 420, 372, 210, 112, 224
    fundo = [(0, "#1b282e"), (.6, "#3b525a"), (.6, "#121a1f"), (1, "#121a1f")]
    cena.defs += LUAR
    pulso = '<animate attributeName="opacity" dur="1.3s" repeatCount="indefinite" values=".55;1;.8;.55;.5;.55" keyTimes="0;.24;.42;.62;.85;1"/>' if arquivo == "cybersentinel" else ""
    luz = f'<ellipse cx="{cx}" cy="{cy - 4}" rx="205" ry="122" fill="url(#luz)" opacity=".7">{pulso}</ellipse>'
    if arquivo == "cronograma":
        bicho, v = desenha_cervo(cena)
        e, solo = .53, 204
        s = [luz, nevoa(cena, l, solo - 90, 90, 1, .16), pinheiros(cena, l, solo - 2, 110, "#1b2930", 5, l / (v * e * .3), 9), chao(cena, l, solo - 4, faixa, "#0e161a", "#26363d", 3, l / (v * e), 20, 9),
             f'<g transform="translate({cx + 62} {solo}) scale({-e} {e})">{bicho}</g>']
    elif arquivo == "cybersentinel":
        bicho, _ = desenha_gaviao(cena)
        base = faixa
        s = [luz, serra(cena, l, base - 10, 70, "#2c3f4699", 24, a, 60), nevoa(cena, l, base - 80, 80, 1, .16), pinheiros(cena, l, base, 60, "#17232a", 9, 22, 14),
             f'<g transform="translate({cx} {cy + 2}) scale(.8)">{bicho}</g>']
    else:
        bicho, v = (desenha_aranha if arquivo == "roupas" else desenha_besouro)(cena)
        e = .92 if arquivo == "roupas" else .96
        r, d = random.Random(len(arquivo)), ""
        for _ in range(46):                       # marcas no chao, na velocidade das patas
            x, y, w = r.uniform(-105, 105) * 1.9, r.uniform(0, 420), r.uniform(.1, 2)
            d += "".join(f"M{x:.0f} {y + k:.0f}h{w:.1f}" for k in (-420, 0))
        cena.css += f"@keyframes solo{{to{{transform:translateY(420px)}}}}.solo{{animation:solo {420 / v:.2f}s linear infinite}}\n"
        cena.defs += f'<clipPath id="area"><rect width="{l}" height="{faixa}"/></clipPath>'
        s = [luz, f'<g clip-path="url(#area)"><g transform="translate({cx} {cy}) rotate(-62) scale({e})"><path class="solo" transform="translate(0 -210)" d="{d}" stroke="#61797f" stroke-width="3" stroke-linecap="round"/>{bicho}</g></g>']
    s.append(f'<rect y="{faixa}" width="{l}" height="{a - faixa}" fill="#121a1f"/>')
    x, y = 26, 264
    s += [texto(x, y, titulo, 26, CLARO, 600)] + [texto(x, y + 31 + i * 24, t, 18.5, "#cfd8d9") for i, t in enumerate(linhas)] + [texto(x, y + 88, tec, 16.5, LUZ)]
    return cena.svg(l, a, f"{titulo}. {' '.join(linhas)} {tec}.", s, fundo)


# ---------- dados ----------

def contribuicoes(argv):
    if len(argv) == 2:
        corpo = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    else:
        consulta = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar"
                    "{totalContributions weeks{contributionDays{date contributionCount}}}}}}")
        pedido = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": consulta, "variables": {"u": USUARIO}}).encode(),
            headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"})
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            corpo = json.load(resposta)
    if corpo.get("errors"):
        raise SystemExit(f"Erro da API do GitHub: {corpo['errors']}")
    cal = corpo["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [(d["date"], d["contributionCount"]) for s in cal["weeks"] for d in s["contributionDays"]], cal["totalContributions"]


def main(argv):
    dias, total = contribuicoes(argv)
    ASSETS.mkdir(exist_ok=True)
    saidas = {"capa": capa(dias, total, False), "capa-celular": capa(dias, total, True)}
    saidas |= {f"projeto-{p[0]}": projeto(p) for p in PROJETOS}
    for arquivo, conteudo in saidas.items():
        (ASSETS / f"{arquivo}.svg").write_text(conteudo, encoding="utf-8", newline="\n")
        if "<animate " in conteudo:              # versao parada para quem pediu menos movimento no aparelho
            (ASSETS / f"{arquivo}-parada.svg").write_text(re.sub(r"<animate [^>]*/>", "", conteudo), encoding="utf-8", newline="\n")
    print(f"{len(dias)} dias, {total} contribuicoes")


if __name__ == "__main__":
    main(sys.argv)
