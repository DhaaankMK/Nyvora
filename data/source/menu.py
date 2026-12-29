# Painel central: Início, Loja, página do jogo e Caça-estrelas - Feito por DhaaankMK
import math, random, threading, time, unicodedata
from pathlib import Path
import psutil, pygame
import loja, servicos, jogos

DATA = Path(__file__).resolve().parents[1]
BRANCO, SUAVE, ROXO, VERDE = (255, 255, 255), (184, 166, 208), (200, 85, 255), (120, 255, 170)
DICAS = ["Olhe para a frente e aperte F5 para centralizar.",
         "Desça o mouse para usar a barra. Suba (ou role a rodinha) para voltar.",
         "Na Loja você escolhe o .exe de cada jogo uma vez só.",
         "Imagem estranha? F7 volta ao Shinecon G10. F8 traz as telas até você.",
         "Botão direito + mouse olha ao redor sem o celular.",
         "F1 e F3 abrem um navegador de cada lado.",
         "Faça pausas: 10 minutos a cada hora de óculos."]
DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro",
         "outubro", "novembro", "dezembro"]

def simples(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if not unicodedata.combining(c))

def faixas():
    return [f"faixa_{i}.mp3" for i in range(1, 7) if (DATA / "SFX" / "soundtrack" / f"faixa_{i}.mp3").is_file()]

def nome_faixa(arq):
    if arq == "aleatoria":
        return "Aleatória"
    return Path(arq).stem.replace("faixa_", "Faixa ") if arq else "Automática"


class Menu:
    W, H = 1280, 800

    def __init__(self, cfg, salvar, musica, sfx, ao_abrir_jogo):
        self.cfg, self.salvar, self.musica, self.sfx, self.ao_abrir_jogo = cfg, salvar, musica, sfx, ao_abrir_jogo
        self.s = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        fonte = lambda t, b=False: pygame.font.SysFont("segoeui", t, bold=b)
        self.gigante, self.titulo, self.f, self.p, self.m = fonte(110, True), fonte(42, True), fonte(30, True), fonte(27), fonte(22)
        self.jogos = loja.catalogo()
        self.thumbs = {}
        for j in self.jogos:
            arq = DATA / "img" / "Thumbs" / j.get("thumb", "")
            img = pygame.image.load(arq) if arq.is_file() else pygame.Surface((500, 281))
            self.thumbs[j["id"]] = img
        self.nyvi = pygame.image.load(DATA / "img" / "Nyvi" / "Nyvi_216.png")
        self.aberto, self.tela, self.sel, self.jogo, self.aviso, self.busca = True, "inicio", 0, None, "", ""
        self.pagina, self.dica = 0, random.randrange(len(DICAS))
        self.dica_em = time.time()
        self.dino = jogos.Dino()
        self.abrir_web, self.pedir, self.pedir_arquivo = None, None, None
        self.estrelas, self.pontos, self.fim = [], 0, 0
        self.botoes, self.cache = [], {}
        psutil.cpu_percent()
        self.uso, self.uso_em = (0, psutil.virtual_memory().percent), 0

    # ---------- navegação ----------
    def ir(self, tela):
        self.tela, self.sel, self.aviso = tela, 0, ""
        self.musica(4 if tela == "inicio" else 3)

    def proxima_dica(self):
        self.dica, self.dica_em = (self.dica + 1) % len(DICAS), time.time()

    def fechar(self):
        self.aberto, self.botoes = False, []

    def abrir_jogo(self, j):
        self.jogo = j
        self.ir("jogo")

    def buscar(self, texto):
        if self.tela == "loja" and self.aberto:
            self.busca, self.pagina = (self.busca + texto)[:30], 0

    def apagar(self):
        if self.tela == "loja" and self.aberto:
            self.busca, self.pagina = self.busca[:-1], 0

    # ---------- ações ----------
    def jogar(self):
        j = self.jogo
        exe = self.cfg.get("exes", {}).get(j["id"])
        try:
            if exe:
                loja.abrir_executavel(exe)
            elif j.get("id") == "bonelab" and loja.pasta_bonelab():
                import webbrowser
                webbrowser.open("steam://rungameid/1592190")
            else:
                self.aviso = "Escolha primeiro o .exe do jogo (ou do seu launcher)"
                return
        except Exception as e:
            self.aviso = f"Não abriu: {e}"[:70]
            self.sfx("Error")
            return
        if j["id"] == "bonelab":
            loja.organizar_janelas()
        self.cfg["ultimo"] = j["id"]
        self.salvar()
        self.ao_abrir_jogo()

    def instalar(self):
        j = self.jogo
        pasta = loja.pasta_mods(j, self.cfg)
        if not pasta:
            self.aviso = "Jogo não encontrado: escolha o .exe ou a pasta de mods"
            return
        self.aviso = "Baixando..."
        def tarefa():
            try:
                self.aviso = loja.instalar(j["repo"], pasta, j["ext"])
            except Exception as e:
                self.aviso = f"Falhou: {e}"[:70]
            self.cache.pop(j["id"], None)
        threading.Thread(target=tarefa, daemon=True).start()

    def definir_caminho(self, tipo, jogo_id, caminho):
        self.cfg.setdefault("exes" if tipo == "exe" else "pastas", {})[jogo_id] = caminho
        self.salvar()
        self.cache.pop(jogo_id, None)
        self.aviso = "Salvo!"

    def esquecer(self):
        for chave in ("exes", "pastas"):
            self.cfg.get(chave, {}).pop(self.jogo["id"], None)
        self.salvar()
        self.cache.pop(self.jogo["id"], None)
        self.aviso = "Caminhos apagados"

    def trocar_faixa(self, passo):
        lista = faixas()
        atual = self.cfg.get("faixa", "")
        self.cfg["faixa"] = lista[((lista.index(atual) if atual in lista else 0) + passo) % len(lista)] if atual in lista else lista[0 if passo > 0 else -1]
        self.salvar()
        self.musica(4 if self.tela == "inicio" else 3)

    def instalado(self, j):
        quando, valor = self.cache.get(j["id"], (0, False))
        if time.time() - quando > 3:
            valor = loja.mod_instalado(j, self.cfg)
            self.cache[j["id"]] = (time.time(), valor)
        return valor

    # ---------- caça-estrelas ----------
    def comecar(self):
        self.pontos, self.estrelas, self.fim = 0, [], time.time() + 30
        self.ir("minijogo")

    def pegar(self, estrela):
        if estrela in self.estrelas:
            self.estrelas.remove(estrela)
            self.pontos += 1

    def atualizar_jogo(self):
        agora = time.time()
        if agora >= self.fim:
            self.estrelas = []
            if self.pontos > self.cfg.get("recorde", 0):
                self.cfg["recorde"] = self.pontos
                self.salvar()
            return
        self.estrelas = [e for e in self.estrelas if agora - e[2] < 1.6]
        while len(self.estrelas) < 3:
            self.estrelas.append((random.randrange(100, 1180), random.randrange(220, 640), agora - random.random() * .4))

    # ---------- botões ----------
    def montar(self):
        if not self.aberto:
            self.botoes = []
            return
        b = []
        def botao(x, y, w, h, texto, acao, estilo="normal"):
            b.append((pygame.Rect(x, y, w, h), texto, acao, estilo))
        botao(1180, 30, 66, 66, "✕", self.fechar, "fechar")
        if self.tela != "inicio":
            botao(310, 34, 190, 60, "‹ Início", lambda: self.ir("inicio"), "aba")
        if self.tela == "inicio":
            ultimo = next((j for j in self.jogos if j["id"] == self.cfg.get("ultimo")), None)
            for i, j in enumerate(([ultimo] if ultimo else []) + [j for j in self.jogos if j is not ultimo]):
                if i < 3:
                    botao(46, 470 + i * 92, 560, 80, ("Continuar: " if j is ultimo else "") + j["nome"],
                          lambda j=j: self.abrir_jogo(j), "jogo")
            botao(660, 395, 66, 62, "‹", lambda: self.trocar_faixa(-1))
            botao(1168, 395, 66, 62, "›", lambda: self.trocar_faixa(1))
            botao(634, 500, 290, 74, "Caça-estrelas", self.comecar, "destaque")
            botao(944, 500, 290, 74, "Ajustes", lambda: setattr(self, "pedir", "ajustes"))
            botao(634, 590, 290, 74, "Navegador", lambda: setattr(self, "abrir_web", "https://www.google.com"))
            botao(944, 590, 290, 74, "YouTube", lambda: setattr(self, "abrir_web", "https://www.youtube.com"))
            botao(46, 130, 1188, 130, "", self.proxima_dica, "dica")
            botao(634, 684, 420, 62, "Abrir Nyvora Store", lambda: self.ir("loja"), "destaque")
            botao(1074, 684, 160, 62, "Sair", lambda: pygame.event.post(pygame.event.Event(pygame.QUIT)))
        elif self.tela == "loja":
            achados = [j for j in self.jogos if simples(self.busca) in simples(j["nome"] + " " + j.get("tags", ""))]
            paginas = max(1, math.ceil(len(achados) / 2))
            self.pagina %= paginas
            for n, j in enumerate(achados[self.pagina * 2:self.pagina * 2 + 2]):
                botao(52 + (n % 2) * 616, 236, 560, 476, j["nome"], lambda j=j: self.abrir_jogo(j), "cartao")
            if self.busca:
                botao(1070, 132, 160, 60, "Limpar", lambda: setattr(self, "busca", ""))
            if paginas > 1:
                botao(540, 736, 200, 48, f"Página {self.pagina+1}/{paginas}  ›", lambda: setattr(self, "pagina", self.pagina + 1))
        elif self.tela == "jogo":
            j = self.jogo
            botao(620, 150, 614, 84, "▶  Jogar", self.jogar, "destaque")
            botao(620, 250, 614, 74, "Atualizar mod" if self.instalado(j) else "Instalar mod", self.instalar)
            botao(620, 340, 614, 74, "Trocar o .exe" if self.cfg.get("exes", {}).get(j["id"]) else "Escolher o .exe do jogo",
                  lambda: setattr(self, "pedir_arquivo", ("exe", j["id"])))
            botao(620, 430, 614, 74, "Escolher a pasta de mods", lambda: setattr(self, "pedir_arquivo", ("pasta", j["id"])))
            botao(620, 520, 297, 74, "Apagar caminhos", self.esquecer)
            botao(937, 520, 297, 74, "Voltar à Loja", lambda: self.ir("loja"))
        elif self.tela == "apps":
            itens = [("Navegador", "https://www.google.com"), ("YouTube", "https://www.youtube.com"), ("Arquivos", "arquivos"),
                     ("Notas", "notas"), ("Calculadora", "calc"), ("Sistema", "sistema"), ("Relógio", "relogio"),
                     ("Agenda", "agenda"), ("Ajustes", "ajustes"), ("Nyvora Store", "loja"), ("Caça-estrelas", "estrelas"), ("Dino do Nyvi", "dino"), ("Defesa 360", "defesa"), ("Player 360", "arquivos")]
            for n, (nome, k) in enumerate(itens):
                if k == "dino":
                    acao = lambda: (self.dino.reiniciar(), self.ir("dino"))
                elif k == "estrelas":
                    acao = self.comecar
                elif k.startswith("http"):
                    acao = lambda k=k: setattr(self, "abrir_web", k)
                else:
                    acao = lambda k=k: setattr(self, "pedir", k)
                botao(46 + n % 3 * 400, 190 + n // 3 * 140, 388, 120, nome, acao)
        elif self.tela == "dino":
            botao(46, 230, 1188, 440, "", self.dino.pular, "oculto")
        else:
            self.atualizar_jogo()
            if time.time() < self.fim:
                for e in self.estrelas:
                    botao(e[0] - 45, e[1] - 45, 90, 90, "", lambda e=e: self.pegar(e), "estrela")
            else:
                botao(390, 500, 500, 90, "Jogar de novo", self.comecar, "destaque")
                botao(390, 610, 500, 74, "Voltar", lambda: self.ir("inicio"))
        self.botoes = b

    def clicar(self, i):
        self.sfx("Click")
        self.botoes[i][2]()

    # ---------- desenho ----------
    def sombra(self, r, raio):
        chave = ("sombra", r.w, r.h, raio)
        if chave not in self.cache:
            base = pygame.Surface((r.w + 60, r.h + 60), pygame.SRCALPHA)
            pygame.draw.rect(base, (0, 0, 0, 170), (30, 30, r.w, r.h), border_radius=raio)
            pequeno = pygame.transform.smoothscale(base, (base.get_width() // 10, base.get_height() // 10))
            self.cache[chave] = pygame.transform.smoothscale(pequeno, base.get_size())
        self.s.blit(self.cache[chave], (r.x - 30, r.y - 18))

    def caixa(self, r, cima, baixo, raio=24, borda=None, sombra=True):
        """Cartão com sombra, degradê e um fio de luz em cima."""
        if sombra:
            self.sombra(r, raio)
        chave = ("caixa", r.w, r.h, cima, baixo, raio)
        if chave not in self.cache:
            grad = pygame.Surface((1, 2), pygame.SRCALPHA)
            grad.set_at((0, 0), cima)
            grad.set_at((0, 1), baixo)
            corpo = pygame.transform.smoothscale(grad, r.size)
            mascara = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(mascara, (255, 255, 255, 255), mascara.get_rect(), border_radius=raio)
            corpo.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            self.cache[chave] = corpo
        self.s.blit(self.cache[chave], r)
        pygame.draw.line(self.s, (255, 255, 255, 46), (r.x + raio, r.y + 1), (r.right - raio, r.y + 1), 2)
        if borda:
            pygame.draw.rect(self.s, borda, r, 4, border_radius=raio)

    def texto(self, t, pos, fonte=None, cor=BRANCO, ancora="center", largura=0):
        fonte = fonte or self.f
        if largura:
            while fonte.size(t)[0] > largura and len(t) > 4:
                t = t[:-2].rstrip("…") + "…"
        img = fonte.render(t, True, cor)
        self.s.blit(img, img.get_rect(**{ancora: pos}))

    def estrela(self, x, y, r, cor):
        pontos = [(x + math.sin(i * math.pi / 5) * (r if i % 2 == 0 else r * .45),
                   y - math.cos(i * math.pi / 5) * (r if i % 2 == 0 else r * .45)) for i in range(10)]
        pygame.draw.polygon(self.s, cor, pontos)

    def capa(self, jogo_id, r):
        chave = ("capa", jogo_id, r.size)
        if chave not in self.cache:
            img = pygame.transform.smoothscale(self.thumbs[jogo_id].convert_alpha() if pygame.display.get_surface()
                                               else self.thumbs[jogo_id], r.size)
            mascara = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(mascara, (255, 255, 255, 255), mascara.get_rect(), border_radius=18)
            fim = pygame.Surface(r.size, pygame.SRCALPHA)
            fim.blit(img, (0, 0))
            fim.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            self.cache[chave] = fim
        self.s.blit(self.cache[chave], r)

    def desenhar(self, cursor, ligado):
        self.montar()
        s = self.s
        s.fill((0, 0, 0, 0))
        if not self.aberto:
            return
        self.caixa(pygame.Rect(0, 0, self.W, self.H), (34, 12, 62, 232), (8, 2, 20, 238), 48, (200, 85, 255, 210), False)
        s.blit(pygame.transform.smoothscale(self.nyvi, (76, 76)), (36, 26))
        self.texto("Nyvora", (124, 64), self.titulo, ancora="midleft")
        self.texto("● Celular" if ligado else "○ Sem celular", (1155, 64), self.m, VERDE if ligado else SUAVE, "midright")
        for i, (r, *_) in enumerate(self.botoes):
            if r.collidepoint(cursor):
                self.sel = i
        getattr(self, "d_" + self.tela)(ligado)
        for i, (r, rot, _, estilo) in enumerate(self.botoes):
            sel = i == self.sel
            if estilo == "estrela":
                idade = 1.0 if not self.estrelas else time.time() % 1
                self.estrela(r.centerx, r.centery, 44 + 4 * math.sin(idade * 6.28), (255, 220, 110) if sel else (255, 196, 70))
                continue
            if estilo == "oculto":
                continue
            if estilo in ("cartao", "dica"):
                if sel:
                    pygame.draw.rect(s, ROXO, r, 4, border_radius=24)
                continue
            cima, baixo = {"destaque": ((172, 70, 232, 255), (108, 34, 170, 255)),
                           "aba_on": ((132, 52, 188, 255), (90, 30, 134, 255)),
                           "fechar": ((120, 36, 90, 255), (84, 20, 62, 255))}.get(
                               estilo, ((70, 34, 108, 255), (42, 16, 70, 255)))
            r2 = r.move(0, -3) if sel else r
            self.caixa(r2, cima, baixo, 20, (228, 160, 255) if sel else None)
            if estilo == "jogo":
                jogo = next(j for j in self.jogos if rot.endswith(j["nome"]))
                self.capa(jogo["id"], pygame.Rect(r2.x + 10, r2.y + 8, 114, 64))
                self.texto(rot, (r2.x + 142, r2.centery), self.p, ancora="midleft", largura=r2.w - 160)
            elif estilo == "fechar":
                pygame.draw.line(s, BRANCO, (r2.x + 22, r2.y + 22), (r2.right - 22, r2.bottom - 22), 6)
                pygame.draw.line(s, BRANCO, (r2.right - 22, r2.y + 22), (r2.x + 22, r2.bottom - 22), 6)
            elif rot.startswith("▶"):
                t = rot[1:].strip()
                meio = r2.centerx + 16
                pygame.draw.polygon(s, BRANCO, [(meio - 72, r2.centery - 14), (meio - 72, r2.centery + 14), (meio - 48, r2.centery)])
                self.texto(t, (meio, r2.centery))
            else:
                self.texto(rot, r2.center, self.f, largura=r2.w - 16)

    def d_inicio(self, ligado):
        dica = next(b[0] for b in self.botoes if b[3] == "dica")
        self.caixa(dica, (86, 40, 132, 255), (52, 22, 86, 255))
        self.s.blit(pygame.transform.smoothscale(self.nyvi, (110, 110)), (dica.x + 16, dica.y + 10))
        hora = int(time.strftime("%H"))
        ola = "Bom dia" if 5 <= hora < 12 else "Boa tarde" if hora < 18 and hora >= 12 else "Boa noite"
        self.texto(ola + "! Dica do Nyvi  (clique para ver outra)", (dica.x + 146, dica.y + 40), self.m, SUAVE, "midleft")
        idade = time.time() - self.dica_em
        if idade >= 10:
            self.proxima_dica()
            idade = 0
        img = self.f.render(DICAS[self.dica], True, BRANCO)
        img.set_alpha(int(255 * max(0, min(1, idade / .6, (10 - idade) / .6))))
        self.s.blit(img, img.get_rect(midleft=(dica.x + 146, dica.y + 84)))
        relogio = pygame.Rect(46, 280, 560, 170)
        self.caixa(relogio, (52, 22, 92, 255), (28, 10, 52, 255))
        t = time.localtime()
        self.texto(time.strftime("%H:%M"), (326, 345), self.gigante)
        self.texto(f"{DIAS[t.tm_wday]}, {t.tm_mday} de {MESES[t.tm_mon-1]}", (326, 422), self.p, SUAVE)
        pc = pygame.Rect(634, 280, 600, 90)
        self.caixa(pc, (52, 22, 92, 255), (28, 10, 52, 255))
        if time.time() - self.uso_em > 2:
            self.uso, self.uso_em = (psutil.cpu_percent(), psutil.virtual_memory().percent), time.time()
        for n, (rot, v) in enumerate((("Processador", self.uso[0]), ("Memória", self.uso[1]))):
            x = 660 + n * 290
            self.texto(f"{rot} {v:.0f}%", (x, 306), self.m, SUAVE, "midleft")
            pygame.draw.rect(self.s, (20, 6, 40), (x, 328, 256, 18), border_radius=9)
            pygame.draw.rect(self.s, ROXO if v < 85 else (255, 110, 110), (x, 328, max(18, int(2.56 * v)), 18), border_radius=9)
        self.caixa(pygame.Rect(634, 384, 620 - 20, 92), (52, 22, 92, 255), (28, 10, 52, 255))
        self.texto("Música", (947, 408), self.m, SUAVE)
        self.texto(nome_faixa(self.cfg.get("faixa", "")), (947, 444), self.f)
        self.texto(f"Recorde no Caça-estrelas: {self.cfg.get('recorde', 0)}", (46, 692), self.m, SUAVE, "midleft")
        bateria, rede = servicos.status()
        self.texto(f"Bateria do PC: {bateria}  •  {rede}", (46, 726), self.m, SUAVE, "midleft")
        self.texto("Feito por DhaaankMK", (46, 762), self.m, SUAVE, "midleft")

    def brilho(self, r):
        g = pygame.Surface((r.w + 48, r.h + 48), pygame.SRCALPHA)
        for i in range(12, 0, -1):
            pygame.draw.rect(g, (200, 85, 255, 6 + (12 - i) * 4), (24 - i*2, 24 - i*2, r.w + i*4, r.h + i*4), 3, border_radius=28 + i*2)
        self.s.blit(g, (r.x - 24, r.y - 24))

    def d_loja(self, ligado):
        self.texto("Nyvora Store", (52, 140), self.titulo, ancora="midleft")
        self.texto("Jogue com o seu celular como headset", (54, 184), self.m, SUAVE, "midleft")
        campo = pygame.Rect(600, 132, 460 if self.busca else 630, 60)
        self.caixa(campo, (22, 9, 44, 255), (22, 9, 44, 255), 30, (120, 60, 170), False)
        self.texto(self.busca or "Buscar jogos...", (campo.x + 30, campo.centery), self.p,
                   BRANCO if self.busca else SUAVE, "midleft", campo.w - 50)
        cartoes = [(i, b) for i, b in enumerate(self.botoes) if b[3] == "cartao"]
        if not cartoes:
            self.texto("Nenhum jogo encontrado", (640, 470))
        for i, (r, nome, *_) in cartoes:
            j = next(x for x in self.jogos if x["nome"] == nome)
            sel = i == self.sel
            r = r.move(0, -8) if sel else r
            if sel:
                self.brilho(r)
            self.caixa(r, (48, 22, 80, 255), (20, 8, 38, 255), 28, ROXO if sel else (84, 46, 120))
            self.capa(j["id"], pygame.Rect(r.x + 20, r.y + 20, 520, 270))
            self.texto(nome, (r.x + 28, r.y + 322), self.titulo, ancora="midleft", largura=500)
            self.texto(j.get("requisito", ""), (r.x + 28, r.y + 362), self.m, SUAVE, "midleft", 500)
            ok = self.instalado(j)
            self.texto("● Instalado" if ok else "○ Não instalado", (r.x + 28, r.bottom - 48), self.m, VERDE if ok else SUAVE, "midleft")
            acao = pygame.Rect(r.right - 232, r.bottom - 76, 204, 56)
            self.caixa(acao, (190, 80, 250, 255) if sel else (110, 52, 160, 255), (120, 40, 190, 255) if sel else (80, 34, 124, 255), 28, sombra=False)
            self.texto("Abrir" if ok else "Obter", acao.center, self.f)

    def d_dino(self, ligado):
        self.dino.desenhar(self)

    def d_apps(self, ligado):
        self.texto("Todos os aplicativos", (46, 140), self.titulo, ancora="midleft")

    def d_jogo(self, ligado):
        j = self.jogo
        quadro = pygame.Rect(46, 150, 544, 306)
        self.sombra(quadro, 18)
        self.capa(j["id"], quadro)
        self.texto(j["nome"], (46, 500), self.titulo, ancora="midleft", largura=544)
        self.texto(j.get("requisito", ""), (46, 544), self.m, SUAVE, "midleft", 560)
        exe = self.cfg.get("exes", {}).get(j["id"])
        pasta = loja.pasta_mods(j, self.cfg)
        self.texto(".exe: " + (Path(exe).name if exe else "não escolhido"), (46, 590), self.m, SUAVE, "midleft", 560)
        self.texto("Mods: " + (str(pasta)[-46:] if pasta else "não encontrada"), (46, 624), self.m, SUAVE, "midleft", 560)
        self.texto(self.aviso or "Testado apenas no Shinecon G10", (640, 690), self.p, BRANCO if self.aviso else SUAVE)

    def d_minijogo(self, ligado):
        resta = max(0, int(self.fim - time.time() + .99))
        self.texto(f"Estrelas: {self.pontos}", (46, 150), self.titulo, ancora="midleft")
        self.texto(f"Tempo: {resta}s", (1234, 150), self.titulo, ancora="midright")
        if not resta:
            self.s.blit(self.nyvi, (532, 170))
            self.texto("Novo recorde!" if self.pontos and self.pontos >= self.cfg.get("recorde", 0)
                       else f"Fim! Recorde: {self.cfg.get('recorde', 0)}", (640, 430), self.titulo)
        else:
            self.texto("Clique nas estrelas antes que sumam", (640, 740), self.p, SUAVE)
