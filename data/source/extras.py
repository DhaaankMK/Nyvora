# Defesa 360 e Cinema - Feito por DhaaankMK
import math, random, time
import numpy as np, pygame
from player import Player, MODOS

LUGARES = [("Frente", 0.0, 2.4), ("No alto", .5, 2.4), ("Teto", 1.3, 2.4)]
JS = "var v=document.querySelector('video'); if(v){%s}"

class Extras:
    def __init__(self, gl, rot, mover):
        self.gl, self.rot, self.mover, self.modo = gl, rot, mover, None
        self.fonte = pygame.font.SysFont("segoeui", 34, bold=True)
        self.hud = gl.texture((1280, 800), 4)
        self.alvo = gl.texture((256, 256), 4)
        self.player = Player(gl)
        s = pygame.Surface((256, 256), pygame.SRCALPHA)
        for r, c in ((120, (200, 85, 255)), (85, (20, 6, 40)), (50, (255, 210, 90))):
            pygame.draw.circle(s, c, (128, 128), r)
        self.alvo.write(pygame.image.tobytes(s, "RGBA", True))

    def texto(self, linhas, mira=False):
        s = pygame.Surface((1280, 800), pygame.SRCALPHA)
        for n, t in enumerate(linhas):
            r = self.fonte.render(t, True, (255, 255, 255))
            s.blit(r, r.get_rect(center=(640, 690 + n * 46)))
        if mira:
            pygame.draw.circle(s, (255, 255, 255), (640, 400), 14, 3)
        self.hud.write(pygame.image.tobytes(s, "RGBA", True))

    def video(self, caminho, yaw):
        self.sair()
        self.modo, self.yaw, self.visto = "video", yaw, time.time()
        self.player.abrir(caminho)

    def defesa(self):
        self.modo, self.pontos, self.vidas, self.alvos, self.proximo = "defesa", 0, 3, [], 0

    def cinema(self, nav):
        self.modo, self.nav, self.lugar, self.esc = "cinema", nav, 0, 1.6
        nav.barras(False)
        self.js("v.style.cssText='position:fixed;inset:0;width:100vw;height:100vh;z-index:99999;background:#000';v.play()")

    def js(self, codigo):
        self.nav.atual().page().runJavaScript(JS % codigo)

    def sair(self):
        if self.modo == "cinema":
            self.nav.barras(True)
            self.nav.atual().reload()
        self.player.fechar()
        self.modo = None

    def evento(self, e, olhar):
        if not self.modo:
            return False
        if e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE:
                self.sair()
            elif self.modo == "video":
                p, self.visto = self.player, time.time()
                if k == pygame.K_SPACE:
                    p.pausar()
                elif k in (pygame.K_LEFT, pygame.K_RIGHT):
                    p.saltar(10 if k == pygame.K_RIGHT else -10)
                elif k == pygame.K_t:
                    p.modo = (p.modo + 1) % len(MODOS)
            elif self.modo == "cinema":
                acoes = {pygame.K_SPACE: "v.paused?v.play():v.pause()", pygame.K_LEFT: "v.currentTime-=10",
                         pygame.K_RIGHT: "v.currentTime+=10", pygame.K_m: "v.muted=!v.muted"}
                if k in acoes:
                    self.js(acoes[k])
                elif k == pygame.K_TAB:
                    self.lugar = (self.lugar + 1) % len(LUGARES)
                elif k in (pygame.K_UP, pygame.K_DOWN):
                    self.esc = max(.8, min(2.6, self.esc + (.2 if k == pygame.K_UP else -.2)))
            return k not in (pygame.K_F5, pygame.K_F8)
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.modo == "defesa":
            if not self.vidas:
                self.defesa()
            y, p = olhar
            for a in self.alvos:
                if abs((y - a[0] + math.pi) % (2*math.pi) - math.pi) < .17 and abs(p - a[1]) < .17:
                    self.alvos.remove(a)
                    self.pontos += 1
                    break
        return e.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEWHEEL, pygame.TEXTINPUT)

    def atualizar(self, olhar):
        if self.modo == "video":
            p = self.player
            if p.status:
                self.texto([p.status])
            elif p.pausado or time.time() - self.visto < 5:
                m, s = divmod(int(p.relogio()), 60)
                self.texto([f"{m}:{s:02d}   Espaço pausa   ←/→ 10 s", f"T: {MODOS[p.modo]}   Esc sai"])
            else:
                self.texto([])
            return
        if self.modo == "cinema":
            self.texto([f"Espaço pausa   ←/→ 10 s   M mudo   ↑/↓ tamanho", f"Tab: {LUGARES[self.lugar][0]}   Esc sai"])
            return
        agora = time.time()
        if self.vidas and agora > self.proximo:
            self.alvos.append([random.uniform(-math.pi, math.pi) if self.proximo else olhar[0],
                               random.uniform(-.25, .5) if self.proximo else olhar[1], 7.0, agora])
            self.proximo = agora + max(.8, 2.5 - self.pontos * .05)
        for a in self.alvos[:]:
            a[2], a[3] = a[2] - (agora - a[3]) * .5, agora
            if a[2] < 1.0:
                self.alvos.remove(a)
                self.vidas = max(0, self.vidas - 1)
        perto = min(self.alvos, key=lambda a: a[2], default=None)
        lado = ""
        if perto:
            d = (perto[0] - olhar[0] + math.pi) % (2*math.pi) - math.pi
            lado = "  ►" if d > .5 else "◄  " if d < -.5 else ""
        self.texto([f"Pontos {self.pontos}   Vidas {self.vidas}   {lado}",
                    "Mire e clique. Esc sai." if self.vidas else "Fim! Clique para recomeçar"], True)

    def desenhar(self, desenha, painel, olhar, texturas):
        g, tri = self.gl, 5                    # 5 = TRIANGLE_STRIP
        frente = self.rot(1, -olhar[0]) @ self.rot(0, olhar[1]) @ self.mover(0, 0, -1.7)
        if self.modo == "video":
            self.player.desenhar(self.vp, self.rot(1, self.yaw), self.olho)
        elif self.modo == "cinema":
            nome, alt, dist = LUGARES[self.lugar]
            for i, t in texturas.items():
                if i == self.tela:
                    t.use()
                    desenha(painel, self.rot(1, -self.yaw) @ self.rot(0, alt) @ self.mover(0, 0, -dist) @ np.diag([self.esc, self.esc, 1, 1]), 2, tri)
        else:
            self.alvo.use()
            for y, p, d, _ in sorted(self.alvos, key=lambda a: -a[2]):
                desenha(painel, self.rot(1, -y) @ self.rot(0, p) @ self.mover(0, 0, -d) @ np.diag([.3, .48, 1, 1]), 2, tri)
        self.hud.use()
        desenha(painel, frente @ np.diag([1.1, 1.1, 1, 1]), 2, tri)
