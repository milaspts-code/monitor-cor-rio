
import os
import re
import json
import requests
from pathlib import Path
from bs4 import BeautifulSoup
from datetime import datetime
from zoneinfo import ZoneInfo

SITE = "https://cor.rio/"
STATE_FILE = Path("estado.json")

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

def buscar_status():
    resposta = requests.get(
        SITE,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=30
    )
    resposta.raise_for_status()

    soup = BeautifulSoup(resposta.text, "html.parser")

    titulos = [
        h.get_text(" ", strip=True)
        for h in soup.find_all(["h1", "h2", "h3", "h4"])
    ]

    calor = None
    estagio = None

    for titulo in titulos:
        if calor is None:
            m = re.search(r"Calor\s*([1-5])", titulo, re.I)
            if m:
                calor = f"Calor {m.group(1)}"

        if estagio is None:
            m = re.search(r"Estágio\s*([1-5])", titulo, re.I)
            if m:
                estagio = f"Estágio {m.group(1)}"

    if not calor or not estagio:
        raise ValueError(
            f"Não foi possível identificar os dois status. "
            f"Calor={calor}, Estágio={estagio}"
        )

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

    if not STATE_FILE.exists():
        STATE_FILE.write_text(
            json.dumps(atual, ensure_ascii=False)
        )
        enviar_telegram(
            "🤖 Monitor COR-Rio iniciado!\n\n"
            f"Nível de calor: {atual['calor']}\n"
            f"Estágio operacional: {atual['estagio']}\n\n"
            "A partir de agora, avisarei quando houver mudanças."
        )
        return

    anterior = json.loads(STATE_FILE.read_text())
    mudancas = []

    for chave, nome in [
        ("calor", "Nível de calor"),
        ("estagio", "Estágio operacional")
    ]:
        if atual[chave] != anterior.get(chave):
            mudancas.append(
                f"{nome}: {anterior.get(chave)} → {atual[chave]}"
            )

    if mudancas:
        horario = datetime.now(
            ZoneInfo("America/Sao_Paulo")
        ).strftime("%d/%m/%Y às %H:%M")

        enviar_telegram(
            "🚨 MUDANÇA NO COR-RIO\n\n"
            + "\n".join(mudancas)
            + f"\n\nHorário: {horario}\n{SITE}"
        )

    STATE_FILE.write_text(
        json.dumps(atual, ensure_ascii=False)
    )


if __name__ == "__main__":
    main()
