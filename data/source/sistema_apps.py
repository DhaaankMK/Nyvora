# Ajustes, Relógio e Agenda - Feito por DhaaankMK
import time, threading
import pygame
from PySide6.QtCore import QTimer, QDate, QVariantAnimation, QEasingCurve
from shiboken6 import isValid
from PySide6.QtWidgets import QLabel, QLineEdit, QListWidget, QCalendarWidget, QPushButton
from apps import Janela
import servicos as sv, plugins, atualizar
from temas import TEMAS
import lentes, menu, terminal, telas
from PySide6.QtWidgets import QPlainTextEdit

def esvaziar(layout):
    while layout.count():
        i = layout.takeAt(0)
        if i.widget():
            i.widget().hide()
            i.widget().deleteLater()
        elif i.layout():
            esvaziar(i.layout())

GRUPOS = [("Aparência", ["Ambiente", "Lentes"]), ("Áudio", ["Som e tela"]),
          ("Sistema", ["Terminal", "Telas", "Rede e Bluetooth", "Notificações", "Bateria"]),
          ("Avançado", ["Plugins", "Atualização", "SteamVR (beta)", "Sobre"])]
PAGINAS = {"Ambiente": "p0", "Som e tela": "p1", "Rede e Bluetooth": "p2", "Notificações": "p3", "Bateria": "p4",
           "Plugins": "p5", "Atualização": "p6", "SteamVR (beta)": "p7", "Sobre": "p8", "Lentes": "p9", "Terminal": "p10", "Telas": "p11"}
VISUAL = ("QPushButton{border:2px solid transparent}"
          "QPushButton[sobre=true]{background:#6b25a0;border-color:#c855ff}"
          "QPushButton:pressed{background:#c855ff}"
          "QLabel#grupo{color:#c855ff;font-weight:bold}")

class Ajustes(Janela):
    def __init__(self):
        super().__init__("Ajustes")
        self.setStyleSheet(self.styleSheet() + VISUAL)
        self.base, self.msg, self.atual, self.sobre = self.v.count(), "", None, None
        self.historico = []
        self.margens = self.v.contentsMargins()
        self.anim = QVariantAnimation(self, startValue=80, endValue=0, duration=220)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.valueChanged.connect(self.deslizar)
        self.pagina("")

    def deslizar(self, x):
        m = self.margens
        self.v.setContentsMargins(m.left() + x, m.top(), max(0, m.right() - x), m.bottom())

    def mouse(self, tipo, pos, apertado=False):     # destaque do botão sob o cursor
        Janela.mouse(self, tipo, pos, apertado)
        w = self.childAt(*pos)
        w = w if isinstance(w, QPushButton) else None
        if w is not self.sobre:
            for b, ligado in ((self.sobre, False), (w, True)):
                if b is not None and isValid(b):
                    b.setProperty("sobre", ligado)
                    b.style().unpolish(b)
                    b.style().polish(b)
            self.sobre = w

    def pagina(self, nome):
        while self.v.count() > self.base:
            i = self.v.takeAt(self.base)
            if i.widget():
                i.widget().hide()
                i.widget().deleteLater()
            elif i.layout():
                esvaziar(i.layout())
        self.foco = self.preso = self.sobre = None
        if not nome:
            for grupo, itens in GRUPOS:
                self.texto(grupo).setObjectName("grupo")
                h = self.linha(*[(c, lambda c=c: self.pagina(c)) for c in itens])
                for n in range(h.count()):
                    h.setStretch(n, 1)
        else:
            self.linha(("← " + nome, lambda: self.pagina("")))
            getattr(self, PAGINAS[nome])()
        self.v.addStretch()
        if nome != self.atual:                      # anima só ao trocar de página
            self.atual = nome
            self.anim.stop()
            self.anim.start()

    def texto(self, t):
        q = QLabel(t)
        q.setWordWrap(True)
        self.v.addWidget(q)
        return q

    def p0(self):
        nomes = [*TEMAS, *plugins.fundos]
        for i in range(0, len(nomes), 2):
            self.linha(*[(("● " if sv.cfg["tema"] == n else "") + n, lambda n=n: self.definir("tema", n, "Ambiente")) for n in nomes[i:i+2]])

    def definir(self, chave, valor, pagina):
        sv.cfg[chave] = valor
        pygame.mixer.music.set_volume(sv.cfg["musica"])
        sv.salvar_cfg()
        self.pagina(pagina)

    def p1(self):
        for rot, k, d, lo, hi in (("Música", "musica", .1, 0, 1), ("Efeitos", "efeitos", .1, 0, 1)):
            mudar = lambda s, k=k, d=d, lo=lo, hi=hi: self.definir(k, round(max(lo, min(hi, sv.cfg[k]+s*d)), 2), "Som e tela")
            self.linha(("−", lambda m=mudar: m(-1)), (f"{rot}: {sv.cfg[k]:g}", None), ("+", lambda m=mudar: m(1)))
        lista = menu.faixas()
        atual = sv.cfg.get("faixa", "")
        def escolher(v):
            sv.cfg["faixa"] = v
            sv.salvar_cfg()
            sv.tocar_musica()
            self.pagina("Som e tela")
        def botao(nome, v):
            return (("● " if atual == v else "") + nome, lambda: escolher(v))
        self.texto("Trilha em loop. Automática usa o som do ambiente.")
        self.linha(botao("Automática", ""), botao("Aleatória", "aleatoria"))
        for grupo in (menu.faixas()[:3], menu.faixas()[3:]):
            self.linha(*[botao(menu.nome_faixa(f), f) for f in grupo])

    def p2(self):
        self.texto(sv.status()[1])
        self.linha(("Wi-Fi no Windows", lambda: self.sair("network-wifi")), ("Bluetooth no Windows", lambda: self.sair("bluetooth")))

    def sair(self, p):
        sv.windows(p)
        self.abriu_fora = True

    def p3(self):
        lista = QListWidget()
        lista.addItems(sv.avisos or ["Nenhuma notificação"])
        self.v.addWidget(lista, 1)

    def p4(self):
        self.texto("Bateria do PC: " + sv.status()[0])

    def p5(self):
        self.texto("Coloque arquivos .json em Nyvora/plugins e reinicie.\n"
                   f"Sons: {len(plugins.sons)}  Apps: {len(plugins.apps)}  Fundos: {len(plugins.fundos)}\n" + "\n".join(plugins.erros[:5]))
        for nome, url in plugins.apps.items():
            self.linha(("Abrir " + nome, lambda u=url: setattr(self, "abrir_url", u)))

    def p6(self):
        rot = self.texto(f"Versão {atualizar.VERSAO}\n{self.msg}")
        def tarefa():
            try:
                self.msg = atualizar.atualizar()
            except Exception as e:
                self.msg = f"Falhou: {e}"
        def verificar():
            self.msg = "Verificando..."
            threading.Thread(target=tarefa, daemon=True).start()
        self.linha(("Verificar e instalar", verificar))
        QTimer(rot, interval=500, timeout=lambda: rot.setText(f"Versão {atualizar.VERSAO}\n{self.msg}")).start()

    def p7(self):
        self.texto("Experimental: só abre o SteamVR em segundo plano. O celular ainda NÃO vira um headset "
                   "(falta o driver), então o Roblox ainda não entra em VR.\n"
                   + ("SteamVR rodando" if sv.steamvr_ativo() else "SteamVR parado"))
        ligado = sv.cfg["steamvr"]
        self.linha(("Iniciar com o Nyvora: " + ("sim" if ligado else "não"),
                    lambda: self.definir("steamvr", not ligado, "SteamVR (beta)")))
        self.linha(("Iniciar agora", sv.iniciar_steamvr))

    def p10(self):
        saida, campo = QPlainTextEdit(readOnly=True), QLineEdit(placeholderText="digite help e aperte Enter")
        for w in (saida, campo):
            w.setStyleSheet("font-family:Consolas,monospace;font-size:22px;color:#8dffb0;background:#05000c")
        saida.setPlainText("\n".join(self.historico or ["Nyvora Terminal. Digite help."]))
        fila = []
        def rodar():
            linha, _ = campo.text().strip(), campo.clear()
            if linha == "clear":
                self.historico.clear()
                saida.clear()
                return
            for t in ("nyvora@hub:~$ " + linha, terminal.executar(linha, fila.append)):
                escrever(t)
        def escrever(t):
            self.historico.append(t)
            del self.historico[:-200]
            saida.appendPlainText(t)
        campo.returnPressed.connect(rodar)
        self.v.addWidget(saida, 1)
        self.v.addWidget(campo)
        QTimer(saida, interval=300, timeout=lambda: fila and escrever(fila.pop(0))).start()
        self.foco = campo

    def p11(self):
        self.texto("Escolha a tela e ajuste. Atalhos: Ctrl+Alt + setas, +/-, PgUp/PgDn, D, 0")
        for i, nome in enumerate(("Esquerda", "Centro", "Direita")):
            def agir(a, i=i):
                telas.mudar(sv.cfg, i, *telas.ACOES[a])
                sv.salvar_cfg()
            self.linha((nome, None), *[(r, lambda a=a, f=agir: f(a)) for r, a in
                       (("←", "esquerda"), ("→", "direita"), ("↑", "subir"), ("↓", "descer"), ("+", "maior"), ("−", "menor"))])
        def geral(f):
            f()
            sv.salvar_cfg()
        self.linha(("Mais longe", lambda: geral(lambda: telas.mudar(sv.cfg, 0, *telas.ACOES["longe"]))),
                   ("Mais perto", lambda: geral(lambda: telas.mudar(sv.cfg, 0, *telas.ACOES["perto"]))),
                   ("Reiniciar telas", lambda: geral(lambda: telas.reiniciar(sv.cfg))))

    def p9(self):
        def aplicar(valores):
            sv.cfg.update(valores)
            sv.salvar_cfg()
            self.pagina("Lentes")
        self.linha(*[(n, lambda v=v: aplicar(v)) for n, v in lentes.PERFIS.items()])
        self.linha(("Salvar o meu", lambda: aplicar({"meu_perfil": {k: sv.cfg[k] for k in lentes.PADRAO}})),
                   ("Usar o meu", lambda: aplicar(sv.cfg.get("meu_perfil", {}))),
                   ("Grade: " + ("sim" if sv.cfg.get("grade") else "não"), lambda: aplicar({"grade": not sv.cfg.get("grade")})))
        self.linha(("Formato: " + lentes.FORMAS[sv.cfg["forma"]], lambda: aplicar({"forma": (sv.cfg["forma"] + 1) % 4})))
        itens = lentes.CONTROLES
        for i in range(0, len(itens), 2):
            linha = []
            for rot, k, d, lo, hi in itens[i:i+2]:
                m = lambda s, k=k, d=d, lo=lo, hi=hi: aplicar({k: round(max(lo, min(hi, sv.cfg[k] + s*d)), 3)})
                linha += [("−", lambda m=m: m(-1)), (f"{rot} {sv.cfg[k]:g}", None), ("+", lambda m=m: m(1))]
            self.linha(*linha)
        self.texto("F8 restaura o Shinecon G10 se a imagem ficar ruim")

    def p8(self):
        self.texto(f"Nyvora Hub {atualizar.VERSAO}\nFeito por DhaaankMK")

class Relogio(Janela):
    def __init__(self):
        super().__init__("Relógio")
        self.hora, self.crono = QLabel(), QLabel()
        self.inicio, self.parado = 0, 0.0
        self.v.addWidget(self.hora)
        self.v.addWidget(self.crono)
        self.linha(("Cronômetro: iniciar/parar", self.alternar), ("Zerar", self.zerar))
        self.linha(*[(f"Timer {m} min", lambda m=m: sv.timer.__setitem__(0, time.time()+m*60)) for m in (1, 5, 10, 30)])
        self.campo = QLineEdit(placeholderText="Alarme HH:MM (toca com o Nyvora aberto)")
        self.lista = QListWidget()
        self.v.addWidget(self.campo)
        self.linha(("Criar alarme", self.criar), ("Apagar selecionado", self.apagar))
        self.v.addWidget(self.lista, 1)
        QTimer(self, interval=200, timeout=self.atualizar).start()
        self.encher()

    def alternar(self):
        if self.inicio:
            self.parado, self.inicio = self.parado + time.time() - self.inicio, 0
        else:
            self.inicio = time.time()

    def zerar(self):
        self.inicio, self.parado = 0, 0.0

    def atualizar(self):
        t = self.parado + (time.time() - self.inicio if self.inicio else 0)
        r = max(0, int(sv.timer[0] - time.time())) if sv.timer[0] else 0
        self.hora.setText(time.strftime("%H:%M:%S  %d/%m/%Y"))
        self.crono.setText(f"Cronômetro {int(t)//60:02}:{t % 60:04.1f}    Timer {r//60:02}:{r % 60:02}")

    def encher(self):
        self.lista.clear()
        self.lista.addItems(sv.dados["alarmes"])

    def criar(self):
        try:
            h = time.strftime("%H:%M", time.strptime(self.campo.text().strip(), "%H:%M"))
        except ValueError:
            return
        if h not in sv.dados["alarmes"]:
            sv.dados["alarmes"].append(h)
            sv.gravar()
            self.encher()

    def apagar(self):
        i = self.lista.currentItem()
        if i:
            sv.dados["alarmes"].remove(i.text())
            sv.gravar()
            self.encher()

class Agenda(Janela):
    def __init__(self):
        super().__init__("Agenda")
        self.cal = QCalendarWidget()
        self.lista, self.campo = QListWidget(), QLineEdit(placeholderText="Novo compromisso (avisa às 9h)")
        self.v.addWidget(self.cal, 3)
        self.v.addWidget(self.lista, 1)
        self.v.addWidget(self.campo)
        self.linha(("Adicionar", self.criar), ("Apagar selecionado", self.apagar),
                   ("Hoje", lambda: self.cal.setSelectedDate(QDate.currentDate())))
        self.cal.selectionChanged.connect(self.encher)
        self.encher()

    def dia(self):
        return self.cal.selectedDate().toString("yyyy-MM-dd")

    def encher(self):
        self.lista.clear()
        self.lista.addItems(sv.dados["agenda"].get(self.dia(), []))

    def criar(self):
        t = self.campo.text().strip()
        if t:
            sv.dados["agenda"].setdefault(self.dia(), []).append(t)
            self.campo.clear()
            sv.gravar()
            self.encher()

    def apagar(self):
        n = self.lista.currentRow()
        if n >= 0:
            del sv.dados["agenda"][self.dia()][n]
            sv.gravar()
            self.encher()
