"""Gera as imagens do perfil.

Uso: python scripts/perfil.py                     (no GitHub Actions, com GITHUB_TOKEN)
     python scripts/perfil.py contribuicoes.json  (com uma resposta salva da API)
"""
import json, os, sys, urllib.request
from pathlib import Path

from cobrinha import jogo
from missoes import PROJETOS, capa, cartao

USUARIO = "Luckleal"
ASSETS = Path(__file__).resolve().parent.parent / "assets"


def contribuicoes(argv):
    if len(argv) == 2:
        corpo = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    else:
        consulta = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
        pedido = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": consulta, "variables": {"u": USUARIO}}).encode(),
            headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"})
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            corpo = json.load(resposta)
    if corpo.get("errors"):
        raise SystemExit(f"Erro da API do GitHub: {corpo['errors']}")
    cal = corpo["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [[(d["date"], d["contributionCount"]) for d in s["contributionDays"]] for s in cal["weeks"]]


def main(argv):
    semanas = contribuicoes(argv)
    ASSETS.mkdir(exist_ok=True)
    saidas = {"capa": capa(False), "capa-celular": capa(True), "jogo": jogo(semanas, False), "jogo-celular": jogo(semanas, True)}
    saidas |= {f"projeto-{nome}": cartao(*p) for nome, p in PROJETOS.items()}
    for nome, svg in saidas.items():
        (ASSETS / f"{nome}.svg").write_text(svg, encoding="utf-8", newline="\n")
        print(nome, len(svg) // 1024, "KB")


if __name__ == "__main__":
    main(sys.argv)
