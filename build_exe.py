# Compila o Nyvora em .exe (--onedir --noconsole) - Feito por DhaaankMK
import ast, importlib, os, shutil, subprocess, sys
from pathlib import Path

# o Nyvora é compilado com o Python 3.13: troca sozinho se abrir com outro (ex.: 3.15)
if sys.platform == "win32" and sys.version_info[:2] != (3, 13):
    if os.environ.get("NYVORA_BUILD313") or subprocess.call(["py", "-3.13", "-c", "pass"]):
        sys.exit("Instale o Python 3.13 (64 bits) e rode de novo.")
    os.environ["NYVORA_BUILD313"] = "1"
    sys.exit(subprocess.call(["py", "-3.13", str(Path(__file__).resolve())]))

RAIZ = Path(__file__).resolve().parent
FONTES = list((RAIZ / "data" / "source").glob("*.py"))
locais = {f.stem for f in FONTES}

nomes = set()                       # bibliotecas que o PyInstaller não veria sozinho
for f in [RAIZ / "Nyvora.py", *FONTES]:
    for no in ast.walk(ast.parse(f.read_text("utf-8-sig"))):
        if isinstance(no, ast.Import):
            nomes.update(a.name for a in no.names)
        elif isinstance(no, ast.ImportFrom) and no.level == 0:
            nomes.add(no.module)
if sys.platform != "win32":
    nomes -= {"winreg"}

# confere o Python que vai compilar ANTES de gerar um .exe quebrado
print("Compilando com:", sys.executable, sys.version.split()[0])
def em_falta():
    importlib.invalidate_caches()
    falta = []
    for n in ["PyInstaller", "moderngl", "glcontext", "numpy", "pygame", "cv2", "PySide6", "psutil", "imageio_ffmpeg"]:
        try:
            importlib.import_module(n)
        except Exception as e:
            falta.append(f"{n} ({e})")
    return falta

if em_falta():
    print("Instalando o que falta neste Python...")
    subprocess.call([sys.executable, "-m", "pip", "install", "-r", str(RAIZ / "requirements.txt"), "pyinstaller"])
    if em_falta():
        sys.exit("Ainda faltam: " + ", ".join(em_falta()))

# copia os dados sem as suas configurações, logs e cache
dados = RAIZ / "build" / "dados"
shutil.rmtree(dados, ignore_errors=True)
shutil.copytree(RAIZ / "data", dados / "data",
                ignore=shutil.ignore_patterns("saves", "logs", "cache", "update", "ambientes", "__pycache__"))
shutil.copytree(RAIZ / "plugins", dados / "plugins")

cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onedir", "--noconsole", "--clean", "--name", "Nyvora",
       "--add-data", f"{dados / 'data'}{os.pathsep}data", "--add-data", f"{dados / 'plugins'}{os.pathsep}plugins",
       "--collect-all", "imageio_ffmpeg", "--collect-all", "moderngl", "--collect-all", "glcontext"]
for n in sorted(nomes - locais):
    cmd += ["--hidden-import", n]
for n in sorted(locais):            # o código fica como arquivo em data/source
    cmd += ["--exclude-module", n]
codigo = subprocess.call([*cmd, str(RAIZ / "Nyvora.py")], cwd=RAIZ)
if codigo:
    sys.exit(codigo)
interno = RAIZ / "dist" / "Nyvora" / "_internal"
for n in ("moderngl", "glcontext"):
    if not any((interno / n).glob("*.pyd" if sys.platform == "win32" else "*.so")):
        sys.exit(f"ERRO: {n} não entrou no pacote ({interno / n})")
print("OK:", interno.parent)
