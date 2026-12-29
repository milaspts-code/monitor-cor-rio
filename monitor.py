
import os
import re
import json
import requests
from bs4 import BeautifulSoup
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo

SITE = "https://cor.rio/"
STATE_FILE = Path("estado.json")

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def buscar_status():
    resposta = requests.get(SITE, timeout=30)
    resposta.raise_for_status()

    soup = BeautifulSoup(resposta.text, "html.parser")

    titulos = [
        h.get_text(" ", strip=True)
        for h in soup.find_all(["h2", "h3", "h4"])
    ]

    calor = None
    estagio = None

    for titulo in titulos:
        if calor is None:
            m = re.search(r"calor\s*([1-5])", titulo, re.I)
            if m:
                calor = f"Calor {m.group(1)}"

        if estagio is None:
            m = re.search(r"estágio\s*([1-5])", titulo, re.I)
            if m:
                estagio = f"Estágio {m.group(1)}"

    if not calor and not estagio:
        raise ValueError("Não foi possível identificar os status.")

    return {"calor": calor, "estagio": estagio}

def enviar_telegram(mensagem):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    resposta = requests.post(
        url,
        data={"chat_id": CHAT_ID, "text": mensagem},
        timeout=30
    )
    resposta.raise_for_status()

def main():
    atual = buscar_status()

    if STATE_FILE.exists():
        anterior = json.loads(STATE_FILE.read_text())
    else:
        anterior = {}

    mudancas = []

    for chave, nome in [
        ("calor", "Nível de calor"),
        ("estagio", "Estágio operacional")
    ]:
        if atual.get(chave) and anterior.get(chave) != atual[chave]:
            mudancas.append(
                f"{nome}: {anterior.get(chave, 'Primeira leitura')} → {atual[chave]}"
            )

    if mudancas:
        horario = datetime.now(
            ZoneInfo("America/Sao_Paulo")
        ).strftime("%d/%m/%Y às %H:%M")

        mensagem = (
            "🚨 ATUALIZAÇÃO DO COR-RIO\n\n"
            + "\n".join(mudancas)
            + f"\n\nConsulta: {horario}\n"
            + SITE
        )

        enviar_telegram(mensagem)

    STATE_FILE.write_text(
        json.dumps(atual, ensure_ascii=False, indent=2)
    )

if __name__ == "__main__":
    main()

