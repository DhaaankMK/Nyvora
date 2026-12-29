# Auto-atualização pelas Releases - Feito por DhaaankMK
import hashlib, io, json, os, re, shutil, sys, urllib.error, urllib.request, zipfile
from pathlib import Path

REPO = "https://github.com/DhaaankMK/Nyvora"
VERSAO = "1.0"
RAIZ = Path(__file__).resolve().parents[2]
PACOTE = RAIZ / "data" / "update" / "pacote.zip"
ANTIGOS = ["Iniciar.py", "Iniciar.bat", "data/cache/boot_splash.ogg",
           *[f"data/SFX/soundtrack/soundtrack_{i}.mp3" for i in range(1, 7)]]

def baixar(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Nyvora"}), timeout=60).read()

def num(v):
    p = [int(x) for x in v.strip("vV.").split(".")]
    return tuple(p + [0] * (3 - len(p)))

def atualizar():
    """Só baixa; a troca dos arquivos acontece na próxima abertura."""
    repo = re.sub(r"^https?://github\.com/|\.git$|/+$", "", REPO.strip())
    if not repo:
        return "Repositório ainda não configurado"
    try:
        rel = json.loads(baixar(f"https://api.github.com/repos/{repo}/releases/latest"))
    except urllib.error.HTTPError as e:
        return "Nenhuma Release publicada ainda" if e.code == 404 else f"GitHub indisponível ({e.code})"
    except OSError:
        return "Sem internet para verificar"
    m = re.search(r"VERSION\s*=\s*\{?\s*v?(\d+(?:\.\d+)*)", rel.get("body") or "", re.I)
    if not m:
        return "Release sem VERSION="
    if num(m[1]) <= num(VERSAO):
        return "Você já está na versão mais nova"
    a = next((a for a in rel["assets"] if a["name"] == "Nyvora-Source.zip"), None)
    if not a:
        return "Release sem o Nyvora-Source.zip"
    if getattr(sys, "frozen", False):        # trocar .py não atualiza um .exe
        return f"Atualização {m[1]} disponível: baixe a nova versão no GitHub"
    dados = baixar(a["browser_download_url"])
    if a.get("digest") != "sha256:" + hashlib.sha256(dados).hexdigest():
        return "SHA-256 não confere; nada foi alterado"
    PACOTE.parent.mkdir(parents=True, exist_ok=True)
    PACOTE.write_bytes(dados)
    return f"Atualização {m[1]} baixada: feche e abra o Nyvora"

def aplicar():
    if not PACOTE.is_file():
        return False
    copia, feitos = PACOTE.parent / "backup", []
    shutil.rmtree(copia, ignore_errors=True)
    try:
        z = zipfile.ZipFile(io.BytesIO(PACOTE.read_bytes()))
        for membro in z.namelist():
            n = membro.removeprefix("Nyvora/")
            d = (RAIZ / n).resolve()
            if not n or n.endswith("/") or RAIZ not in d.parents or n.startswith(("data/saves", "data/update", "plugins")):
                continue
            if d.exists():
                (copia / n).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(d, copia / n)
            feitos.append(n)
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_bytes(z.read(membro))
        for n in ANTIGOS:
            (RAIZ / n).unlink(missing_ok=True)
        return True
    except Exception as e:
        print("Atualização falhou, restaurando:", e)
        for n in feitos:
            if (copia / n).exists():
                shutil.copy2(copia / n, RAIZ / n)
        return False
    finally:
        PACOTE.unlink(missing_ok=True)
