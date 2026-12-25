"""Joga e desenha o circuito do topo do perfil.

O circuito (circuito/contador.circ) e compilado e simulado pela linguagem Circuit
(github.com/Luckleal/circuito-lang); este script guarda o estado e desenha.

Uso:
  python scripts/desenhar.py CAMINHO_DO_CIRCUITO_LANG              redesenha
  python scripts/desenhar.py CAMINHO_DO_CIRCUITO_LANG jogadas.json aplica jogadas antes
      jogadas.json: [{"title": "chave 3", "author": {"login": "fulano"}}, ...]
"""
import itertools
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SEG_POR_NS = 0.22   # segundos de animacao por nanossegundo do circuito
CICLO = 8           # segundos entre um pulso e outro

# O tema fica dentro do SVG: o GitHub reescreve <source> com prefers-color-scheme e
# perderia a regra de largura. O fundo igual ao do GitHub garante a leitura sempre.
CLARO = dict(fundo="#ffffff", tinta="#15171b", fio="#b3b0a8", fantasma="#eeece7", sinal="#cf2a16", texto="#5b616a")
ESCURO = dict(fundo="#0d1117", tinta="#ece8df", fio="#4a515c", fantasma="#1c222b", sinal="#ff5a3d", texto="#9aa3af")
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"
LETRAS = dict(L="def", U="bcdef", C="adef", A="abcefg", S="acdfg", E="adefg")


# ---------- jogadas ----------

def jogar(estado, jogadas):
    """Aplica as jogadas em ordem. So aceita titulos como "chave 3"."""
    for jogada in jogadas:
        titulo = re.fullmatch(r"chave ([0-6])", jogada["title"].strip())
        autor = jogada["author"]["login"]
        if not titulo or not re.fullmatch(r"[A-Za-z0-9-]{1,39}", autor):
            continue
        estado["chaves"][int(titulo.group(1))] ^= 1
        estado["jogadas"] += 1
        estado["ultimo"] = autor


# ---------- circuito ----------

def simular(simulador, circuito, bits):
    return simulador.evaluate(circuito, {("chave", i): b for i, b in enumerate(bits)})


def segmentos(valores):
    return "".join(s for s in "abcdefg" if valores[(f"seg_{s}", None)])


def conferir(simulador, circuito):
    """Testa as 128 entradas possiveis antes de desenhar."""
    digitos = ["abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc"]
    for bits in itertools.product((0, 1), repeat=7):
        valores = simular(simulador, circuito, bits)
        total = sum(valores[("n", i)] << i for i in range(3))
        assert total == sum(bits), (bits, total)
        assert segmentos(valores) == digitos[total], (bits, segmentos(valores))


# ---------- desenho ----------

class Desenho:
    def __init__(self, largura, altura, valores, chegada, titulo):
        self.l, self.a = largura, altura
        self.valores, self.chegada, self.titulo = valores, chegada, titulo
        self.fios, self.pulsos, self.frente = [], [], []

    def quando(self, bit):
        return 0.5 + self.chegada.get(bit, 0) * SEG_POR_NS

    def fio(self, bit, *pontos, no=False):
        """Um trecho de fio. no=True marca a derivacao com um ponto no inicio."""
        d = "M" + "L".join(f"{x} {y}" for x, y in pontos)
        aceso, t = self.valores[bit], self.quando(bit)
        self.fios.append(f'<path class="f" d="{d}"/>')
        if aceso:
            self.pulsos.append(f'<path class="s" pathLength="100" style="animation-delay:{t:.2f}s" d="{d}"/>'
                               f'<path class="p" pathLength="100" style="animation-delay:{t + 1.5:.2f}s" d="{d}"/>')
        if no:
            x, y = pontos[0]
            self.pulsos.append(f'<circle class="{"na" if aceso else "n"}" cx="{x}" cy="{y}" r="3.4"/>')

    def porta(self, tipo, x, y, bit):
        """Porta de 38x28 com o canto superior esquerdo em (x, y)."""
        aceso = self.valores[bit]
        if tipo == "AND":
            d = f"M{x} {y}h22a14 14 0 0 1 0 28h-22z"
        else:
            d = f"M{x - 2} {y}h12q18 1 28 14q-10 13 -28 14h-12q9 -14 0 -28z"
        extra = f'<path class="g{" on" if aceso else ""}" fill="none" d="M{x - 8} {y}q9 14 0 28"/>' if tipo == "XOR" else ""
        self.frente.append(f'<path class="g{" on" if aceso else ""}" d="{d}"/>{extra}')

    def texto(self, x, y, conteudo, tam=15, classe="t", ancora="start"):
        self.frente.append(f'<text class="{classe}" x="{x}" y="{y}" font-size="{tam}" text-anchor="{ancora}">{conteudo}</text>')

    def chave(self, x, cy, ligada):
        """Interruptor de 40x22, ligado para a direita."""
        self.frente.append(f'<rect class="g{" on" if ligada else ""}" x="{x}" y="{cy - 11}" width="40" height="22" rx="11"/>'
                           f'<circle class="{"na" if ligada else "n"}" cx="{x + (29 if ligada else 11)}" cy="{cy}" r="7"/>')

    def display(self, x, y, l, a, e, acesos, classe, inicio=0.0, passo=0.0):
        """Um caractere de 7 segmentos; os apagados ficam como fantasma."""
        m, v, r = a / 2, e / 2, 1.6

        def horizontal(cy):
            return [(v + r, cy), (e + r, cy - v), (l - e - r, cy - v), (l - v - r, cy), (l - e - r, cy + v), (e + r, cy + v)]

        def vertical(cx, y1, y2):
            return [(cx, y1 + r), (cx + v, y1 + v + r), (cx + v, y2 - v - r), (cx, y2 - r), (cx - v, y2 - v - r), (cx - v, y1 + v + r)]

        formas = dict(a=horizontal(v), g=horizontal(m), d=horizontal(a - v),
                      f=vertical(v, v, m), b=vertical(l - v, v, m), e=vertical(v, m, a - v), c=vertical(l - v, m, a - v))
        for i, (nome, pts) in enumerate(formas.items()):
            # leve inclinacao, como nos displays de verdade
            p = " ".join(f"{x + px + (a - py) * 0.07:.1f},{y + py:.1f}" for px, py in pts)
            self.frente.append(f'<polygon class="z" points="{p}"/>')
            if nome in acesos:
                self.frente.append(f'<polygon class="{classe}" style="animation-delay:{inicio + i * passo:.2f}s" points="{p}"/>')

    def svg(self):
        def cores(tema):
            return "svg{" + "".join(f"--{nome}:{cor};" for nome, cor in tema.items()) + "}"

        estilo = f"""
{cores(CLARO)}
@media (prefers-color-scheme:dark){{{cores(ESCURO)}}}
.fundo{{fill:var(--fundo)}}
text{{font-family:{MONO}}}
.t{{fill:var(--texto)}}.i{{fill:var(--tinta)}}.v{{fill:var(--sinal);font-weight:700}}
.f,.s,.p{{fill:none;stroke-linejoin:round}}
.f{{stroke:var(--fio);stroke-width:1.6}}
.s{{stroke:var(--sinal);stroke-width:2.6;stroke-dasharray:100;animation:liga .5s ease-out both}}
.p{{stroke:var(--tinta);stroke-width:3.2;stroke-linecap:round;stroke-dasharray:7 200;stroke-dashoffset:8;animation:pulso {CICLO}s linear infinite both}}
.n{{fill:var(--fio)}}.na{{fill:var(--sinal)}}
.g{{fill:var(--fantasma);stroke:var(--fio);stroke-width:1.8;stroke-linejoin:round}}.on{{stroke:var(--sinal)}}
.z{{fill:var(--fantasma)}}
.nome{{fill:var(--tinta);animation:acende .45s steps(4) both}}
.num{{fill:var(--sinal);animation:acende .45s steps(4) both}}
@keyframes liga{{from{{stroke-dashoffset:100}}to{{stroke-dashoffset:0}}}}
@keyframes pulso{{0%{{stroke-dashoffset:8;opacity:1}}7%{{stroke-dashoffset:-100;opacity:1}}7.1%,100%{{stroke-dashoffset:-100;opacity:0}}}}
@keyframes acende{{0%{{opacity:0}}40%{{opacity:.8}}60%{{opacity:.2}}100%{{opacity:1}}}}
@media (prefers-reduced-motion:reduce){{.s,.nome,.num{{animation:none}}.p{{display:none}}}}
"""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.l} {self.a}" role="img" aria-label="{self.titulo}">'
                f"<title>{self.titulo}</title><style>{estilo}</style>\n<rect class='fundo' width='100%' height='100%'/>\n"
                + "\n".join(self.fios + self.pulsos + self.frente) + "\n</svg>\n")


def nome(d, linhas, x, y, l, a, e, vao, espaco):
    ordem = 0
    for linha in linhas:
        cx = x
        for letra in linha:
            if letra == " ":
                cx += espaco
                continue
            d.display(cx, y, l, a, e, LETRAS[letra], "nome", ordem * 0.07, 0.02)
            cx += l + vao
            ordem += 1
        y += a + vao


def somador(d, i, x, y, a, b, c, soma, vai):
    """Somador completo em portas: 2 XOR, 2 AND e 1 OR. Entradas em y+22, y+38 e y+60."""
    p, g, k = ("p", i), ("g", i), ("k", i)
    d.fio(a, (x, y + 22), (x + 55, y + 22))
    d.fio(a, (x + 18, y + 22), (x + 18, y + 118), (x + 125, y + 118), no=True)
    d.fio(b, (x, y + 38), (x + 55, y + 38))
    d.fio(b, (x + 34, y + 38), (x + 34, y + 132), (x + 125, y + 132), no=True)
    d.fio(p, (x + 88, y + 30), (x + 130, y + 30))
    d.fio(p, (x + 100, y + 30), (x + 100, y + 80), (x + 125, y + 80), no=True)
    d.fio(c, (x, y + 60), (x + 113, y + 60))
    d.fio(c, (x + 113, y + 60), (x + 113, y + 46), (x + 130, y + 46), no=True)
    d.fio(c, (x + 113, y + 60), (x + 113, y + 94), (x + 125, y + 94))
    d.fio(k, (x + 161, y + 87), (x + 174, y + 87), (x + 174, y + 99), (x + 190, y + 99))
    d.fio(g, (x + 161, y + 125), (x + 174, y + 125), (x + 174, y + 113), (x + 190, y + 113))
    d.porta("XOR", x + 52, y + 16, p)
    d.porta("XOR", x + 127, y + 24, soma)
    d.porta("AND", x + 125, y + 73, k)
    d.porta("AND", x + 125, y + 111, g)
    d.porta("OR", x + 187, y + 92, vai)


def largo(valores, tempo, estado, titulo):
    d = Desenho(1080, 610, valores, tempo.arrival, titulo)
    nome(d, ["LUCAS LEAL"], 14, 14, 88, 144, 17, 17, 80)

    ys = [232, 248, 270, 412, 428, 450, 560]
    x0 = 104
    entradas = [("chave", i) for i in range(7)]
    centros = [222, 248, 274, 402, 428, 454, 560]
    for i, (y, cy) in enumerate(zip(ys, centros)):
        ligada = valores[entradas[i]]
        d.texto(14, cy + 5, i, 16, "i" if ligada else "t")
        d.chave(32, cy, ligada)
        if i < 6:
            d.fio(entradas[i], (72, cy), (84, cy), (94, y), (x0, y))

    s0, s1, c0, c1, c2 = ("s", 0), ("s", 1), ("c", 0), ("c", 1), ("c", 2)
    n0, n1, n2 = ("n", 0), ("n", 1), ("n", 2)
    somador(d, 0, x0, 210, *entradas[0:3], s0, c0)
    somador(d, 1, x0, 390, *entradas[3:6], s1, c1)
    ax = 398
    somador(d, 2, ax, 226, s0, s1, entradas[6], n0, c2)
    bx = 690
    somador(d, 3, bx, 384, c0, c1, c2, n1, n2)

    d.fio(s0, (x0 + 165, 248), (ax, 248))
    d.fio(s1, (x0 + 165, 428), (368, 428), (368, 264), (ax, 264))
    d.fio(entradas[6], (72, 560), (382, 560), (382, 286), (ax, 286))
    d.fio(c0, (x0 + 225, 316), (354, 316), (354, 406), (bx, 406))
    d.fio(c1, (x0 + 225, 496), (670, 496), (670, 422), (bx, 422))
    d.fio(c2, (ax + 225, 332), (654, 332), (654, 444), (bx, 444))
    d.fio(n0, (ax + 165, 264), (944, 264))
    d.fio(n1, (bx + 165, 422), (944, 422))
    d.fio(n2, (bx + 225, 490), (944, 490))
    d.frente.append('<rect class="g" x="944" y="246" width="12" height="262" rx="2"/>')
    for bit, y, peso in ((n0, 264, 1), (n1, 422, 2), (n2, 490, 4)):
        d.texto(936, y - 8, peso, 13, "v" if valores[bit] else "t", "end")
    d.display(970, 290, 86, 172, 18, segmentos(valores), "num", d.quando(n1) + .3)
    d.texto(400, 556, f"{sum(estado['chaves'])} de 7 chaves ligadas{historico(estado)}", 17, "i")
    d.texto(400, 584, f"20 portas lógicas · caminho crítico de {tempo.critical_delay:g} ns · simulado em Circuit", 15)
    return d.svg()


def estreito(valores, tempo, estado, titulo):
    d = Desenho(420, 800, valores, tempo.arrival, titulo)
    nome(d, ["LUCAS", "LEAL"], 14, 10, 66, 108, 14, 14, 0)
    entradas = [("chave", i) for i in range(7)]
    xs = [44, 96, 148, 212, 264, 316, 380]
    for i, x in enumerate(xs):
        ligada = valores[entradas[i]]
        d.texto(x, 290, i, 19, "i" if ligada else "t", "middle")
        d.chave(x - 20, 314, ligada)

    def bloco(x, y, l, bits):
        aceso = any(valores[b] for b in bits)
        d.frente.append(f'<rect class="g{" on" if aceso else ""}" x="{x}" y="{y}" width="{l}" height="38" rx="3"/>')
        d.texto(x + l / 2, y + 25, "somador", 15, "i", "middle")

    s0, s1, c0, c1, c2 = ("s", 0), ("s", 1), ("c", 0), ("c", 1), ("c", 2)
    n0, n1, n2 = ("n", 0), ("n", 1), ("n", 2)
    for i in range(6):
        d.fio(entradas[i], (xs[i], 325), (xs[i], 372))
    d.fio(entradas[6], (380, 325), (380, 480))
    bloco(30, 372, 132, (s0, c0))
    bloco(198, 372, 132, (s1, c1))
    d.fio(s0, (140, 410), (140, 450), (276, 450), (276, 480))
    d.fio(s1, (306, 410), (306, 480))
    bloco(256, 480, 142, (n0, c2))
    d.fio(c0, (62, 410), (62, 590))
    d.fio(c1, (226, 410), (226, 548), (118, 548), (118, 590))
    d.fio(c2, (280, 518), (280, 568), (174, 568), (174, 590))
    bloco(44, 590, 148, (n1, n2))
    d.fio(n2, (74, 628), (74, 664))
    d.fio(n1, (162, 628), (162, 664))
    d.fio(n0, (374, 518), (374, 646), (216, 646), (216, 664))
    d.frente.append('<rect class="g" x="54" y="664" width="184" height="10" rx="2"/>')
    d.display(74, 688, 52, 100, 12, segmentos(valores), "num", d.quando(n1) + .3)
    d.texto(160, 730, "de 7 chaves ligadas", 19, "i")
    d.texto(160, 760, "simulado em Circuit", 17)
    return d.svg()


def historico(estado):
    n = estado["jogadas"]
    return f" · {n} {'jogada' if n == 1 else 'jogadas'}, a última de @{estado['ultimo']}" if n else ""


def main(argv):
    if len(argv) not in (2, 3):
        raise SystemExit(__doc__)
    sys.path.insert(0, str(Path(argv[1]) / "src"))
    import simulator

    carregado = simulator.load((RAIZ / "circuito" / "contador.circ").read_text(encoding="utf-8"))
    if carregado.errors:
        raise SystemExit("\n".join(carregado.errors))
    circuito = carregado.circuit
    conferir(simulator, circuito)

    arquivo = RAIZ / "circuito" / "estado.json"
    estado = json.loads(arquivo.read_text(encoding="utf-8"))
    if len(argv) == 3:
        jogar(estado, json.loads(Path(argv[2]).read_text(encoding="utf-8")))
        arquivo.write_text(json.dumps(estado) + "\n", encoding="utf-8", newline="\n")
    bits = estado["chaves"]
    valores, tempo = simular(simulator, circuito, bits), simulator.analyze_timing(circuito)
    titulo = f"Lucas Leal. Circuito lógico que conta chaves: {sum(bits)} de 7 ligadas."

    (RAIZ / "assets").mkdir(exist_ok=True)
    for formato, desenhar in (("largo", largo), ("estreito", estreito)):
        destino = RAIZ / "assets" / f"circuito-{formato}.svg"
        destino.write_text(desenhar(valores, tempo, estado, titulo), encoding="utf-8", newline="\n")
    print(f"chaves={bits} total={sum(bits)} caminho crítico={tempo.critical_delay:g} ns")


if __name__ == "__main__":
    main(sys.argv)
