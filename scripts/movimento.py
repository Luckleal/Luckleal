"""Movimento dos animais: devolve a posicao de cada junta em cada quadro do ciclo.

Felino: os angulos de cada osso ao longo do passo inteiro foram lidos da figura 5
(tigre) de Day e Jayne (2007), J. Exp. Biol. 210, 642-654. O intervalo entre as
patas veio da sequencia "Tigress walking" de Eadweard Muybridge (1884-1886).
O pe de apoio fica parado no chao; os angulos cedem o minimo para isso.

Unidades: x para a frente, y para cima, chao em y = 0. Tempo t de 0 a 1 por ciclo.
"""
import math

GRAU = math.pi / 180


def curva(chaves, t):
    """Interpolacao suave e periodica entre chaves (tempo, valor)."""
    t %= 1
    n = len(chaves)
    ks = [(chaves[i % n][0] + i // n, chaves[i % n][1]) for i in range(-1, n + 3)]
    for i in range(1, len(ks) - 2):
        (t0, v0), (t1, v1), (t2, v2), (t3, v3) = ks[i - 1:i + 3]
        if t1 <= t <= t2:
            h = t2 - t1
            m1, m2 = (v2 - v0) / (t2 - t0) * h, (v3 - v1) / (t3 - t1) * h
            s = (t - t1) / h
            return (2 * s**3 - 3 * s**2 + 1) * v1 + (s**3 - 2 * s**2 + s) * m1 + (3 * s**2 - 2 * s**3) * v2 + (s**3 - s**2) * m2
    return chaves[0][1]


def junta(a, b, l1, l2, lado):
    """Cinematica inversa de dois ossos; lado +1 dobra para a frente, -1 para tras."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(abs(l1 - l2) + .1, min(math.hypot(dx, dy), (l1 + l2) * .997))
    base = math.atan2(dy, dx)
    abre = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    ang = base + lado * abre
    return a[0] + l1 * math.cos(ang), a[1] + l1 * math.sin(ang)


class Perna:
    def __init__(self, ossos, apoio, passada, contato, metapodio, dedos, levanta, lado, descola=.2):
        self.ossos, self.apoio, self.passada, self.contato = ossos, apoio, passada, contato
        self.metapodio, self.dedos, self.levanta, self.lado, self.descola = metapodio, dedos, levanta, lado, descola

    def pe(self, u):
        """Base dos dedos e inclinacao deles. No apoio o pe recua na velocidade exata do chao."""
        u %= 1
        sola, dedo = 5, self.ossos[3]

        def apoiado(u):
            x = self.contato - self.passada * u
            f = max(0, (u - (self.apoio - self.descola)) / self.descola)
            psi = self.dedos * f * f * (3 - 2 * f) * GRAU   # gira sobre a ponta dos dedos
            return x + dedo * (1 - math.cos(psi)), sola + dedo * math.sin(psi), psi

        if u <= self.apoio:
            return apoiado(u)
        resto = 1 - self.apoio
        s = (u - self.apoio) / resto
        x0, y0, p0 = apoiado(self.apoio)
        x1, y1 = self.contato, sola
        v = -self.passada * resto        # chega ao chao ja na velocidade dele
        x = (2 * s**3 - 3 * s**2 + 1) * x0 + (s**3 - 2 * s**2 + s) * v * .6 + (3 * s**2 - 2 * s**3) * x1 + (s**3 - s**2) * v * .6
        suave = s * s * (3 - 2 * s)
        y = y0 + (y1 - y0) * suave + self.levanta * math.sin(math.pi * s ** .85) ** 1.3
        return x, y, p0 * (1 - suave) + 22 * GRAU * math.sin(math.pi * s) * (1 - s)

    def pose(self, raiz, corpo_x, u):
        fx, fy, psi = self.pe(u)
        mp = (corpo_x + fx, fy)
        a = curva(self.metapodio, u) * GRAU
        l1, l2, l3, l4 = self.ossos
        tornozelo = (mp[0] - l3 * math.sin(a), mp[1] + l3 * math.cos(a))
        meio = junta(raiz, tornozelo, l1, l2, self.lado)
        # se a perna nao alcanca, o osso cede no tornozelo e nao no chao
        d = math.hypot(tornozelo[0] - meio[0], tornozelo[1] - meio[1])
        falta = d - l2
        ponta = (mp[0] + l4 * math.cos(psi), mp[1] - l4 * math.sin(psi))
        return [raiz, meio, tornozelo, mp, ponta], falta


class Quadrupede:
    def __init__(self, frente, tras, tronco, quadril, ombro, fases, balanco, escapula):
        self.frente, self.tras, self.tronco = frente, tras, tronco
        self.quadril, self.ombro, self.fases, self.balanco, self.escapula = quadril, ombro, fases, balanco, escapula

    def quadro(self, t):
        ft, ff, lt, lf = self.fases      # perto-tras, perto-frente, longe-tras, longe-frente
        meio_t, meio_f = self.tras.apoio / 2, self.frente.apoio / 2
        bt, bf = self.balanco
        q = {"quadril": (0, self.quadril + bt * math.cos(4 * math.pi * (t - ft - meio_t))),
             "peito": (self.tronco, self.ombro + bf * math.cos(4 * math.pi * (t - ff - meio_f)))}
        falta = 0
        for nome, fase_t, fase_f, lado in (("perto", ft, ff, 1), ("longe", lt, lf, 1)):
            ut, uf = (t - fase_t) % 1, (t - fase_f) % 1
            # a bacia cai um pouco do lado que esta no ar
            cai = 2.5 * math.cos(2 * math.pi * (ut - meio_t))
            q[nome + "_tras"], f1 = self.tras.pose((0, q["quadril"][1] + cai), 0, ut)
            # a escapula leva o ombro para a frente no contato e para tras no fim do apoio
            a, amp, sobe = self.frente.apoio, *self.escapula
            desl = curva([(0, amp), (a / 2, 0), (a, -amp), ((1 + a) / 2, .15 * amp)], uf)
            alto = curva([(0, 0), (a / 2, sobe), (a, 0), ((1 + a) / 2, -sobe * .5)], uf)
            ombro = (self.tronco + desl, q["peito"][1] + alto * .25)
            q[nome + "_frente"], f2 = self.frente.pose(ombro, self.tronco, uf)
            q[nome + "_escapula"] = [(self.tronco - 26 - desl * .35, q["peito"][1] + 62 + alto), ombro]
            falta = max(falta, f1, f2)
        q["falta"] = falta
        return q


# graus em relacao a vertical, positivos com a ponta para a frente; 0 = pata toca o chao
TIGRE = {
    "tras": [
        [(0, 42), (.1, 34), (.2, 26), (.3, 17), (.4, 10), (.5, 2), (.6, -1), (.68, 13), (.76, 28), (.85, 43), (.93, 45)],
        [(0, -1), (.1, -13), (.2, -24), (.3, -33), (.4, -37), (.5, -40), (.6, -49), (.72, -62), (.8, -45), (.88, -18), (.94, -3)],
        [(0, 44), (.1, 38), (.2, 21), (.3, 14), (.4, 2), (.5, -11), (.62, -28), (.7, -12), (.8, 18), (.88, 36), (.95, 42)]],
    "frente": [
        [(0, 0), (.1, -6), (.2, -14), (.3, -26), (.4, -36), (.5, -45), (.6, -53), (.68, -62), (.76, -55), (.85, -36), (.93, -10)],
        [(0, 25), (.1, 17), (.2, 9), (.3, 2), (.4, -7), (.5, -18), (.6, -25), (.66, -14), (.74, 8), (.82, 32), (.88, 38), (.95, 30)],
        [(0, 42), (.1, 40), (.2, 36), (.3, 31), (.4, 22), (.5, 6), (.6, -32), (.67, -70), (.75, -55), (.82, -22), (.9, 14), (.96, 38)]],
}


class Felino:
    """Passada de 129% da perna de tras; apoio de 66% (tras) e 67% (frente) do ciclo."""
    quadros = 60

    def __init__(self):
        lt, lf = 205, 172
        self.ossos = {"tras": [.33 * lt, .35 * lt, .21 * lt, 24], "frente": [.35 * lf, .35 * lf, .15 * lf, 24]}
        self.apoio = {"tras": .66, "frente": .67}
        self.altura = {"tras": .79 * lt, "frente": .775 * lf}
        self.tronco, self.passada = 208, 1.29 * lt
        self.fases = {"tras": 0, "frente": .16}  # a dianteira segue a traseira do mesmo lado
        self.tabela = {k: self._resolve(k) for k in ("tras", "frente")}

    def raiz(self, qual, u):
        """Quadril quase parado; o ombro avanca e recua com a escapula, que sobe sob o peso."""
        meio = self.apoio[qual] / 2
        x, y = 0, self.altura[qual] + 2 * math.cos(4 * math.pi * (u - meio))
        if qual == "frente":
            x = curva([(0, 19), (.33, 0), (.66, -20), (.84, 3)], u)
            y += curva([(0, -1), (.33, 3), (.66, -1), (.84, -4)], u)
        return x, y

    def _resolve(self, qual):
        ossos, apoio, n = self.ossos[qual], self.apoio[qual], self.quadros
        livre, sola = [], 6

        def direta(raiz, angs):
            x, y = raiz
            for c, g in zip(ossos, angs):
                x, y = x + c * math.sin(g * GRAU), y - c * math.cos(g * GRAU)
            return x, y
        for i in range(n):
            u = i / n
            angs = [curva(k, u) for k in TIGRE[qual]]
            livre.append((u, angs, direta(self.raiz(qual, u), angs)))
        # contato que melhor encaixa os angulos medidos numa pata que recua na velocidade do chao
        apoiados = [(u, p[0]) for u, _, p in livre if u < apoio - .12]
        contato = sum(x + self.passada * u for u, x in apoiados) / len(apoiados)
        gira = .17                               # fim do apoio: rola sobre os dedos

        def no_chao(u):
            f = max(0, (u - (apoio - gira)) / gira)
            psi = 58 * f * f * GRAU
            return contato - self.passada * u + ossos[3] * (1 - math.cos(psi)), sola + ossos[3] * math.sin(psi), psi
        fim, ini = no_chao(apoio), no_chao(0)
        solto = lambda u: direta(self.raiz(qual, u), [curva(k, u) for k in TIGRE[qual]])
        e0 = [fim[k] - solto(apoio)[k] for k in (0, 1)]
        e1 = [ini[k] - solto(1)[k] for k in (0, 1)]
        saida = []
        for u, angs, p in livre:
            if u <= apoio:
                alvo = no_chao(u)
            else:                                # balanco: segue o tigre e fecha as pontas suavemente
                r = (u - apoio) / (1 - apoio)
                w = r * r * (3 - 2 * r)
                x, y = p[0] + e0[0] * (1 - w) + e1[0] * w, p[1] + e0[1] * (1 - w) + e1[1] * w
                piso = sola + 5 * math.sin(math.pi * r)
                y = piso + math.log(1 + math.exp((y - piso) / 2.5)) * 2.5 if y - piso < 40 else y
                alvo = x, y, curva([(0, 58), (.3, 66), (.62, 14), (.85, -10)], r) * GRAU if r < .85 else -10 * (1 - r) / .15 * GRAU
            alvo = alvo[0], alvo[1], min(alvo[2], math.asin(max(-1, min(1, (alvo[1] - 5) / ossos[3]))))
            a, peso = list(angs), (.6, 1, 1.5)
            for _ in range(60):                  # menor desvio que poe a pata no alvo
                x, y = direta(self.raiz(qual, u), a)
                ex, ey = alvo[0] - x, alvo[1] - y
                j = [(c * math.cos(g * GRAU), c * math.sin(g * GRAU)) for c, g in zip(ossos, a)]
                m11 = sum(w * q[0] ** 2 for w, q in zip(peso, j)) + 2
                m22 = sum(w * q[1] ** 2 for w, q in zip(peso, j)) + 2
                m12 = sum(w * q[0] * q[1] for w, q in zip(peso, j))
                det = m11 * m22 - m12 * m12
                lx, ly = (m22 * ex - m12 * ey) / det, (m11 * ey - m12 * ex) / det
                a = [g + w * (q[0] * lx + q[1] * ly) / GRAU * .8 for g, w, q in zip(a, peso, j)]
            saida.append((a, alvo[2]))
        return saida

    def pose(self, qual, u):
        """Juntas da raiz ate a ponta dos dedos; x relativo ao quadril ou ao ombro."""
        f = (u % 1) * self.quadros
        i, r = int(f) % self.quadros, f % 1
        (a, p), (b, q) = self.tabela[qual][i], self.tabela[qual][(i + 1) % self.quadros]
        pts = [self.raiz(qual, u % 1)]
        for c, g, h in zip(self.ossos[qual], a, b):
            t = (g + (h - g) * r) * GRAU
            pts.append((pts[-1][0] + c * math.sin(t), pts[-1][1] - c * math.cos(t)))
        psi = p + (q - p) * r
        pts.append((pts[-1][0] + self.ossos[qual][3] * math.cos(psi), pts[-1][1] - self.ossos[qual][3] * math.sin(psi)))
        return pts


def cervo():
    """Trote: pares em diagonal, apoio curto e um instante com as quatro patas no ar."""
    passada = 280
    frente = Perna([56, 70, 52, 14], .4, passada, 52, [(0, 20), (.2, 0), (.34, -20), (.4, -36), (.54, -74), (.7, -52), (.88, 16)], 40, 40, -1, .12)
    tras = Perna([66, 76, 68, 14], .4, passada, 50, [(0, 30), (.2, 8), (.34, -16), (.4, -30), (.55, -48), (.75, 12), (.9, 34)], 40, 18, 1, .12)
    return Quadrupede(frente, tras, 158, 174, 160, (0, .5, .5, 0), (-4, -4), (13, 4))


def angulo(a, b):
    """Inclinacao de um osso em relacao a vertical, como na tabela 6 do estudo."""
    return math.degrees(math.atan2(b[0] - a[0], a[1] - b[1]))


if __name__ == "__main__":  # compara o passo inteiro com as medidas do tigre
    f = Felino()
    for qual, nomes in (("tras", ("femur", "tibia", "metatarso")), ("frente", ("umero", "radio", "metacarpo"))):
        for i, nome in enumerate(nomes):
            difs = [abs(angulo(*f.pose(qual, k / 60)[i:i + 2]) - curva(TIGRE[qual][i], k / 60)) for k in range(60)]
            print(f"{nome:10} erro medio {sum(difs) / 60:4.1f}  maior {max(difs):4.1f} graus")
        apoio = [f.pose(qual, k / 100)[3] for k in range(int(f.apoio[qual] * 100) - 17)]
        xs = [x + f.passada * k / 100 for k, (x, _) in enumerate(apoio)]
        print(f"  pata: escorrega {max(xs) - min(xs):.2f}, altura maxima no balanco {max(f.pose(qual, k / 100)[3][1] for k in range(100)) - 6:.0f}, menor altura {min(min(p[1] for p in f.pose(qual, k / 100)[3:]) for k in range(100)):.1f}")
