# Apps do sistema Nyvora - Feito por DhaaankMK
import ast, operator, os, shutil, sys, threading
from pathlib import Path
import psutil
from PySide6.QtCore import Qt, QEvent, QTimer, QFile, QDir
from PySide6.QtGui import QKeyEvent, QPixmap
from PySide6.QtWidgets import *
from navegador import Navegador, SAVES, TECLAS, vivo
import pygame

ESTILO = ("QWidget{background:#120422;color:white;font-size:24px}"
          "QPushButton{background:#321352;border-radius:16px;padding:12px}QPushButton:hover{background:#6b25a0}"
          "QLineEdit,QPlainTextEdit,QListWidget{background:#1c0a31;border-radius:14px;padding:8px}"
          "QListWidget::item{padding:9px}QListWidget::item:selected{background:#6b25a0}")

class Janela(QWidget):
    mouse, roda, alvo, imagem = Navegador.mouse, Navegador.roda, Navegador.alvo, Navegador.imagem

    def __init__(self, titulo):
        super().__init__()
        self.setAttribute(Qt.WA_DontShowOnScreen)
        self.setFixedSize(1280, 800)
        self.setStyleSheet(ESTILO)
        self.fechar_tela, self.foco, self.abriu_fora = False, None, False
        self.v = QVBoxLayout(self)
        topo = self.linha((titulo, None), ("✕", lambda: setattr(self, "fechar_tela", True)))
        topo.setStretch(0, 1)
        self.show()

    def linha(self, *itens):
        h = QHBoxLayout()
        for t, f in itens:
            w = QPushButton(t) if f else QLabel(t)
            if f:
                w.clicked.connect(lambda _=False, f=f: f())
            h.addWidget(w)
        self.v.addLayout(h)
        return h

    def enviar(self, tecla, texto, mod=Qt.NoModifier):
        for t in (QEvent.KeyPress, QEvent.KeyRelease):
            QApplication.sendEvent(self.foco if vivo(self.foco) else self, QKeyEvent(t, tecla, mod, texto))

    def tecla(self, e):
        if e.mod & pygame.KMOD_CTRL:
            if pygame.K_a <= e.key <= pygame.K_z:
                self.enviar(Qt.Key_A + e.key - pygame.K_a, "", Qt.ControlModifier)
        elif e.key in TECLAS:
            self.enviar(TECLAS[e.key], "\r" if e.key == pygame.K_RETURN else "")

class Arquivos(Janela):
    def __init__(self):
        super().__init__("Arquivos")
        self.pasta, self.copiado, self.ultimo, self.apagar = Path.home(), None, None, None
        atalhos = [("←", self.voltar), ("↑", lambda: self.abrir(self.pasta.parent)), ("Início", lambda: self.abrir(Path.home()))]
        atalhos += [(n, lambda n=n: self.abrir(Path.home() / n)) for n in ("Desktop", "Downloads", "Documents", "Pictures")]
        atalhos += [(d.absolutePath(), lambda d=d: self.abrir(Path(d.absolutePath()))) for d in QDir.drives()]
        self.linha(*atalhos)
        self.caminho = QLineEdit()
        self.caminho.returnPressed.connect(lambda: self.abrir(Path(self.caminho.text())))
        self.v.addWidget(self.caminho)
        self.voltar_para = []
        self.filtro = QLineEdit(placeholderText="Filtrar nesta pasta")
        self.filtro.textChanged.connect(self.filtrar)
        self.v.addWidget(self.filtro)
        self.previa = QLabel()
        self.previa.setAlignment(Qt.AlignCenter)
        self.previa.hide()
        self.v.addWidget(self.previa)
        self.lista = QListWidget()
        self.lista.itemClicked.connect(self.clicou)
        self.lista.itemActivated.connect(self.entrar)
        self.v.addWidget(self.lista, 1)
        self.nome = QLineEdit(placeholderText="Nome (para nova pasta ou renomear)")
        self.v.addWidget(self.nome)
        self.linha(("Abrir", lambda: self.entrar(self.lista.currentItem())), ("Nova pasta", self.nova),
                   ("Renomear", self.renomear), ("Copiar", self.copiar), ("Colar", self.colar),
                   ("Lixeira", self.excluir))
        self.status = QLabel("Clique de novo no item para abrir")
        self.v.addWidget(self.status)
        self.abrir(self.pasta)

    def abrir(self, p):
        try:
            itens = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        except OSError as e:
            self.status.setText(str(e))
            return
        if p != self.pasta:
            self.voltar_para.append(self.pasta)
            self.filtro.clear()
        self.previa.hide()
        self.pasta, self.ultimo, self.apagar = p, None, None
        self.caminho.setText(str(p))
        self.lista.clear()
        for x in itens[:800]:
            try:
                info = "" if x.is_dir() else f"    {x.stat().st_size / 1024:,.0f} KB"
            except OSError:
                info = ""
            i = QListWidgetItem(("📁  " if x.is_dir() else "📄  ") + x.name + info)
            i.setData(Qt.UserRole, str(x))
            self.lista.addItem(i)

    def filtrar(self, t):
        for n in range(self.lista.count()):
            i = self.lista.item(n)
            i.setHidden(t.lower() not in Path(i.data(Qt.UserRole)).name.lower())

    def voltar(self):
        if self.voltar_para:
            p = self.voltar_para.pop()
            self.abrir(p)
            self.voltar_para.pop()

    def ver(self, p):
        img = QPixmap(str(p)) if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".bmp") and p.stat().st_size < 8e6 else None
        self.previa.setVisible(bool(img and not img.isNull()))
        if self.previa.isVisible():
            self.previa.setPixmap(img.scaled(600, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def sel(self):
        i = self.lista.currentItem()
        return Path(i.data(Qt.UserRole)) if i else None

    def clicou(self, i):
        if i.data(Qt.UserRole) == self.ultimo:
            self.entrar(i)
        else:
            self.ultimo, self.apagar = i.data(Qt.UserRole), None
            self.ver(Path(self.ultimo))

    def entrar(self, i):
        if not i:
            return
        p = Path(i.data(Qt.UserRole))
        if p.is_dir():
            self.abrir(p)
        elif p.suffix.lower() in (".mp4", ".mkv", ".webm", ".mov", ".avi"):
            self.video_360 = p
        elif sys.platform == "win32":
            try:
                os.startfile(p)
                self.abriu_fora = True
            except OSError as e:
                self.status.setText(str(e))

    def tentar(self, f, ok):
        try:
            f()
            self.abrir(self.pasta)
            self.status.setText(ok)
        except OSError as e:
            self.status.setText(str(e))

    def destino(self):
        n = self.nome.text().strip()
        if not n or Path(n).name != n or (self.pasta / n).exists():
            raise OSError("Digite um nome simples que ainda não exista")
        return self.pasta / n

    def nova(self):
        self.tentar(lambda: self.destino().mkdir(), "Pasta criada")

    def renomear(self):
        p = self.sel()
        if p:
            self.tentar(lambda: p.rename(self.destino()), "Renomeado")

    def copiar(self):
        self.copiado = self.sel()
        self.status.setText(f"Copiado: {self.copiado.name}" if self.copiado else "Selecione um item")

    def colar(self):
        o = self.copiado
        if not o:
            return
        d = self.pasta / o.name
        def f():
            if d.exists() or o.resolve() in d.resolve().parents:
                raise OSError("Já existe aqui, ou é a própria pasta")
            (shutil.copytree if o.is_dir() else shutil.copy2)(o, d)
        self.tentar(f, "Colado")

    def excluir(self):
        p = self.sel()
        if not p:
            return
        if self.apagar != p:
            self.apagar = p
            self.status.setText(f"Clique em Lixeira de novo para enviar “{p.name}”")
            return
        def f():
            if not QFile.moveToTrash(str(p)):
                raise OSError("Não consegui enviar para a Lixeira")
        self.tentar(f, "Enviado para a Lixeira")

class Notas(Janela):
    def __init__(self):
        super().__init__("Notas")
        arq = SAVES / "notas.txt"
        t = QPlainTextEdit(arq.read_text("utf-8") if arq.exists() else "")
        t.textChanged.connect(lambda: (SAVES.mkdir(exist_ok=True), arq.write_text(t.toPlainText(), "utf-8")))
        self.v.addWidget(t)

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

def calcular(n):
    if isinstance(n, ast.Constant) and type(n.value) in (int, float):
        return float(n.value)
    if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
        return -calcular(n.operand)
    return OPS[type(n.op)](calcular(n.left), calcular(n.right))

class Calculadora(Janela):
    def __init__(self):
        super().__init__("Calculadora")
        self.visor = QLineEdit()
        self.visor.returnPressed.connect(lambda: self.tocar("="))
        self.v.addWidget(self.visor)
        for fila in ("789/", "456*", "123-", "0.=+", "()C"):
            self.linha(*[(c, lambda c=c: self.tocar(c)) for c in fila])

    def tocar(self, c):
        t = self.visor.text()
        if c == "=":
            try:
                t = f"{calcular(ast.parse(t.replace(',', '.'), mode='eval').body):.12g}"
            except Exception:
                t = "Erro"
        else:
            t = "" if c == "C" else ("" if t == "Erro" else t) + c
        self.visor.setText(t)

class Sistema(Janela):
    def __init__(self):
        super().__init__("Sistema")
        self.linhas = []
        self.info = QLabel()
        self.lista = QListWidget()
        self.v.addWidget(self.info)
        self.v.addWidget(self.lista, 1)
        QTimer(self, interval=2000, timeout=self.atualizar).start()
        self.atualizar()

    def atualizar(self):
        m, d = psutil.virtual_memory(), shutil.disk_usage(Path.home())
        self.info.setText(f"CPU {psutil.cpu_percent():.0f}%   RAM {m.percent:.0f}%   "
                          f"Disco livre {d.free/1e9:.0f} GB")
        if self.linhas:
            self.lista.clear()
            self.lista.addItems(self.linhas)
        threading.Thread(target=self.ler, daemon=True).start()

    def ler(self):
        p = [x.info for x in psutil.process_iter(["name", "memory_info"]) if x.info["memory_info"]]
        p.sort(key=lambda x: -x["memory_info"].rss)
        self.linhas = [f"{x['name']}   {x['memory_info'].rss/1e6:.0f} MB" for x in p[:30]]

APPS = {"arquivos": Arquivos, "notas": Notas, "calc": Calculadora, "sistema": Sistema}
