# Plugins .json: só sons, apps (site https) e fundos 3D. Nunca executam código.
import base64, json
from pathlib import Path

PASTA = Path(__file__).resolve().parents[2] / "plugins"
SONS = {"Click", "Click_2", "Debug_", "Error", "Game_Starting", "Mobile_phone_connected",
        "Mobile_phone_disconnected", "Notification", "Starting",
        "faixa_1", "faixa_2", "faixa_3", "faixa_4", "faixa_5", "faixa_6"}
sons, apps, fundos, erros = {}, {}, {}, []

def cor(v):
    if len(v) != 3 or not all(type(c) in (int, float) and 0 <= c <= 1 for c in v):
        raise ValueError("cor inválida")
    return tuple(v)

def carregar():
    PASTA.mkdir(exist_ok=True)
    for arq in sorted(PASTA.glob("*.json")):
        try:
            if arq.stat().st_size > 8_000_000:
                raise ValueError("maior que 8 MB")
            p = json.loads(arq.read_text("utf-8"))
            tipo, nome = p["tipo"], str(p["nome"])[:24]
            if tipo == "som" and p["som"] in SONS:
                sons[p["som"]] = base64.b64decode(p["mp3_base64"], validate=True)
            elif tipo == "app" and str(p["url"]).startswith("https://"):
                apps[nome] = p["url"]
            elif tipo == "fundo" and p["cena"] in range(7):
                fundos[nome] = (p["cena"], cor(p["cor1"]), cor(p["cor2"]))
            else:
                raise ValueError("tipo ou valor não permitido")
        except Exception as e:
            erros.append(f"{arq.name}: {e}"[:80])
