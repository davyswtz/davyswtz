"""Gera assets/streak.svg e assets/grafico.svg com as contribuições do GitHub."""
import datetime as dt
import json
import os
import urllib.request

USUARIO = "davyswtz"
ANO_INICIAL = 2021
FUNDO, OSSO, MEIO, ESCURO = "#000000", "#ffffff", "#a6a6a6", "#3d3d3d"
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


def moldura(largura, altura, miolo):
    cantos = "".join(
        f'<path transform="translate({x} {y})" d="M0,-9Q1.5,-1.5 9,0Q1.5,1.5 0,9Q-1.5,1.5 -9,0Q-1.5,-1.5 0,-9Z" fill="{OSSO}"/>'
        for x in (12, largura - 12) for y in (12, altura - 12))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
            f'viewBox="0 0 {largura} {altura}">'
            f'<rect width="{largura}" height="{altura}" fill="{FUNDO}"/>'
            f'<rect x="12" y="12" width="{largura - 24}" height="{altura - 24}" fill="none" stroke="{OSSO}" stroke-width="2"/>'
            f'<rect x="18" y="18" width="{largura - 36}" height="{altura - 36}" fill="none" stroke="{MEIO}" stroke-dasharray="2 5"/>'
            f'{cantos}{miolo}</svg>')


def texto(x, y, conteudo, tamanho, cor=OSSO):
    escala = tamanho * 1.3 / FONTE["unidades"]
    avanco, partes = 0, []
    for letra in str(conteudo):
        largura, caminho = FONTE["glifos"][letra]
        partes.append(f'<path transform="translate({avanco} 0)" d="{caminho}"/>')
        avanco += largura
    return (f'<g transform="translate({x - avanco * escala / 2:.1f} {y:.1f}) scale({escala:.5f} {-escala:.5f})" '
            f'fill="{cor}">{"".join(partes)}</g>')


def svg_streak(total, atual, maior):
    numero = f"{total:,}".replace(",", ".")
    miolo = (texto(140, 82, numero, 36) + texto(140, 116, "contribuições", 15, MEIO)
             + f'<circle cx="400" cy="72" r="42" fill="none" stroke="{OSSO}" stroke-width="5"/>'
             + texto(400, 84, atual, 34) + texto(400, 146, "sequência atual", 15, MEIO)
             + texto(660, 82, maior, 36) + texto(660, 116, "maior sequência", 15, MEIO)
             + f'<path d="M270,42V138M530,42V138" stroke="{ESCURO}" stroke-width="2"/>')
    return moldura(800, 172, miolo)


def svg_grafico(dias):
    recorte = dias[-31:]
    teto = max(max(t for _, t in recorte), 4)
    teto += -teto % 4
    pontos = [(70 + i * 690 / (len(recorte) - 1), 240 - t * 170 / teto) for i, (_, t) in enumerate(recorte)]
    linha = "L".join(f"{x:.1f},{y:.1f}" for x, y in pontos)
    miolo = texto(400, 50, "contribuições dos últimos 31 dias", 17)
    for i in range(5):
        y = 240 - i * 170 / 4
        miolo += f'<path d="M70,{y:.1f}H760" stroke="{ESCURO}" stroke-dasharray="3 4"/>'
        miolo += texto(46, y + 4, teto * i // 4, 11, MEIO)
    miolo += f'<path d="M{pontos[0][0]},240L{linha}L{pontos[-1][0]},240Z" fill="{OSSO}" fill-opacity=".12"/>'
    miolo += f'<path d="M{linha}" fill="none" stroke="{OSSO}" stroke-width="2.5" stroke-linejoin="round"/>'
    for (x, y), (data, _) in zip(pontos, recorte):
        miolo += f'<rect x="{x - 3:.1f}" y="{y - 3:.1f}" width="6" height="6" fill="{OSSO}"/>'
        miolo += texto(x, 258, data.day, 10, MEIO)
    primeiro, ultimo = recorte[0][0], recorte[-1][0]
    periodo = f"{primeiro.day} {MESES[primeiro.month - 1]} a {ultimo.day} {MESES[ultimo.month - 1]}"
    miolo += texto(400, 274, periodo, 11, MEIO)
    return moldura(800, 300, miolo)


def gravar(dias, total, atual, maior):
    with open("assets/streak.svg", "w", encoding="utf-8") as arquivo:
        arquivo.write(svg_streak(total, atual, maior))
    with open("assets/grafico.svg", "w", encoding="utf-8") as arquivo:
        arquivo.write(svg_grafico(dias))


if __name__ == "__main__":
    historico = buscar_dias()
    gravar(historico, sum(t for _, t in historico), *sequencias(historico))
