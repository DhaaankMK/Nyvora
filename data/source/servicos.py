# Serviços em segundo plano - Feito por DhaaankMK
import json, subprocess, sys, threading, time, webbrowser
from pathlib import Path
import psutil

SAVES = Path(__file__).resolve().parents[1] / "saves"
ARQ = SAVES / "servicos.json"
cfg, salvar_cfg = {}, lambda: None          # preenchidos pelo Hub
tocar_musica = lambda: None
avisos, toast = [], ["", 0]
try:
    dados = json.loads(ARQ.read_text("utf-8"))
except Exception:
    dados = {"alarmes": [], "agenda": {}}
timer = [0]                                  # horário em que o timer acaba
_tocou, _ultimo = set(), 0

def gravar():
    SAVES.mkdir(parents=True, exist_ok=True)
    ARQ.write_text(json.dumps(dados), "utf-8")

def avisar(texto):
    avisos.insert(0, time.strftime("%H:%M  ") + texto)
    del avisos[50:]
    toast[:] = [texto, time.time() + 8]

def tick(tocar):
    global _ultimo
    if time.time() - _ultimo < 1:
        return
    _ultimo = time.time()
    hm, dia = time.strftime("%H:%M"), time.strftime("%Y-%m-%d")
    vencidos = [("Alarme " + a, (a, dia)) for a in dados["alarmes"] if a == hm]
    vencidos += [("Agenda: " + t, (t, dia)) for t in dados["agenda"].get(dia, []) if hm >= "09:00"]
    if timer[0] and time.time() >= timer[0]:
        timer[0] = 0
        vencidos.append(("Timer terminou", time.time()))
    for texto, chave in vencidos:
        if chave not in _tocou:
            _tocou.add(chave)
            avisar(texto)
            tocar("Notification")

_cache = [0, ("...", "...")]

def status():
    if time.time() - _cache[0] > 5:
        _cache[0] = time.time()
        threading.Thread(target=lambda: _cache.__setitem__(1, _ler_status()), daemon=True).start()
    return _cache[1]

def _ler_status():
    b = psutil.sensors_battery()
    rede = any(s.isup for n, s in psutil.net_if_stats().items() if "loop" not in n.lower() and n != "lo")
    return (f"{b.percent:.0f}%" if b else "Na tomada"), ("Rede ok" if rede else "Sem rede")

def steamvr_ativo():
    return any((p.info["name"] or "").lower().startswith("vrserver") for p in psutil.process_iter(["name"]))

def iniciar_steamvr():                      # BETA: só abre o runtime
    if not steamvr_ativo():
        webbrowser.open("steam://rungameid/250820")
        avisar("SteamVR (beta): iniciando")
        threading.Thread(target=_esperar_steamvr, daemon=True).start()

def _esperar_steamvr():
    for _ in range(30):
        time.sleep(2)
        if steamvr_ativo():
            return avisar("SteamVR (beta): rodando em segundo plano")
    avisar("SteamVR não abriu; confira se está instalado")

def windows(pagina):
    if sys.platform == "win32":
        import os
        os.startfile("ms-settings:" + pagina)
