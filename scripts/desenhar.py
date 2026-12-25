"""Desenha os paineis do perfil em assets/.

  python scripts/desenhar.py               busca as contribuicoes (usa GITHUB_TOKEN)
  python scripts/desenhar.py dados.json    usa uma resposta da API salva em arquivo

Para mudar os textos do perfil, edite as listas logo abaixo.
"""
import json
import math
import os
import random
import sys
import urllib.request
from html import escape
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
USUARIO = "Luckleal"

FRASES = ["Data Analyst", "Turning raw data into decisions", "SQL | Python | Power BI | pandas", "Let the data speak."]
FICHA = [
    ("Role", "Data Analyst"),
    ("Location", "Palmas, Tocantins, Brazil"),
    ("Focus", "Analytics, BI, Data Viz, ML"),
    ("Code", "Python, R, SQL, DAX"),
    ("Data", "PostgreSQL, MySQL, BigQuery"),
    ("Shell", "bash / Python REPL"),
    ("Editor", "VS Code / Jupyter"),
    ("Speaks", "Portuguese, English (learning)"),
]
PROJETOS = [
    ("cybersentinel", "CyberSentinel", ["Spots brute force and hijacked accounts", "in real time, on an emulated AWS."], "Python, LocalStack, Docker"),
    ("roupas", "Clothing Classifier", ["A neural network that recognizes", "10 types of clothing from photos."], "Python, TensorFlow, Gradio"),
    ("circuit", "Circuit", ["A small language for logic circuits,", "with a simulator and a web editor."], "Python, ANTLR, JavaScript"),
    ("cronograma", "Meu Cronograma", ["Schedule app for shifts, classes and", "internships, with reminders."], "TypeScript, React Native, Expo"),
]

FUNDO, BARRA, BORDA = "#050a07", "#0b150f", "#1b4a2f"
VERDE, MEDIO, ESCURO = "#00ff66", "#0b9a48", "#0c3a20"
CLARO, CINZA = "#d6f5e1", "#7fa88f"
ESTILO = f"""
text{{font-family:ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace;white-space:pre}}
.v{{fill:{VERDE}}}.m{{fill:{MEDIO}}}.e{{fill:{ESCURO}}}.c{{fill:{CLARO}}}.z{{fill:{CINZA}}}.b{{font-weight:700}}
.ap{{animation:ap .3s ease-out both}}
.sobe{{transform-box:fill-box;transform-origin:bottom;animation:sobe .9s cubic-bezier(.2,.8,.2,1) both}}
.traco{{fill:none;stroke:{VERDE};stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:100;animation:traco 2.2s ease-in-out .6s both}}
.cur{{fill:{VERDE};animation:pisca 1.1s steps(1) infinite}}
.pulsa{{animation:pulsa 2.4s ease-in-out infinite}}
@keyframes ap{{from{{opacity:0}}}}
@keyframes sobe{{from{{transform:scaleY(0)}}}}
@keyframes traco{{from{{stroke-dashoffset:100}}to{{stroke-dashoffset:0}}}}
@keyframes pisca{{50%{{opacity:0}}}}
@keyframes pulsa{{50%{{opacity:.35}}}}
"""
SEM_MOVIMENTO = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.troca{opacity:0}.troca.um{opacity:1}}"

FONTE = {
    "L": "10000 10000 10000 10000 10000 10000 11111", "U": "10001 10001 10001 10001 10001 10001 01110",
    "C": "01111 10000 10000 10000 10000 10000 01111", "A": "01110 10001 10001 11111 10001 10001 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110", "E": "11111 10000 10000 11110 10000 10000 11111",
}


class Janela:
    """Uma janela de terminal em SVG."""

    def __init__(self, l, a, titulo, descricao, css=""):
        self.l, self.a, self.titulo, self.descricao, self.css, self.itens = l, a, titulo, escape(descricao), css, []

    def add(self, *itens):
        self.itens += itens

    def texto(self, x, y, s, classe="c", tam=15, atraso=None, ancora="start"):
        ap = f' style="animation-delay:{atraso:.2f}s"' if atraso is not None else ""
        self.add(f'<text x="{x}" y="{y}" font-size="{tam}" text-anchor="{ancora}" class="{classe}{" ap" if ap else ""}"{ap}>{escape(s)}</text>')

    def digitar(self, x, y, prompt, comando, tam=15, inicio=0.2):
        letras = "".join(f'<tspan class="ap" style="animation-delay:{inicio + i * .05:.2f}s">{escape(c)}</tspan>' for i, c in enumerate(comando))
        self.add(f'<text x="{x}" y="{y}" font-size="{tam}"><tspan class="m">{escape(prompt)} </tspan><tspan class="c">{letras}</tspan></text>')

    def svg(self):
        bolas = "".join(f'<circle cx="{20 + i * 18}" cy="17" r="5" fill="{c}"/>' for i, c in enumerate((VERDE, MEDIO, ESCURO)))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.l} {self.a}" role="img" aria-label="{self.descricao}">'
                f"<title>{self.descricao}</title><style>{ESTILO}{self.css}{SEM_MOVIMENTO}</style>"
                f'<defs><clipPath id="j"><rect x="1" y="1" width="{self.l - 2}" height="{self.a - 2}" rx="9"/></clipPath>'
                f'<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{VERDE}" stop-opacity=".28"/>'
                f'<stop offset="1" stop-color="{VERDE}" stop-opacity="0"/></linearGradient></defs>'
                f'<g clip-path="url(#j)"><rect width="{self.l}" height="{self.a}" fill="{FUNDO}"/>'
                f'<rect width="{self.l}" height="34" fill="{BARRA}"/>{bolas}'
                f'<text x="{self.l / 2}" y="22" font-size="13" text-anchor="middle" class="z">{escape(self.titulo)}</text>'
                + "\n".join(self.itens)
                + f'</g><rect x="1" y="1" width="{self.l - 2}" height="{self.a - 2}" rx="9" fill="none" stroke="{BORDA}" stroke-width="1.5"/></svg>\n')


# ---------- banner ----------

def pixels(j, palavra, x, y, lado, sorteio):
    """Nome em pixels que surgem em ordem aleatoria, como dados chegando."""
    for letra in palavra:
        if letra != " ":
            for li, linha in enumerate(FONTE[letra].split()):
                for co, p in enumerate(linha):
                    if p == "1":
                        t = .7 + sorteio.random() * 1.1
                        j.add(f'<rect class="v ap" style="animation-delay:{t:.2f}s" x="{x + co * lado}" y="{y + li * lado}" width="{lado - 1.5}" height="{lado - 1.5}"/>')
        x += lado * (6 if letra != " " else 4)


def grafico_fundo(j, topo, base):
    """Barras e curva decorativas na base do banner."""
    def onda(x):
        k = x / j.l
        return .22 + .5 * k + .13 * math.sin(k * 11) + .07 * math.sin(k * 23 + 1)
    for y in range(topo, base, 28):
        j.add(f'<path d="M0 {y}H{j.l}" stroke="{ESCURO}" stroke-opacity=".45"/>')
    n = j.l // 30
    passo = j.l / n
    for i in range(n):
        h = (base - topo) * (onda((i + .5) * passo) - .1) * .8
        j.add(f'<rect class="e sobe" style="animation-delay:{.3 + i * .04:.2f}s" x="{i * passo + 4:.1f}" y="{base - h:.1f}" width="{passo - 8:.1f}" height="{h:.1f}"/>')
    pts = [(x, base - (base - topo) * onda(x)) for x in range(0, j.l + 1, 6)]
    d = "M" + "L".join(f"{x} {y:.1f}" for x, y in pts)
    j.add(f'<path class="ap" style="animation-delay:2s;animation-duration:1s" d="{d}V{base}H0Z" fill="url(#g)"/>',
          f'<path class="traco" pathLength="100" d="{d}"/>',
          f'<circle r="5" fill="{VERDE}" class="ponto"><animateMotion dur="9s" begin="2.8s" repeatCount="indefinite" path="{d}"/></circle>')


def banner(estreito):
    l, a = (420, 440) if estreito else (846, 350)
    ciclo = len(FRASES) * 3
    css = (f".troca{{animation:troca {ciclo}s linear infinite both}}"
           f"@keyframes troca{{0%{{opacity:0}}2%,23%{{opacity:1}}25%,100%{{opacity:0}}}}"
           ".ponto{animation:ap .3s 2.8s both}")
    j = Janela(l, a, "root@analyst: ~", "Lucas Leal, Data Analyst", css)
    grafico_fundo(j, a - 118, a)
    sorteio = random.Random(7)
    if estreito:
        j.digitar(24, 66, "root@analyst:~#", "whoami", 17)
        pixels(j, "LUCAS", 24, 88, 12.5, sorteio)
        pixels(j, "LEAL", 24, 190, 12.5, sorteio)
        x, y, tam = 24, 311, 17
    else:
        j.digitar(40, 74, "root@analyst:~#", "whoami", 17)
        pixels(j, "LUCAS LEAL", 40, 98, 13, sorteio)
        x, y, tam = 40, 232, 21
    for i, frase in enumerate(FRASES):
        j.add(f'<text class="troca{" um" if i == 0 else ""} c b" style="animation-delay:{1.8 + i * 3:.1f}s" x="{x}" y="{y}" font-size="{tam}">'
              f'<tspan class="v">&gt; </tspan>{escape(frase)}<tspan class="cur">_</tspan></text>')
    return j.svg()


# ---------- painel ----------

def painel(meses, total, estreito):
    l, a = (420, 680) if estreito else (846, 372)
    j = Janela(l, a, "root@analyst: ~/profile", f"Ficha de Lucas Leal e {total} contribuições no GitHub no último ano")
    # grafico
    x0, larg, base, alt = 26, (368 if estreito else 350), 296, 160
    j.texto(x0, 68, "GITHUB ACTIVITY // LIVE", "v b", 16)
    j.texto(x0, 91, f"{total} contributions in the last year", "z", 14)
    maior, passo = max([n for _, n in meses] + [1]), larg / len(meses)
    for f in (0, .5, 1):
        j.add(f'<path d="M{x0} {base - alt * f}h{larg}" stroke="{ESCURO}" stroke-dasharray="{"0" if not f else "3 5"}"/>')
    for i, (mes, n) in enumerate(meses):
        h, x = max(2, alt * n / maior), x0 + i * passo
        j.add(f'<rect class="{"v" if n == maior else "m"} sobe" style="animation-delay:{.3 + i * .1:.1f}s" x="{x + 6:.1f}" y="{base - h:.1f}" width="{passo - 12:.1f}" height="{h:.1f}" rx="1.5"/>')
        j.texto(round(x + passo / 2, 1), round(base - h - 8, 1), str(n), "c", 14, 1 + i * .1, "middle")
        j.texto(round(x + passo / 2, 1), base + 21, mes, "z", 14, None, "middle")
    j.add(f'<circle class="v pulsa" cx="{x0 + 5}" cy="{base + 44}" r="4"/>')
    j.texto(x0 + 17, base + 49, "updated automatically", "z", 13)
    # ficha
    x, y = (26, 396) if estreito else (424, 68)
    if not estreito:
        j.add(f'<path d="M400 54V348" stroke="{ESCURO}"/>')
    j.texto(x, y, "lucas@analyst", "v b", 16, .2)
    j.add(f'<path d="M{x} {y + 12}h{368 if estreito else 396}" stroke="{MEDIO}"/>')
    for i, (chave, valor) in enumerate(FICHA):
        yy, t = y + 40 + i * 28, .4 + i * .12
        j.texto(x, yy, chave, "v", 15, t)
        j.texto(x + 88, yy, valor, "c", 15, t)
    yy = y + 40 + len(FICHA) * 28
    for i, cor in enumerate((ESCURO, MEDIO, VERDE, "#8dffb8", CLARO)):
        j.add(f'<rect class="ap" style="animation-delay:{1.5 + i * .08:.2f}s" x="{x + i * 30}" y="{yy - 10}" width="30" height="14" fill="{cor}"/>')
    return j.svg()


# ---------- cartoes ----------

def arte(nome, j, x, y):
    """Ilustracao animada de 200x110 para cada projeto."""
    if nome == "cybersentinel":
        alturas = [14, 20, 12, 18, 24, 16, 38, 60, 92, 30]
        j.add(f'<path d="M{x} {y + 38}h200" stroke="{VERDE}" stroke-dasharray="4 5"/>')
        for i, h in enumerate(alturas):
            alerta = h > 72
            j.add(f'<rect class="{"v" if alerta else "m" if h > 35 else "e"} sobe" style="animation-delay:{.2 + i * .08:.2f}s" x="{x + i * 20 + 2}" y="{y + 110 - h}" width="15" height="{h}"/>')
        j.add(f'<g class="pulsa"><text x="{x + 169}" y="{y + 10}" font-size="16" text-anchor="middle" class="v b">!</text></g>')
    elif nome == "roupas":
        camisa = ["0110000110", "1111001111", "1111111111", "1101111011", "0001111000", "0001111000", "0001111000", "0001111000"]
        for li, linha in enumerate(camisa):
            for co, p in enumerate(linha):
                j.add(f'<rect class="{"m" if p == "1" else "e"}" opacity="{1 if p == "1" else .45}" x="{x + co * 12.5}" y="{y + 5 + li * 12.5}" width="11" height="11"/>')
        j.add(f'<rect x="{x - 4}" y="{y + 3}" width="132" height="2.5" fill="{VERDE}"><animate attributeName="y" values="{y + 3};{y + 103};{y + 3}" dur="4s" repeatCount="indefinite"/></rect>')
        for i, larg in enumerate((56, 18, 10)):
            j.add(f'<rect class="{"v" if not i else "e"}" x="{x + 142}" y="{y + 32 + i * 18}" width="{larg}" height="9"/>')
    elif nome == "circuit":
        j.add(f'<g fill="none" stroke-width="2.5"><path d="M{x} {y + 34}h62M{x + 126} {y + 55}h74" stroke="{MEDIO}"/><path d="M{x} {y + 76}h62" stroke="{MEDIO}"/>'
              f'<path d="M{x + 62} {y + 16}h26a39 39 0 0 1 0 78h-26z" fill="{BARRA}" stroke="{VERDE}"/></g>'
              f'<text x="{x + 92}" y="{y + 60}" font-size="15" text-anchor="middle" class="c">AND</text>')
        for yy, ini, xi, xf in ((34, 0, 0, 60), (76, 0, 0, 60), (55, 1.2, 128, 198)):
            j.add(f'<circle cy="{y + yy}" r="4.5" fill="{VERDE}" opacity="0"><animate attributeName="cx" values="{x + xi};{x + xf};{x + xf}" keyTimes="0;.4;1" dur="3s" begin="{ini}s" repeatCount="indefinite"/>'
                  f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.4;.41;1" dur="3s" begin="{ini}s" repeatCount="indefinite"/></circle>')
    else:
        marcados = {2: "m", 5: "v", 9: "m", 10: "m", 15: "v", 18: "m", 24: "m"}
        for i in range(28):
            j.add(f'<rect class="{marcados.get(i, "e")}{" pulsa" if marcados.get(i) == "v" else ""}" x="{x + i % 7 * 28}" y="{y + 4 + i // 7 * 27}" width="23" height="21" rx="2"/>')


def cartao(nome, titulo, linhas, tecnologias, estreito):
    l, a = (420, 330) if estreito else (846, 186)
    j = Janela(l, a, f"~/projects/{nome}", f"{titulo}. {' '.join(linhas)} {tecnologias}")
    x, y = 26, (208 if estreito else 76)
    arte(nome, j, 110 if estreito else 616, 56)
    j.texto(x, y, titulo, "v b", 21 if not estreito else 20)
    for i, linha in enumerate(linhas):
        j.texto(x, y + 30 + i * 22, linha, "c", 16)
    j.texto(x, y + 84, tecnologias, "z", 15)
    return j.svg()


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
    calendario = corpo["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    meses = {}
    for semana in calendario["weeks"]:
        for dia in semana["contributionDays"]:
            meses[dia["date"][:7]] = meses.get(dia["date"][:7], 0) + dia["contributionCount"]
    nomes = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    return [(nomes[int(m[5:]) - 1], n) for m, n in sorted(meses.items())[-8:]], calendario["totalContributions"]


def main(argv):
    meses, total = contribuicoes(argv)
    ASSETS.mkdir(exist_ok=True)
    for sufixo, estreito in (("", False), ("-mobile", True)):
        saidas = {"banner": banner(estreito), "painel": painel(meses, total, estreito)}
        saidas |= {f"projeto-{p[0]}": cartao(*p, estreito) for p in PROJETOS}
        for nome, svg in saidas.items():
            (ASSETS / f"{nome}{sufixo}.svg").write_text(svg, encoding="utf-8", newline="\n")
    print(total, meses)


if __name__ == "__main__":
    main(sys.argv)
