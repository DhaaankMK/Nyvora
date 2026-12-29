# Navegador embutido do Nyvora - Feito por DhaaankMK
import html, json
from pathlib import Path
import pygame
from shiboken6 import isValid
from PySide6.QtCore import Qt, QUrl, QPoint, QPointF, QEvent
from PySide6.QtGui import QImage, QMouseEvent, QWheelEvent, QKeyEvent
from PySide6.QtWidgets import *
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings

SAVES = Path(__file__).resolve().parents[1] / "saves"
INICIO = "https://www.google.com"
TECLAS = {pygame.K_BACKSPACE: Qt.Key_Backspace, pygame.K_RETURN: Qt.Key_Return, pygame.K_TAB: Qt.Key_Tab,
          pygame.K_ESCAPE: Qt.Key_Escape, pygame.K_DELETE: Qt.Key_Delete, pygame.K_LEFT: Qt.Key_Left,
          pygame.K_RIGHT: Qt.Key_Right, pygame.K_UP: Qt.Key_Up, pygame.K_DOWN: Qt.Key_Down,
          pygame.K_HOME: Qt.Key_Home, pygame.K_END: Qt.Key_End,
          pygame.K_PAGEUP: Qt.Key_PageUp, pygame.K_PAGEDOWN: Qt.Key_PageDown}
_perfil, _dados = None, None

def vivo(w):
    return w is not None and isValid(w)

def apertado_ou_soltando(tipo, apertado):
    return tipo == "soltar" or apertado

def dados():
    global _dados
    if _dados is None:
        try:
            _dados = json.loads((SAVES / "navegador.json").read_text("utf-8"))
        except Exception:
            _dados = {"favoritos": [], "historico": []}
    return _dados

def gravar():
    SAVES.mkdir(parents=True, exist_ok=True)
    (SAVES / "navegador.json").write_text(json.dumps(dados()), "utf-8")

def baixar(d):
    d.setDownloadDirectory(str(Path.home() / "Downloads"))
    d.accept()

def perfil():          # logins e cookies ficam salvos no PC
    global _perfil
    if _perfil is None:
        _perfil = QWebEngineProfile("nyvora")
        _perfil.setPersistentStoragePath(str(SAVES / "navegador"))
        _perfil.setCachePath(str(SAVES.parent / "cache" / "web"))
        _perfil.downloadRequested.connect(baixar)
    return _perfil

class Pagina(QWebEnginePage):
    def __init__(self, nav, view):
        super().__init__(perfil(), view)
        self.nav = nav
        self.settings().setAttribute(QWebEngineSettings.FullScreenSupportEnabled, True)
        self.fullScreenRequested.connect(lambda r: (r.accept(), nav.barras(not r.toggleOn())))

    def createWindow(self, tipo):      # pop-ups viram abas
        return self.nav.nova("about:blank").page()

class Navegador(QWidget):
    W, H = 1280, 800

    def __init__(self, url=INICIO):
        super().__init__()
        self.setAttribute(Qt.WA_DontShowOnScreen)
        self.setFixedSize(self.W, self.H)
        self.setStyleSheet("QWidget{background:#090014;color:white;font-size:18px}"
            "QPushButton,QLineEdit{background:#260e3c;border-radius:8px;padding:8px 12px}"
            "QTabBar::tab{padding:8px;width:170px}QTabBar::tab:selected{background:#5a1e82}")
        self.fechar_tela, self.foco = False, None
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)
        self.abas = QTabBar(tabsClosable=True, expanding=False, elideMode=Qt.ElideRight)
        self.barra = QWidget()
        h = QHBoxLayout(self.barra)
        h.setContentsMargins(4, 2, 4, 2)
        self.url = QLineEdit(placeholderText="Pesquise ou digite um endereço")
        for t, f in (("←", lambda: self.atual().back()), ("→", lambda: self.atual().forward()),
                     ("⟳", lambda: self.atual().reload()), ("Início", lambda: self.ir(INICIO)),
                     (None, None), ("+ Aba", lambda: self.nova(INICIO)), ("★", self.favoritar),
                     ("Cinema", lambda: setattr(self, "pedir_cinema", True)), ("Reabrir", self.reabrir),
                     ("Favoritos", lambda: self.lista("favoritos")), ("Histórico", lambda: self.lista("historico")),
                     ("YouTube", lambda: self.ir("https://www.youtube.com")),
                     ("A-", lambda: self.zoom(-.1)), ("A+", lambda: self.zoom(.1)),
                     ("✕", lambda: setattr(self, "fechar_tela", True))):
            if t is None:
                h.addWidget(self.url, 1)
                continue
            b = QPushButton(t)
            b.clicked.connect(lambda _=False, f=f: f())
            h.addWidget(b)
        self.fechadas, self.pedir_cinema = [], False
        self.pilha = QStackedWidget()
        for w in (self.abas, self.barra):
            v.addWidget(w)
        v.addWidget(self.pilha, 1)
        self.url.returnPressed.connect(lambda: self.ir(self.url.text()))
        self.abas.currentChanged.connect(self.trocar)
        self.abas.tabCloseRequested.connect(self.fechar)
        self.nova(url)
        self.show()

    def guardar(self):             # fecha sem destruir o motor, e sem deixar som tocando
        for i in range(self.pilha.count()-1, 0, -1):
            self.fechar(i)
        self.atual().load(QUrl("about:blank"))
        self.fechar_tela, self.foco, self.preso = False, None, None

    def atual(self):
        return self.pilha.currentWidget()

    def nova(self, url):
        view = QWebEngineView()
        view.setPage(Pagina(self, view))
        i = self.pilha.addWidget(view)
        self.abas.addTab("Nova aba")
        view.titleChanged.connect(lambda t, v=view: self.abas.setTabText(self.pilha.indexOf(v), t))
        view.urlChanged.connect(lambda u, v=view: v is self.atual() and self.url.setText(u.toString()))
        view.loadProgress.connect(lambda p, v=view: v is self.atual() and self.url.setStyleSheet(
            "" if p >= 100 else f"border-bottom:3px solid #c855ff;color:#ddb8ff"))
        view.loadFinished.connect(lambda ok, v=view: ok and self.registrar(v))
        self.abas.setCurrentIndex(i)
        self.pilha.setCurrentIndex(i)
        view.load(QUrl(url))
        return view

    def reabrir(self):
        if self.fechadas:
            self.nova(self.fechadas.pop())

    def trocar(self, i):
        if 0 <= i < self.pilha.count():
            self.pilha.setCurrentIndex(i)
            self.url.setText(self.atual().url().toString())

    def fechar(self, i):
        if self.pilha.count() == 1:
            self.ir(INICIO)
            return
        w = self.pilha.widget(i)
        self.fechadas.append(w.url().toString())
        self.pilha.removeWidget(w)
        self.abas.removeTab(i)
        w.deleteLater()
        self.foco = None
        self.trocar(self.abas.currentIndex())

    def ir(self, texto):
        t = texto.strip()
        if "://" not in t:
            if "." in t and " " not in t:
                t = "https://" + t
            else:
                t = "https://www.google.com/search?q=" + bytes(QUrl.toPercentEncoding(t)).decode()
        self.atual().load(QUrl(t))
        self.foco = self.atual().focusProxy()

    def registrar(self, v):
        u = v.url().toString()
        if u.startswith("http"):
            h = dados()["historico"]
            h.insert(0, [v.title(), u])
            del h[100:]
            gravar()

    def favoritar(self):
        item = [self.atual().title(), self.atual().url().toString()]
        f = dados()["favoritos"]
        f.remove(item) if item in f else f.insert(0, item)
        gravar()

    def lista(self, nome):
        itens = "".join(f'<p><a href="{html.escape(u)}">{html.escape(t or u)}</a></p>' for t, u in dados()[nome])
        self.atual().setHtml(f'<body style="background:#090014;color:#fff;font:22px sans-serif">'
                             f'<style>a{{color:#c855ff}}</style><h2>{nome.title()}</h2>{itens or "Vazio"}</body>')

    def zoom(self, d):
        self.atual().setZoomFactor(max(.5, min(3, self.atual().zoomFactor() + d)))

    def barras(self, visivel):
        self.abas.setVisible(visivel)
        self.barra.setVisible(visivel)

    # ----- entrada vinda do Hub -----
    def alvo(self, pos):
        w = self.childAt(QPoint(*pos)) or self
        p = w
        while p and not isinstance(p, QWebEngineView):
            p = p.parentWidget()
        return p.focusProxy() if p else w

    def mouse(self, tipo, pos, apertado=False):
        preso = getattr(self, "preso", None)     # arrastar e soltar vão a quem foi apertado
        w = preso if tipo != "apertar" and apertado_ou_soltando(tipo, apertado) and vivo(preso) else self.alvo(pos)
        if tipo == "apertar":
            self.preso = w
        local = QPointF(w.mapFrom(self, QPoint(*pos)))
        botao = Qt.NoButton if tipo == "mover" else Qt.LeftButton
        t = {"mover": QEvent.MouseMove, "apertar": QEvent.MouseButtonPress, "soltar": QEvent.MouseButtonRelease}[tipo]
        if tipo == "apertar":
            self.foco = w
            w.setFocus()
        QApplication.sendEvent(w, QMouseEvent(t, local, QPointF(*pos), botao,
                               Qt.LeftButton if apertado else Qt.NoButton, Qt.NoModifier))

    def roda(self, pos, dy):
        w = self.alvo(pos)
        QApplication.sendEvent(w, QWheelEvent(QPointF(w.mapFrom(self, QPoint(*pos))), QPointF(*pos),
            QPoint(), QPoint(0, dy*120), Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))

    def tecla(self, e):
        k = e.key
        if e.mod & pygame.KMOD_CTRL:
            acoes = {pygame.K_t: lambda: self.nova(INICIO), pygame.K_w: lambda: self.fechar(self.abas.currentIndex()),
                     pygame.K_r: lambda: self.atual().reload(), pygame.K_d: self.favoritar,
                     pygame.K_l: lambda: (setattr(self, "foco", self.url), self.url.selectAll())}
            if k in acoes:
                acoes[k]()
                return
            if pygame.K_a <= k <= pygame.K_z:
                self.enviar(Qt.Key_A + k - pygame.K_a, "", Qt.ControlModifier)
        elif k in TECLAS:
            self.enviar(TECLAS[k], "\r" if k == pygame.K_RETURN else "",
                        Qt.ShiftModifier if e.mod & pygame.KMOD_SHIFT else Qt.NoModifier)

    def enviar(self, tecla, texto, mod=Qt.NoModifier):
        w = self.foco if vivo(self.foco) else self.atual().focusProxy()
        for t in (QEvent.KeyPress, QEvent.KeyRelease):
            QApplication.sendEvent(w, QKeyEvent(t, tecla, mod, texto))

    def imagem(self):
        # desenha sempre em 1280x800 (a escala do Windows mudava o tamanho e quebrava a textura)
        img = QImage(1280, 800, QImage.Format_RGBA8888)
        img.fill(Qt.black)
        self.render(img)
        virada = img.mirrored(False, True)     # precisa continuar viva durante a cópia
        return bytes(virada.constBits())
