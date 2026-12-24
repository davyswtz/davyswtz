"""Gera assets/stats.svg com as contribuições do GitHub."""
import datetime as dt
import json
import os
import urllib.request

USUARIO = "davyswtz"
ANO_INICIAL = 2021
FUNDO, OSSO, MEIO, ESCURO = "#08060a", "#ece7dd", "#a39d96", "#3a3238"
VINHO = "#5c0b18"
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "glifos.json"), encoding="utf-8") as _f:
    FONTE = json.load(_f)
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()


def buscar_dias():
    consulta = """query($u:String!,$de:DateTime!,$ate:DateTime!){user(login:$u){
      contributionsCollection(from:$de,to:$ate){contributionCalendar{
      weeks{contributionDays{date contributionCount}}}}}}"""
    hoje = dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date()
    dias = {}
    for ano in range(ANO_INICIAL, hoje.year + 1):
        corpo = {"query": consulta, "variables": {
            "u": USUARIO, "de": f"{ano}-01-01T00:00:00Z", "ate": f"{ano}-12-31T23:59:59Z"}}
        pedido = urllib.request.Request(
            "https://api.github.com/graphql", json.dumps(corpo).encode(),
            {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            dados = json.load(resposta)
        if "errors" in dados:
            raise SystemExit(dados["errors"])
        semanas = dados["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        for semana in semanas:
            for d in semana["contributionDays"]:
                data = dt.date.fromisoformat(d["date"])
                if data <= hoje:
                    dias[data] = d["contributionCount"]
    return sorted(dias.items())


def sequencias(dias):
    maior = atual = 0
    for posicao, (_, total) in enumerate(dias):
        if total:
            atual += 1
            maior = max(maior, atual)
        elif posicao != len(dias) - 1:  # hoje sem commit ainda não quebra a sequência
            atual = 0
    return atual, maior


def janela(largura, altura, miolo):
    botoes = "".join(
        f'<rect x="{largura - 100 + i * 30}" y="12" width="22" height="22" fill="{FUNDO}" stroke="{OSSO}" stroke-width="2"/>'
        for i in range(3))
    sinais = (f'<path d="M{largura - 95},28h12M{largura - 65},17h12v12h-12zM{largura - 34},17l12,12m0,-12l-12,12" '
              f'fill="none" stroke="{OSSO}" stroke-width="2"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
            f'viewBox="0 0 {largura} {altura}">'
            f'<rect width="{largura}" height="{altura}" fill="{FUNDO}"/>'
            f'<rect x="6" y="6" width="{largura - 12}" height="34" fill="{VINHO}"/>{botoes}{sinais}'
            f'<path d="M6,42H{largura - 6}" stroke="{OSSO}" stroke-width="2"/>'
            f'<rect x="3" y="3" width="{largura - 6}" height="{altura - 6}" fill="none" stroke="{OSSO}" stroke-width="3"/>'
            f'{texto(78, 32, "stats.sys", 20)}{miolo}</svg>')


def texto(x, y, conteudo, tamanho, cor=OSSO):
    escala = tamanho * 1.3 / FONTE["unidades"]
    avanco, partes = 0, []
    for letra in str(conteudo):
        largura, caminho = FONTE["glifos"][letra]
        partes.append(f'<path transform="translate({avanco} 0)" d="{caminho}"/>')
        avanco += largura
    return (f'<g transform="translate({x - avanco * escala / 2:.1f} {y:.1f}) scale({escala:.5f} {-escala:.5f})" '
            f'fill="{cor}">{"".join(partes)}</g>')


def svg_painel(dias, total, atual, maior):
    miolo = ""
    for x, valor, legenda in ((150, f"{total:,}".replace(",", "."), "contribuições"),
                              (400, atual, "dias seguidos"), (650, maior, "maior sequência")):
        miolo += texto(x, 88, valor, 36) + texto(x, 114, legenda, 17, MEIO)
    miolo += f'<path d="M275,62V114M525,62V114" stroke="{ESCURO}" stroke-width="2"/>'
    recorte = dias[-31:]
    teto = max(max(t for _, t in recorte), 1)
    pontos = [(50 + i * 700 / (len(recorte) - 1), 250 - t * 104 / teto) for i, (_, t) in enumerate(recorte)]
    linha = "L".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
    miolo += f'<path d="M50,250H750" stroke="{ESCURO}" stroke-width="2"/>'
    miolo += f'<path d="M50,250L{linha}L750,250Z" fill="{OSSO}" fill-opacity=".14"/>'
    miolo += f'<path d="M{linha}" fill="none" stroke="{OSSO}" stroke-width="3" stroke-linejoin="round"/>'
    for x, y in pontos:
        miolo += f'<rect x="{x - 3:.1f}" y="{y - 3:.1f}" width="6" height="6" fill="{OSSO}"/>'
    miolo += texto(400, 278, "últimos 31 dias", 16, MEIO)
    return janela(800, 294, miolo)


def gravar(dias, total, atual, maior):
    with open("assets/stats.svg", "w", encoding="utf-8") as arquivo:
        arquivo.write(svg_painel(dias, total, atual, maior))


if __name__ == "__main__":
    historico = buscar_dias()
    gravar(historico, sum(t for _, t in historico), *sequencias(historico))
