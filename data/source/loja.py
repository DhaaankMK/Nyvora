# Loja de mods e jogos - Feito por DhaaankMK
import hashlib, io, json, os, re, subprocess, sys, urllib.request, zipfile
from pathlib import Path

CATALOGO = Path(__file__).resolve().parents[1] / "loja.json"

def catalogo():
    """Para adicionar um jogo novo, basta acrescentar um item em data/loja.json."""
    try:
        return json.loads(CATALOGO.read_text("utf-8"))
    except Exception:
        return []

_steam = []

def pasta_bonelab():                     # registro e disco: lê uma vez por minuto
    import time
    if not _steam or time.time() - _steam[0] > 60:
        _steam[:] = time.time(), _achar_bonelab()
    return _steam[1]

def _achar_bonelab():
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam")
        steam = Path(winreg.QueryValueEx(k, "SteamPath")[0])
        vdf = (steam / "steamapps" / "libraryfolders.vdf").read_text("utf-8")
        for lib in re.findall(r'"path"\s+"([^"]+)"', vdf):
            base = Path(lib.replace("\\\\", "\\")) / "steamapps"
            if (base / "appmanifest_1592190.acf").exists():
                return base / "common" / "BONELAB"
    except Exception:
        return None

def pasta_mods(jogo, cfg):
    escolhida = cfg.get("pastas", {}).get(jogo["id"])
    if escolhida:
        return Path(escolhida)
    if jogo["id"] == "minecraft":
        return Path(os.environ.get("APPDATA", Path.home())) / ".minecraft" / "mods"
    if jogo["id"] == "bonelab":
        exe = cfg.get("exes", {}).get("bonelab", "")
        if exe.lower().endswith("bonelab_steam_windows64.exe"):
            return Path(exe).parent / "Mods"
        pasta = pasta_bonelab()
        return pasta / "Mods" if pasta else None
    return None

def mod_instalado(jogo, cfg):
    pasta = pasta_mods(jogo, cfg)
    if not pasta or not pasta.is_dir():
        return False
    chave = jogo["repo"].lower().replace("-", "")
    return any(a.suffix.lower() == jogo["ext"] and chave in a.stem.lower().replace("-", "").replace("_", "")
               for a in pasta.iterdir())

def abrir_executavel(caminho):
    p = Path(caminho)
    if not p.is_file():
        raise FileNotFoundError("o executável não existe mais")
    if sys.platform == "win32":
        os.startfile(str(p), cwd=str(p.parent))
    else:
        subprocess.Popen([str(p)], cwd=str(p.parent))

def instalar(repo, destino, extensao):
    def abrir(url):
        req = urllib.request.Request(url, headers={"User-Agent": "Nyvora"})
        return urllib.request.urlopen(req, timeout=30).read()
    rel = json.loads(abrir(f"https://api.github.com/repos/DhaaankMK/{repo}/releases/latest"))
    a = next((a for a in rel["assets"] if a["name"].endswith(extensao)), None) \
        or next(a for a in rel["assets"] if a["name"].endswith(".zip"))
    dados = abrir(a["browser_download_url"])
    if a.get("digest") and a["digest"] != "sha256:" + hashlib.sha256(dados).hexdigest():
        raise ValueError("arquivo corrompido (SHA-256 diferente)")
    if a["name"].endswith(".zip"):     # aproveita só o arquivo do mod
        z = zipfile.ZipFile(io.BytesIO(dados))
        nome = next(n for n in z.namelist() if n.endswith(extensao))
        dados = z.read(nome)
    else:
        nome = a["name"]
    Path(destino).mkdir(parents=True, exist_ok=True)
    (Path(destino) / os.path.basename(nome)).write_bytes(dados)
    return f"Instalado: {os.path.basename(nome)} ({rel['tag_name']})"

def organizar_janelas(processo="bonelab_steam_windows64.exe"):
    """Minimiza o terminal do MelonLoader e traz a janela real do jogo para a frente."""
    if sys.platform != "win32":
        return
    import ctypes, threading, time, psutil
    from ctypes import wintypes
    u = ctypes.windll.user32
    Funcao = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def tarefa():
        feitas, fim = set(), time.time() + 180
        while time.time() < fim:
            pids = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == processo}
            def ver(h, _):
                if h in feitas or not u.IsWindowVisible(h):
                    return True
                titulo, classe, pid = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256), wintypes.DWORD()
                u.GetWindowTextW(h, titulo, 256)
                u.GetClassNameW(h, classe, 256)
                u.GetWindowThreadProcessId(h, ctypes.byref(pid))
                if titulo.value.startswith("MelonLoader"):
                    u.ShowWindow(h, 6)
                    feitas.add(h)
                elif pid.value in pids and classe.value == "UnityWndClass":
                    u.ShowWindow(h, 9)
                    u.SetForegroundWindow(h)
                    feitas.add(h)
                return True
            u.EnumWindows(Funcao(ver), 0)
            time.sleep(1)
    threading.Thread(target=tarefa, daemon=True).start()
