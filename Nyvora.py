# Nyvora Hub 1.0 - Feito por DhaaankMK
import io, json, math, os, socket, struct, sys, time
os.environ.setdefault("QT_QUICK_BACKEND", "software")
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--disable-gpu --disable-gpu-compositing --log-level=3")
os.environ.setdefault("QT_LOGGING_RULES", "qt.webenginecontext.debug=false")
from pathlib import Path

# Bootstrap: este é o único executável
RAIZ = Path(__file__).resolve().parent
CONGELADO = getattr(sys, "frozen", False)    # True dentro do Nyvora.exe

def avisar_erro(texto):                      # nunca lê o teclado (o .exe não tem console)
    print(texto)
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, str(texto)[-1500:], "Nyvora", 0x40010)

def travar_instancia():
    """Devolve a trava, ou None se o Nyvora já está aberto."""
    if sys.platform == "win32":
        import ctypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateMutexW.restype = ctypes.c_void_p
        h = k.CreateMutexW(None, False, "Local\\NyvoraHub")
        if ctypes.get_last_error() == 183:   # já existe
            return None
        return lambda: k.CloseHandle(ctypes.c_void_p(h))
    import fcntl, tempfile
    arq = open(Path(tempfile.gettempdir()) / "nyvora.lock", "w")
    try:
        fcntl.flock(arq, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return arq.close

if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    if sys.stdout is None or sys.stderr is None:          # --noconsole: tudo vai para o log
        (RAIZ / "data" / "logs").mkdir(parents=True, exist_ok=True)
        sys.stdout = sys.stderr = open(RAIZ / "data" / "logs" / "nyvora.log", "w", encoding="utf-8", buffering=1)
    import importlib.util, subprocess
    if not CONGELADO and sys.platform == "win32" and sys.version_info >= (3, 14):
        if not os.environ.get("NYVORA_PY313") and subprocess.call(["py", "-3.13", "-c", "pass"]) == 0:
            os.environ["NYVORA_PY313"] = "1"              # relança no máximo uma vez
            sys.exit(subprocess.call(["py", "-3.13", str(Path(__file__).resolve())]))
        avisar_erro("Instale o Python 3.13 (64 bits) e abra o Nyvora de novo.")
        sys.exit(1)
    liberar = travar_instancia()                          # antes de instalar ou atualizar
    if liberar is None:
        print("O Nyvora já está aberto.")
        sys.exit(0)
    sys.path.insert(0, str(RAIZ / "data" / "source"))
    if not CONGELADO:                                     # no .exe, sys.executable é o próprio Nyvora
        if any(importlib.util.find_spec(m) is None for m in ("pygame", "moderngl", "numpy", "cv2", "PySide6", "psutil", "imageio_ffmpeg")):
            print("Primeira execução: baixando dependências...")
            if subprocess.call([sys.executable, "-m", "pip", "install", "-r", str(RAIZ / "requirements.txt")]):
                avisar_erro("Não consegui instalar as dependências. Confira a internet.")
                sys.exit(1)
        import atualizar
        if not os.environ.get("NYVORA_ATUALIZADO") and atualizar.aplicar():
            os.environ["NYVORA_ATUALIZADO"] = "1"
            liberar()
            sys.exit(subprocess.call([sys.executable, str(Path(__file__).resolve())]))
import threading
import numpy as np, pygame, moderngl, cv2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "source"))
from navegador import Navegador, QApplication
import contexto
from menu import Menu
from apps import APPS
from dock import Dock, ITENS
import servicos, plugins, temas, lentes, atualizar, telas as layout
import faulthandler
import random
import ambientes_som
from extras import Extras
from sistema_apps import Ajustes, Relogio, Agenda
APPS.update(ajustes=Ajustes, relogio=Relogio, agenda=Agenda)

DATA = Path(__file__).resolve().parent / "data"
CONFIG = DATA / "saves" / "config.json"
cfg = {**lentes.PADRAO, "primeiro_boot": True, "musica": 0.6, "efeitos": 0.8, "tema": "Espaço", "steamvr": False,
       "faixa": "", "exes": {}, "pastas": {}, "qualidade": 4096}
try:
    cfg.update(json.loads(CONFIG.read_text("utf-8")))
except Exception:
    pass
cfg["faixa"] = cfg["faixa"].replace("soundtrack_", "faixa_")    # config da 0.5

def salvar():
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=2), "utf-8")

# ---------- áudio ----------
faixa_atual, sons = None, {}

def musica(n, loop=-1):
    global faixa_atual
    pasta = DATA / "SFX" / "soundtrack"
    escolhida, extra = "", None
    if n in (1, 2):                              # abertura e easter egg não mudam
        p, chave = pasta / f"faixa_{n}.mp3", n
    else:
        escolhida = cfg.get("faixa", "")
        cena = {**temas.TEMAS, **plugins.fundos}.get(cfg["tema"], temas.TEMAS["Espaço"])[0]
        if escolhida == "aleatoria":
            if str(faixa_atual).startswith("rnd") and pygame.mixer.music.get_busy():
                return
            opcoes = [q for q in sorted(pasta.glob("faixa_*.mp3")) if f"rnd {q.name}" != faixa_atual]
            p = random.choice(opcoes)
            chave, loop = f"rnd {p.name}", 0
        elif escolhida and (pasta / escolhida).is_file():
            p, chave = pasta / escolhida, escolhida
        elif cena in (0, 5):                     # Faixa 4: padrão dos ambientes no espaço
            p, chave = pasta / "faixa_4.mp3", 4
        else:
            p, chave = ambientes_som.arquivo(cena), f"ambiente {cena}"
        if chave == 4:
            extra = plugins.sons.get("faixa_4")
    if chave != faixa_atual and p.exists():
        pygame.mixer.music.load(*((io.BytesIO(extra), "mp3") if extra else (p,)))
        pygame.mixer.music.set_volume(cfg["musica"])
        pygame.mixer.music.play(loop, fade_ms=800)
        faixa_atual = chave

def sfx(nome):
    if nome not in sons:
        extra = plugins.sons.get(nome)
        sons[nome] = pygame.mixer.Sound(io.BytesIO(extra) if extra else DATA / "SFX" / "UI" / f"{nome}.mp3")
    sons[nome].set_volume(cfg["efeitos"])
    sons[nome].play()

# ---------- celular (UVR1) ----------
class Celular:
    def __init__(self):
        self.bateria = None
        self.abrir()
        self.visto, self.ligado, self.angulos = 0, False, (0, 0, 0)
        self.zero, self.contador = None, None

    def abrir(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            self.s.bind(("0.0.0.0", 4242))
        except OSError:
            print("Porta 4242 ocupada (jogo com o mod aberto?)")
        self.s.setblocking(False)

    def ler(self):
        for _ in range(100):
            try:
                d, de = self.s.recvfrom(2048)
            except OSError:
                break
            if len(d) < 60 or d[:4] != b"UVR1" or d[4] != 1:
                continue
            tipo = d[5]
            if tipo == 4:                       # busca do app
                nome = socket.gethostname().encode()[:40]
                corpo = struct.pack("<HHBB", 4242, 4243, 1, len(nome)) + nome
                h = bytearray(d[:60])
                h[5] = 5
                h[6:8] = struct.pack("<H", len(corpo))
                self.s.sendto(bytes(h) + corpo, de)
            elif tipo == 1 and len(d) >= 100:
                x, y, z, w = struct.unpack_from("<4f", d, 60)
                cont = struct.unpack_from("<H", d, 92)[0]
                if cont != self.contador:
                    self.zero, self.contador = None, cont
                self.angulos = self.converter(x, y, z, w, d[25] & 1)
                self.visto = time.time()
            elif tipo == 6 and len(d) > 60 and d[60] <= 100:   # bateria do celular
                self.bateria = d[60]
            elif tipo == 3 and len(d) > 60 and d[60] == 1:
                self.zero = None
        agora = time.time() - self.visto < 2
        if agora != self.ligado:
            self.ligado = agora
            sfx("Mobile_phone_connected" if agora else "Mobile_phone_disconnected")

    def converter(self, x, y, z, w, invertido):
        R = np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)],
                      [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)],
                      [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])
        frente = -R[:, 2]
        cima = -R[:, 0] if invertido else R[:, 0]
        direita = np.cross(frente, cima)
        yaw = math.atan2(frente[0], frente[1])
        if self.zero is None:
            self.zero = yaw
        return (yaw - self.zero, math.asin(max(-1, min(1, frente[2]))),
                math.atan2(-direita[2], cima[2]))

# ---------- 3D ----------
VS3D = """#version 330
uniform mat4 mvp; in vec3 pos; in vec2 uv; out vec2 t; out vec3 n;
void main(){ gl_Position = mvp*vec4(pos,1); gl_PointSize = 1.0+uv.x*2.0; t=uv; n=pos; }"""
FS3D = """#version 330
uniform int modo; uniform float alfa, canto; uniform vec3 cor; uniform sampler2D tex; in vec2 t; in vec3 n; out vec4 c;
void main(){
 if(modo==0) c = vec4(vec3(.5+.5*t.y),1);
 else if(modo==1){ float l=max(dot(normalize(n),normalize(vec3(-.6,.5,.6))),0.0);
   float f=.85+.15*sin(n.y*14.0+sin(n.x*6.0)*2.0); c=vec4(cor*f*(.12+l),1); }
 else { c = texture(tex,t); c.a*=alfa; vec2 q=max(abs(t-.5)*vec2(1280,800)-vec2(640,400)+canto,0.0);
   if(canto>0.0 && length(q)>canto) discard; } }"""
VS2D = """#version 330
in vec2 pos; out vec2 t; void main(){ t=pos*.5+.5; gl_Position=vec4(pos,0,1); }"""
FS2D = """#version 330
uniform sampler2D tex; uniform float tam, curva, desloc, asp; uniform bool plano;
in vec2 t; out vec4 c;
void main(){
 if(plano){ c=texture(tex,t); return; }
 vec2 p=(t*2.0-1.0-vec2(desloc,0))/tam;
 vec2 q=p*vec2(asp,1); p*=(1.0+curva*dot(q,q))/(1.0+curva);
 vec2 d=max(abs(p)-.85,0.0);
 c = length(d)>.15 ? vec4(0,0,0,1) : texture(tex,p*.5+.5); }"""

def rot(eixo, a):
    m, c, s = np.eye(4), math.cos(a), math.sin(a)
    i, j = [(1, 2), (2, 0), (0, 1)][eixo]
    m[i, i] = m[j, j] = c
    m[i, j], m[j, i] = -s, s
    return m

def mover(x, y, z, esc=1.0):
    m = np.diag([esc, esc, esc, 1.0])
    m[:3, 3] = x, y, z
    return m

def esfera(n=32):
    def p(i, j):
        a, b = math.pi*i/n, 2*math.pi*j/n
        return (math.sin(a)*math.cos(b), math.cos(a), math.sin(a)*math.sin(b), 0, 0)
    return [p(*v) for i in range(n) for j in range(n)
            for v in ((i, j), (i+1, j), (i+1, j+1), (i, j), (i+1, j+1), (i, j+1))]

def no_topo(sim):
    if sys.platform == "win32":
        import ctypes
        janela = ctypes.c_void_p(pygame.display.get_wm_info()["window"])
        ctypes.windll.user32.SetWindowPos(janela, ctypes.c_void_p(-1 if sim else -2), 0, 0, 0, 0, 0x13)

def checar_atualizacao():
    try:
        r = atualizar.atualizar()
        if r.startswith("Atualização"):
            servicos.avisar(r)
    except Exception as e:
        print("Atualização:", e)

def main():
    global faixa_atual
    calado = False
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except AttributeError:
            ctypes.windll.user32.SetProcessDPIAware()
    app = QApplication.instance() or QApplication(sys.argv)
    pygame.mixer.pre_init(44100, -16, 2, 512)
    pygame.init()
    plugins.carregar()
    servicos.cfg, servicos.salvar_cfg = cfg, salvar
    pygame.display.set_caption("Nyvora")
    pygame.display.set_icon(pygame.image.load(DATA / "img" / "Nyvi" / "Nyvi_216.png"))
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, 3)
    pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE)
    W, H = pygame.display.get_desktop_sizes()[0]
    pygame.display.set_mode((W, H), pygame.OPENGL | pygame.DOUBLEBUF | pygame.NOFRAME)
    no_topo(True)
    threading.Thread(target=checar_atualizacao, daemon=True).start()
    pygame.mouse.set_visible(False)
    pygame.event.set_grab(True)
    gl = moderngl.create_context()
    restaurar = contexto.guardar()
    p3 = gl.program(vertex_shader=VS3D, fragment_shader=FS3D)
    p2 = gl.program(vertex_shader=VS2D, fragment_shader=lentes.SHADER)
    quad = gl.simple_vertex_array(p2, gl.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4")), "pos")
    relogio = pygame.time.Clock()

    # boot splash: obrigatório, sem pular (só fechar a janela encerra)
    video = cv2.VideoCapture(str(DATA / "boot_splash.mp4"))
    fps = video.get(cv2.CAP_PROP_FPS) or 30
    som = DATA / "boot_splash.ogg"
    if som.exists():
        pygame.mixer.Sound(som).play()
    inicio, lidos, tv = time.time(), 0, None
    fim = False
    while not fim:
        if pygame.event.get(pygame.QUIT):
            return
        pygame.event.clear()
        alvo = int((time.time() - inicio)*fps) + 1
        quadro = None
        while lidos < alvo:
            ok, quadro = video.read()
            lidos += 1
            if not ok:
                fim = True
                break
        if quadro is not None:
            h, w = quadro.shape[:2]
            tv = tv or gl.texture((w, h), 3)
            tv.write(cv2.cvtColor(quadro[::-1], cv2.COLOR_BGR2RGB).tobytes())
        if tv:
            gl.screen.use()
            gl.clear()
            vh = min(H, W*9//16)
            gl.viewport = ((W - vh*16//9)//2, (H - vh)//2, vh*16//9, vh)
            tv.use()
            p2["plano"] = True
            quad.render(moderngl.TRIANGLE_STRIP)
            pygame.display.flip()
        relogio.tick(60)

    def malha(v):
        return gl.simple_vertex_array(p3, gl.buffer(np.array(v, "f4")), "pos", "uv")

    a, b = 1.1, 1.1*Menu.H/Menu.W
    a_, b_ = a, b
    painel = malha([(-a, -b, 0, 0, 0), (a, -b, 0, 1, 0), (-a, b, 0, 0, 1), (a, b, 0, 1, 1)])
    meia = (W//2, H)
    olho = gl.framebuffer(gl.texture(meia, 4), gl.depth_renderbuffer(meia))
    def ao_abrir_jogo():
        global faixa_atual
        sfx("Game_Starting")
        pygame.mixer.music.fadeout(1500)
        faixa_atual = None
        pygame.event.set_grab(False)
        no_topo(False)
        cel.s.close()                  # libera a 4242 para o mod
        cel.visto, cel.ligado = 0, False
        porta_livre_ate[0] = time.time() + 15
        pygame.display.iconify()

    porta_livre_ate = [0]
    menu, cel = Menu(cfg, salvar, musica, sfx, ao_abrir_jogo), Celular()
    servicos.tocar_musica = lambda: musica(4 if menu.tela == "inicio" else 3)
    tmenu = gl.texture((menu.W, menu.H), 4)
    asp = meia[0]/meia[1]
    f = 1/math.tan(math.radians(90)/2)
    proj = np.array([[f/asp, 0, 0, 0], [0, f, 0, 0], [0, 0, -1.001, -.2], [0, 0, -1, 0]])

    pt = gl.program(vertex_shader=temas.VS, fragment_shader=temas.FS)
    ceu = gl.vertex_array(
        pt, [(gl.buffer(np.array(esfera(48), "f4")), "3f 8x", "pos")])
    todos = lambda: {**temas.TEMAS, **plugins.fundos}

    def carregando(parte):
        pygame.event.pump()
        aviso = pygame.Surface((640, 800), pygame.SRCALPHA)
        fonte = pygame.font.SysFont("segoeui", 30, bold=True)
        txt = fonte.render("Preparando o cenário...", True, (255, 255, 255))
        aviso.blit(txt, txt.get_rect(center=(320, 370)))
        pygame.draw.rect(aviso, (60, 26, 92), (170, 420, 300, 16), border_radius=8)
        pygame.draw.rect(aviso, (200, 85, 255), (170, 420, max(16, int(300*parte)), 16), border_radius=8)
        t = gl.texture(aviso.get_size(), 4, pygame.image.tobytes(aviso, "RGBA", True))
        gl.screen.use()
        gl.clear(.02, 0, .05)
        t.use()
        p2["plano"] = True
        for x in (0, W//2):
            gl.viewport = (x, 0, W//2, H)
            quad.render(moderngl.TRIANGLE_STRIP)
        pygame.display.flip()
        t.release()

    ambiente = temas.Ambiente(gl, np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4"), cfg["qualidade"])
    atual = anterior = todos().get(cfg["tema"], temas.TEMAS["Espaço"])
    ambiente.textura(atual, carregando)
    mudou = 0.0
    if cfg["primeiro_boot"]:
        musica(1, 0)
        cfg["primeiro_boot"] = False
        salvar()
    else:
        musica(4)
    sfx("Starting")
    if cfg["steamvr"]:
        servicos.iniciar_steamvr()
    extra = Extras(gl, rot, mover)
    (DATA / "logs").mkdir(parents=True, exist_ok=True)
    travas = open(DATA / "logs" / "travadas.txt", "w", encoding="utf-8")
    cursor, olhar, digitado = [640, 440], [0.0, 0.0], ""
    webs, texturas = {}, {}                  # telas: 0 esquerda, 1 menu, 2 direita
    tela, seguir, quadros, apertado = 1, None, 0, False
    ponto = pygame.Surface((24, 24), pygame.SRCALPHA)
    pygame.draw.circle(ponto, (255, 255, 255), (12, 12), 11)
    pygame.draw.circle(ponto, (200, 85, 255), (12, 12), 11, 3)
    tponto = gl.texture((24, 24), 4, pygame.image.tobytes(ponto, "RGBA", True))
    pygame.key.start_text_input()
    ancora = [0.0, 0.0]                      # para onde o F8 trouxe as telas

    dock, tdock = Dock(), gl.texture((Dock.W, Dock.H), 4)
    no_dock, dx, dang, nasceu = False, 640.0, 0.0, {}

    def abrir_app(chave):
        nonlocal tela, seguir
        if chave == "defesa":
            extra.defesa()
            return
        if chave in ("inicio", "apps", "loja"):
            if 1 in webs:
                fechar_tela(1)
            menu.aberto = True
            menu.ir(chave)
            tela = seguir = 1
            return
        for n, w in webs.items():
            if chave in APPS and type(w) is APPS[chave]:
                tela = seguir = n
                return
        i = next((n for n in (2, 0, 1) if n not in webs), tela)
        if i in webs:
            fechar_tela(i)
        abrir_tela(i, "https://www.youtube.com" if chave == "youtube" else "https://www.google.com", APPS.get(chave))
        tela = seguir = i

    guardados = []                           # telas fechadas são reaproveitadas, nunca destruídas

    def abrir_tela(i, url, app_=None):
        velho = next((w for w in guardados if type(w) is (app_ or Navegador)), None)
        if velho:
            guardados.remove(velho)
            webs[i] = velho
            if not app_:
                velho.ir(url)
        else:
            webs[i] = app_() if app_ else Navegador(url)
        nasceu[i] = time.time()
        restaurar()
        texturas[i] = gl.texture((Navegador.W, Navegador.H), 4)
        if not app_:
            pygame.mixer.music.pause()       # não disputar com o som do site

    def fechar_tela(i):
        w = webs.pop(i)
        if isinstance(w, Navegador):
            w.guardar()
        w.fechar_tela = False
        guardados.append(w)
        restaurar()
        texturas.pop(i).release()
        if not any(isinstance(w, Navegador) for w in webs.values()):
            pygame.mixer.music.unpause()

    def escolher_arquivo(tipo, jogo_id):
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QFileDialog
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)
        d = QFileDialog(None, "Escolha o .exe do jogo" if tipo == "exe" else "Escolha a pasta de mods")
        d.setOption(QFileDialog.DontUseNativeDialog)
        d.setWindowFlag(Qt.WindowStaysOnTopHint)
        d.resize(1000, 650)
        if tipo == "exe":
            d.setFileMode(QFileDialog.ExistingFile)
            if sys.platform == "win32":
                d.setNameFilter("Programas (*.exe *.lnk *.url)")
        else:
            d.setFileMode(QFileDialog.Directory)
        if d.exec() and d.selectedFiles():
            menu.definir_caminho(tipo, jogo_id, os.path.normpath(d.selectedFiles()[0]))
        restaurar()
        pygame.event.clear()
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)

    while True:
        faulthandler.dump_traceback_later(.6, file=travas)   # registra onde travou
        menu.montar()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                salvar()
                return
            if e.type == pygame.WINDOWFOCUSGAINED:
                pygame.event.set_grab(True)
                no_topo(True)
                if faixa_atual is None:
                    musica(4 if menu.tela == "inicio" else 3)
            olhando = ((cel.angulos[0] if cel.ligado else 0) + olhar[0], (cel.angulos[1] if cel.ligado else 0) + olhar[1])
            if not (e.type == pygame.MOUSEMOTION and e.buttons[2]) and extra.evento(e, olhando):
                continue
            web = None if no_dock else webs.get(tela)
            # barra de baixo <-> janelas: mouse para cima, rodinha ou F2
            if e.type == pygame.KEYDOWN and e.key == pygame.K_F2:
                no_dock, dx = not no_dock, max(0, min(1279, cursor[0]))
                cursor[1] = menu.H+20 if no_dock else menu.H/2
                continue
            if no_dock:
                if e.type == pygame.MOUSEMOTION and not e.buttons[2]:
                    dx = max(0, min(1279, dx + e.rel[0]*1.3))
                    cursor[1] = min(menu.H+40, cursor[1] + e.rel[1]*1.3)
                    if cursor[1] < menu.H-10:
                        no_dock, cursor[1] = False, menu.H-60
                    continue
                if e.type == pygame.MOUSEWHEEL and e.y > 0:
                    no_dock, cursor[1] = False, menu.H-60
                    continue
                if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    sfx("Click")
                    abrir_app(ITENS[dock.em(dx)][2])
                    no_dock, cursor[1] = False, 400
                    continue
            pos = (int(cursor[0]), int(cursor[1]))
            if e.type == pygame.MOUSEMOTION:
                if e.buttons[2]:                 # botão direito: olhar em volta
                    seguir = None
                    olhar[0] += e.rel[0]*.004
                    olhar[1] = max(-1.4, min(1.4, olhar[1] - e.rel[1]*.004))
                    continue
                cursor[0] += e.rel[0]*1.3
                cursor[1] += e.rel[1]*1.3
                if cursor[1] > menu.H+30:
                    no_dock, dx, cursor[1] = True, cursor[0], menu.H+20
                    continue
                cursor[1] = max(0, cursor[1])
                lado = 1 if cursor[0] >= menu.W else -1 if cursor[0] < 0 else 0
                viz = tela + lado
                if lado and (viz == 1 or viz in webs):
                    tela, seguir = viz, viz
                    cursor[0] -= lado*menu.W
                cursor[0] = max(0, min(menu.W-1, cursor[0]))
                if tela in webs:
                    webs[tela].mouse("mover", (int(cursor[0]), int(min(cursor[1], menu.H-1))), apertado)
            elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP) and e.button == 1:
                apertado = e.type == pygame.MOUSEBUTTONDOWN
                if web:
                    web.mouse("apertar" if apertado else "soltar", pos, apertado)
                elif apertado:
                    for i, b in enumerate(menu.botoes):
                        if b[0].collidepoint(cursor):
                            menu.clicar(i)
                            break
            elif e.type == pygame.MOUSEWHEEL and web:
                web.roda(pos, e.y)
            elif e.type == pygame.TEXTINPUT:
                if web:
                    web.enviar(0, e.text)
                else:
                    menu.buscar(e.text)
                    digitado = (digitado + e.text.lower())[-4:]
                    if digitado == "nyvi":       # easter egg
                        musica(2)
            elif e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_F1, pygame.K_F3):
                    i = 0 if e.key == pygame.K_F1 else 2
                    if i in webs:
                        fechar_tela(i)
                        tela = seguir = 1
                    else:
                        abrir_tela(i, "https://www.google.com")
                        tela = seguir = i
                elif e.mod & pygame.KMOD_CTRL and e.mod & pygame.KMOD_ALT:
                    teclas = {pygame.K_LEFT: "esquerda", pygame.K_RIGHT: "direita", pygame.K_UP: "subir", pygame.K_DOWN: "descer",
                              pygame.K_EQUALS: "maior", pygame.K_KP_PLUS: "maior", pygame.K_MINUS: "menor", pygame.K_KP_MINUS: "menor",
                              pygame.K_PAGEUP: "longe", pygame.K_PAGEDOWN: "perto"}
                    if e.key in teclas:
                        layout.mudar(cfg, tela, *layout.ACOES[teclas[e.key]])
                    elif e.key == pygame.K_d:
                        layout.soltar(cfg, tela, ancora)
                    elif e.key in (pygame.K_0, pygame.K_KP0):
                        layout.reiniciar(cfg)
                    salvar()
                elif e.key == pygame.K_F8:           # traz as telas para o olhar atual
                    y, p = (cel.angulos[0], cel.angulos[1]) if cel.ligado else (0, 0)
                    ancora[:], seguir = (y + olhar[0], max(-1.0, min(1.0, p + olhar[1]))), None
                    tela = 1
                elif e.key == pygame.K_F5:
                    olhar[:] = 0.0, 0.0
                    cel.zero, seguir = None, None
                    ancora[:] = 0.0, 0.0
                    tela = 1
                elif e.key == pygame.K_F7:
                    cfg.update(lentes.PADRAO, grade=False)
                    salvar()
                elif web:
                    web.tecla(e)
                elif menu.tela == "dino" and e.key in (pygame.K_SPACE, pygame.K_UP):
                    menu.dino.pular()
                elif e.key == pygame.K_BACKSPACE:
                    menu.apagar()
                elif e.key == pygame.K_SPACE and menu.tela == "loja":
                    pass                         # o espaço é texto da busca
                elif not menu.botoes:
                    pass                         # Início fechado
                elif e.key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_TAB, pygame.K_LEFT, pygame.K_UP):
                    passo = -1 if e.key in (pygame.K_LEFT, pygame.K_UP) else 1
                    menu.sel = (menu.sel + passo) % len(menu.botoes)
                    cursor[:] = menu.botoes[menu.sel][0].center
                    sfx("Click_2")
                elif e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    menu.clicar(menu.sel % len(menu.botoes))
                elif e.key == pygame.K_ESCAPE:
                    if menu.tela != "inicio":
                        menu.ir("loja" if menu.tela == "jogo" else "inicio")
                    else:
                        menu.fechar()
                menu.montar()
        if menu.pedir_arquivo:
            pedido, menu.pedir_arquivo = menu.pedir_arquivo, None
            escolher_arquivo(*pedido)
        if menu.abrir_web:                       # usa um navegador já aberto, senão uma tela livre
            i = next((n for n, w in webs.items() if isinstance(w, Navegador)), None)
            if i is not None:
                webs[i].nova(menu.abrir_web)
            else:
                i = next((n for n in (2, 0, 1) if n not in webs), 2)
                if i in webs:
                    fechar_tela(i)
                abrir_tela(i, menu.abrir_web)
            menu.abrir_web, tela, seguir = None, i, i
        for i in [i for i, w in webs.items() if w.fechar_tela]:
            fechar_tela(i)
            tela = seguir = 1
        for w in webs.values():
            if getattr(w, "abriu_fora", False):
                w.abriu_fora = False
                pygame.event.set_grab(False)
                no_topo(False)
                pygame.display.iconify()
        servicos.tick(sfx)
        if cel.s.fileno() < 0 and pygame.key.get_focused() and time.time() > porta_livre_ate[0]:
            cel.abrir()                  # voltou ao Hub
        if menu.pedir:
            abrir_app(menu.pedir)
            menu.pedir = None
        for w in list(webs.values()):
            u = getattr(w, "abrir_url", None)
            if u:
                w.abrir_url, menu.abrir_web = None, u
        for i, w in list(webs.items()):
            if getattr(w, "pedir_cinema", False):
                w.pedir_cinema, extra.tela = False, i
                extra.cinema(w)
                t_ = layout.tela(cfg, i)     # a tela do cinema nasce onde o olhar vai parar
                extra.yaw = (t_["solta"] or ancora)[0] + t_["ang"]
                tela = seguir = i
        for i, w in list(webs.items()):
            if getattr(w, "video_360", None):
                t_ = layout.tela(cfg, i)
                extra.video(w.video_360, (t_["solta"] or ancora)[0] + t_["ang"])
                w.video_360, tela, seguir = None, i, i
        if extra.modo == "cinema" and extra.tela not in webs:
            extra.modo = None
        if extra.modo:
            extra.atualizar(((cel.angulos[0] if cel.ligado else 0) + olhar[0], (cel.angulos[1] if cel.ligado else 0) + olhar[1]))
        app.processEvents()
        restaurar()
        quadros += 1
        for i, w in webs.items():                # tela em uso a 30 fps, as outras a 5
            if quadros % (2 if i == tela else 12) == 0 or time.time()-nasceu[i] < .1:
                img = w.imagem()
                restaurar()
                texturas[i].write(img)
        if seguir is not None and not cel.ligado:
            s_ = layout.tela(cfg, seguir)
            olhar[0] += ((s_["solta"] or ancora)[0] + s_["ang"] - olhar[0])*.12
        if faixa_atual == 1 and not pygame.mixer.music.get_busy():
            musica(4)
        if str(faixa_atual).startswith("rnd") and not extra.modo and not pygame.mixer.music.get_busy() \
                and pygame.key.get_focused():
            musica(3)                            # aleatória: sorteia a próxima
        if extra.modo in ("cinema", "video"):
            if faixa_atual is not None:          # o vídeo tem o próprio som
                pygame.mixer.music.stop()
                faixa_atual, calado = None, True
        elif calado:
            calado = False
            musica(3)
        cel.ler()
        menu.desenhar((int(cursor[0]), int(cursor[1])) if tela == 1 and not no_dock else (-99, -99), cel.ligado)
        dock.desenhar(dx if no_dock else None, cel.ligado, cel.bateria)
        tdock.write(pygame.image.tobytes(dock.s, "RGBA", True))
        dang += ((0 if layout.tela(cfg, tela)["solta"] else layout.tela(cfg, tela)["ang"]) - dang)*.12
        tmenu.write(pygame.image.tobytes(menu.s, "RGBA", True))

        yaw, pitch, roll = cel.angulos if cel.ligado else (0, 0, 0)
        cabeca = rot(2, roll) @ rot(0, -(pitch + olhar[1])) @ rot(1, yaw + olhar[0])
        novo = todos().get(cfg["tema"], temas.TEMAS["Espaço"])
        if novo != atual:
            ambiente.textura(novo, carregando)
            anterior, atual, mudou = atual, novo, time.time()
            if faixa_atual not in (None, 1, 2) and not extra.modo:
                musica(3)
        mistura = min(1.0, (time.time()-mudou)/1.5)      # transição suave
        f = 1/math.tan(math.radians(cfg["fov"])/2)
        proj[0, 0], proj[1, 1] = f/asp, f
        for lado in (-1, 1):
            vp = proj @ mover(-lado*.032*cfg["profundidade"], 0, 0) @ cabeca
            olho.use()
            gl.clear(.012, 0, .03)
            gl.enable(moderngl.DEPTH_TEST | moderngl.PROGRAM_POINT_SIZE)

            def desenha(vao, modelo, modo, prim=moderngl.TRIANGLES):
                p3["mvp"].write((vp @ modelo).T.astype("f4").tobytes())
                p3["modo"] = modo
                p3["alfa"], p3["canto"] = 1.0, 0.0
                vao.render(prim)

            gl.disable(moderngl.DEPTH_TEST)
            ambiente.textura(atual).use(0)
            ambiente.textura(anterior).use(1)
            pt["mvp"].write((vp @ np.eye(4)).T.astype("f4").tobytes())
            giro = lambda cena: .012*math.sin(time.time()*.02) if cena == 0 else 0.0   # céu vivo no espaço
            for nome_u, valor in (("atual", 0), ("antes", 1), ("tempo", time.time() % 1000), ("mistura", mistura),
                                  ("giroA", giro(atual[0])), ("giroB", giro(anterior[0])), ("cenaA", atual[0])):
                if nome_u in pt:
                    pt[nome_u].value = valor
            ceu.render()
            # o menu fica parado no mundo, sempre no mesmo lugar à frente
            gl.disable(moderngl.DEPTH_TEST)
            gl.enable(moderngl.BLEND)
            telas = {**({1: tmenu} if menu.aberto else {}), **texturas}
            dist = cfg.get("distancia", layout.DIST)
            def mundo(i):                        # matriz da tela i no mundo
                t_ = layout.tela(cfg, i)
                ay, ap = t_["solta"] or ancora
                return rot(1, -ay) @ rot(0, ap) @ rot(1, -t_["ang"]) @ mover(0, t_["alt"], -dist) @ np.diag([t_["esc"], t_["esc"], 1, 1])
            if extra.modo:
                extra.vp, extra.olho = vp, 0 if lado < 0 else 1
                extra.desenhar(desenha, painel, (yaw + olhar[0], pitch + olhar[1]), texturas)
                telas = {}
            for i, t in telas.items():
                k = min(1.0, (time.time()-nasceu.get(i, 0))/.3)
                k = 1-(1-k)**3                       # abre suave
                base = mundo(i)
                t.use()
                p3["mvp"].write((vp @ base @ np.diag([.85+.15*k]*2+[1, 1])).T.astype("f4").tobytes())
                p3["modo"], p3["alfa"], p3["canto"] = 2, k, 48.0 if i in webs else 0.0
                painel.render(moderngl.TRIANGLE_STRIP)
                if i == tela and not no_dock:
                    tponto.use()
                    desenha(painel, base @ mover((cursor[0]/menu.W-.5)*2*a_, (.5-cursor[1]/menu.H)*2*b_, .005)
                            @ np.diag([.015, .024, 1, 1]), 2, moderngl.TRIANGLE_STRIP)
            if not extra.modo and tela not in telas and not no_dock:    # janela fechada: o ponteiro continua visível
                tponto.use()
                desenha(painel, mundo(tela) @ mover((cursor[0]/menu.W-.5)*2*a_, (.5-min(cursor[1], menu.H)/menu.H)*2*b_, .005)
                        @ np.diag([.015, .024, 1, 1]), 2, moderngl.TRIANGLE_STRIP)
            base = rot(1, -ancora[0]) @ rot(0, ancora[1]) @ rot(1, -dang) @ mover(0, -.87, -1.55) @ rot(0, -.45)
            tdock.use()
            if not extra.modo:
                desenha(painel, base @ np.diag([.75, .17, 1, 1]), 2, moderngl.TRIANGLE_STRIP)
            if no_dock:
                tponto.use()
                desenha(painel, base @ mover((dx/1280-.5)*1.65, -.02, .005) @ np.diag([.015, .024, 1, 1]), 2, moderngl.TRIANGLE_STRIP)
            gl.disable(moderngl.BLEND)

            gl.screen.use()
            gl.viewport = (0 if lado < 0 else W//2, 0, W//2, H)
            olho.color_attachments[0].use()
            p2["plano"] = False
            p2["tam"], p2["asp"] = cfg["tamanho"], asp
            for chave in ("largura", "altura", "vertical", "curva", "curva2", "borda", "cromatica", "forma"):
                p2[chave].value = cfg[chave]
            p2["grade"].value = bool(cfg.get("grade"))
            p2["desloc"] = lado*cfg["afastar"]*.008
            quad.render(moderngl.TRIANGLE_STRIP)
        pygame.display.flip()
        relogio.tick(60)

if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, SystemExit):
        pass                                 # fechado pelo usuário
    except Exception:
        import traceback
        erro = traceback.format_exc()
        print(erro)
        (DATA / "logs").mkdir(parents=True, exist_ok=True)
        (DATA / "logs" / "erro.txt").write_text(erro, "utf-8")
        avisar_erro("O Nyvora fechou com erro. Detalhes em data/logs/erro.txt\n\n" + erro)
        os._exit(1)
    pygame.quit()
    sys.stdout.flush()
    os._exit(0)      # evita travar ao desmontar o motor do navegador
