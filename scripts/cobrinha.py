"""Jogo do fim do perfil: uma cobrinha come, em ordem, cada dia do ano em que houve contribuicao."""
import math
from collections import deque
from datetime import date

from missoes import CLARO, COR, DEFS, FONTE, MEDIO, n, texto

MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
PASSO = .12                                         # segundos por quadrado
INICIO, MAXIMO = 4, 26                              # tamanho inicial e final
DURACAO = 45                                        # em ano muito ativo a cobra acelera para caber neste tempo


def plural(q):
    return f"{q} contribuição" if q == 1 else f"{q} contribuições"


def trecho(rota, tam, alvo, resto, col, lin, entrada=None, ordem=True, colisao=True):
    """Menor caminho ate o alvo. `entrada` obriga a chegar por uma casa vizinha especifica."""
    corpo = {c: tam - i for i, c in enumerate(reversed(rota[-tam:]))}         # passos ate cada casa ficar livre
    fila, veio = deque([(rota[-1], 0)]), {rota[-1]: None}
    while fila:
        casa, t = fila.popleft()
        if casa in alvo:
            volta = []
            while casa != rota[-1]:
                volta.append(casa)
                casa = veio[casa]
            return volta[::-1]
        x, y = casa
        for viz in ((x + 1, y), (x, y + 1), (x, y - 1), (x - 1, y)):
            if viz in veio or not (0 <= viz[1] < lin and -2 <= viz[0] <= col + 1):
                continue
            if (ordem and viz in resto) or (colisao and corpo.get(viz, 0) > t + 1) or (entrada and viz in alvo and casa != entrada):
                continue
            veio[viz] = casa
            fila.append((viz, t + 1))


def caminho(comidas, crescer, col, lin):
    """Rota do comeco ao fim, sem bater no proprio corpo nem comer um dia fora de ordem."""
    y0 = comidas[0][1] if comidas else 3
    alvos = [{c} for c in comidas] + [{(col + 1, y) for y in range(lin)}]
    tamanhos = [INICIO + sum(crescer[:j + 1]) for j in range(len(comidas))]

    def opcoes(rota, j):
        tam, resto = ([INICIO] + tamanhos)[j], set(comidas[j + 1:])
        lados = [None]
        if j < len(comidas):
            x, y = comidas[j]
            lados += [(x - 1, y), (x, y - 1), (x, y + 1), (x + 1, y)]
        achados = {tuple(r) for lado in lados if (r := trecho(rota, tam, alvos[j], resto, col, lin, lado))}
        return sorted(achados, key=lambda r: (len(r), r))

    def tem_futuro(rota, j, fundo):
        return j == len(alvos) or not fundo or any(tem_futuro(rota + list(r), j + 1, fundo - 1) for r in opcoes(rota, j))

    rota, chegadas = [(-2, y0), (-1, y0)], []
    for j in range(len(alvos)):
        ops = opcoes(rota, j)
        # olha tres jogadas a frente para nao se encurralar; so afrouxa a regra se nao houver saida
        passo = next((r for r in ops if tem_futuro(rota + list(r), j + 1, 3)), ops[0] if ops else None)
        if not passo:
            tam, resto = ([INICIO] + tamanhos)[j], set(comidas[j + 1:])
            passo = trecho(rota, tam, alvos[j], resto, col, lin, ordem=False) or trecho(rota, tam, alvos[j], resto, col, lin, ordem=False, colisao=False)
        rota += passo
        if j < len(comidas):
            chegadas.append(len(rota) - 1)
    rota += [(col + 1 + k, rota[-1][1]) for k in range(1, 4)]                 # termina fora da tela
    return rota, chegadas, tamanhos


def jogo(semanas, estreito):
    L, A, p, x0, y0, col = (420, 384, 13.6, 26.4, 134, 27) if estreito else (846, 278, 14.6, 36, 142, len(semanas))
    blocos = math.ceil(len(semanas) / col)
    lin = blocos * 9 - 2                             # no celular o ano quebra em duas faixas
    lugar = lambda s, d: (s % col, d + s // col * 9)
    px = lambda c: (x0 + (c[0] + .5) * p, y0 + (c[1] + .5) * p)
    # dia da semana pela data: a primeira e a ultima semana podem vir incompletas
    dias = [(lugar(s, (date.fromisoformat(d).weekday() + 1) % 7), date.fromisoformat(d), q) for s, sem in enumerate(semanas) for d, q in sem]
    ativos = [d for d in dias if d[2]]
    maior, total = max((d[2] for d in ativos), default=1), sum(d[2] for d in ativos)
    nivel = [math.ceil(4 * d[2] / maior) for d in ativos]
    crescer, tam = [], INICIO
    for _ in ativos:
        crescer.append(min(1, MAXIMO - tam))
        tam += crescer[-1]
    rota, chegadas, tamanhos = caminho([d[0] for d in ativos], crescer, col, lin)
    passo = min(PASSO, DURACAO / (len(rota) + tam))
    T = round((len(rota) + tam) * passo + 3, 2)
    pct = lambda i: 100 * i * passo / T
    css, c, lado = "", "", p - 3

    def quadro(nome, de, ate, extra=""):
        """Visivel so entre dois instantes."""
        nonlocal css
        ini = "" if de <= 0 else "0%{opacity:0}"
        fim = "" if ate >= 100 else f"{ate:.2f}%,100%{{opacity:0}}"
        css += f"@keyframes {nome}{{{ini}{max(de, 0):.2f}%{{opacity:1}}{fim}}}.{nome}{{animation:{nome} {T}s step-end infinite}}"

    vazio = "".join(f"M{n(px(d[0])[0] - lado / 2)} {n(px(d[0])[1] - lado / 2)}h{n(lado)}v{n(lado)}h-{n(lado)}z" for d in dias)
    c += f'<path d="{vazio}" fill="#222936"/>'

    # meses: o mes da jogada acende
    ultimo, marcas = None, {}
    for (x, y), dia, _ in dias:
        if dia.day <= 7 and dia.month != ultimo and x < col - 1:
            ultimo = dia.month
            marcas[(dia.year, dia.month)] = (x0 + x * p, y0 + y // 9 * 9 * p - 9)
    for (ano, m), (x, y) in marcas.items():
        c += texto(x, y, MESES[m - 1][:3], 14, MEDIO)
        js = [j for j, d in enumerate(ativos) if (d[1].year, d[1].month) == (ano, m)]
        if js:
            nome = f"m{ano % 100}{m}"
            quadro(nome, pct(chegadas[js[0]]), pct(chegadas[js[-1] + 1]) if js[-1] + 1 < len(ativos) else pct(len(rota)))
            c += texto(x, y, MESES[m - 1][:3], 14, COR, 600, f'class="{nome}" opacity="0"')

    # dias com contribuicao: claros ate serem comidos, depois ficam marcados
    for j, (casa, dia, q) in enumerate(ativos):
        x, y = px(casa)
        t, op = pct(chegadas[j]), (.45, .62, .8, 1)[nivel[j] - 1]
        css += f"@keyframes d{j}{{0%,{t:.2f}%{{fill:#e6ebf1;opacity:{op}}}{t + .05:.2f}%,98%{{fill:#7a4d1c;opacity:1}}100%{{fill:#e6ebf1;opacity:{op}}}}}.d{j}{{animation:d{j} {T}s infinite}}"
        c += f'<rect class="d{j}" x="{n(x - lado / 2)}" y="{n(y - lado / 2)}" width="{n(lado)}" height="{n(lado)}" rx="2" fill="#e6ebf1" opacity="{op}"/>'

    # cobra: todos os gomos seguem a mesma rota, cada um um passo atras
    qs = ""
    for i, (x, y) in enumerate(rota):
        if 0 < i < len(rota) - 1 and (rota[i + 1][0] - x, rota[i + 1][1] - y) == (x - rota[i - 1][0], y - rota[i - 1][1]):
            continue
        a, b = px((x, y))
        qs += f"{pct(i):.3f}%{'' if i < len(rota) - 1 else ',100%'}{{transform:translate({n(a)}px,{n(b)}px)}}"
    css += f"@keyframes r{{{qs}}}"
    nasce, s = [0] * INICIO, ""
    for j, q in enumerate(crescer):
        nasce += [chegadas[j]] * q
    for g in reversed(range(tam)):
        z = lado + 2.6 if g == 0 else lado + 1 - 3.6 * g / tam
        cor = "#fff4e0" if g == 0 else COR
        anim = f"r {T}s linear {g * passo:.2f}s infinite both"
        if nasce[g]:
            nome = f"g{nasce[g]}"
            if f"@keyframes {nome}{{" not in css:
                css += f"@keyframes {nome}{{0%{{opacity:0}}{pct(nasce[g]):.2f}%{{opacity:1}}100%{{opacity:1}}}}"
            anim += f",{nome} {T}s step-end infinite"
        else:
            anim += f",sempre {T}s infinite"
        s += f'<rect style="animation:{anim}" x="{n(-z / 2)}" y="{n(-z / 2)}" width="{n(z)}" height="{n(z)}" rx="{3.4 if g == 0 else 2.4}" fill="{cor}" opacity="0"/>'
    css += "@keyframes sempre{0%,100%{opacity:1}}"
    c += s

    # placar: dia, mes, ano e o total que sobe
    xt, y1, tm = (27, 58, 25) if estreito else (36, 62, 30)
    dir_ = 'text-anchor="end"'
    fim_ = pct(len(rota))

    def placar(nome, titulo, sub, soma, base=False):
        cl = f'class="{nome}"' + ("" if base else ' opacity="0"')
        return f'<g {cl}>{texto(xt, y1, titulo, tm, CLARO, 600)}{texto(xt, y1 + 27, sub, 17, MEDIO)}{texto(L - xt, y1, soma, tm, COR, 600, dir_)}</g>'
    quadro("s", 0, pct(chegadas[0]) if ativos else fim_)
    c += placar("s", "Cobrinha do ano", "Cada quadrado claro é um dia com contribuição", 0)
    soma = 0
    for j, (casa, dia, q) in enumerate(ativos):
        soma += q
        t = pct(chegadas[j])
        quadro(f"h{j}", t, pct(chegadas[j + 1]) if j + 1 < len(ativos) else fim_)
        c += placar(f"h{j}", f"{'1º' if dia.day == 1 else dia.day} de {MESES[dia.month - 1]} de {dia.year}", f"{plural(q)} neste dia", soma)
        x, y = px(casa)
        css += f"@keyframes v{j}{{0%,{t:.2f}%{{opacity:0;transform:scale(1);animation-timing-function:cubic-bezier(.1,.7,.2,1)}}{t + .1:.2f}%{{opacity:.95;transform:scale(1);animation-timing-function:cubic-bezier(.1,.7,.2,1)}}{t + 3.6:.2f}%,100%{{opacity:0;transform:scale(3)}}}}.v{j}{{transform-origin:{n(x)}px {n(y)}px;animation:v{j} {T}s infinite}}"
        c += f'<rect class="v{j}" opacity="0" x="{n(x - p / 2)}" y="{n(y - p / 2)}" width="{n(p)}" height="{n(p)}" rx="3" fill="none" stroke="#fff4e0" stroke-width="1.4"/>'
    quadro("z", fim_, 100)
    dias_ = "1 dia" if len(ativos) == 1 else f"{len(ativos)} dias"
    c += placar("z", "Ano completo", f"{plural(total)} em {dias_}", total, True)

    t = f"Jogo da cobrinha no calendário de contribuições: {plural(total)} em {dias_} no último ano."
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {L} {A}" role="img" aria-label="{t}"><title>{t}</title><style>{FONTE}{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
            f'<defs>{DEFS}<clipPath id="q"><rect width="{L}" height="{A}" rx="10"/></clipPath></defs><g clip-path="url(#q)"><rect width="{L}" height="{A}" fill="url(#f)"/>{c}</g></svg>\n')
