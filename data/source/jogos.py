# Mini-jogos do Nyvora - Feito por DhaaankMK
import math, random, time
import pygame

class Dino:
    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self.y = self.vy = self.pontos = 0.0
        self.obst, self.fim, self.antes = [1300.0], False, time.time()

    def pular(self):
        if self.fim:
            self.reiniciar()
        elif self.y == 0:
            self.vy = 1150

    def desenhar(self, menu):
        dt, self.antes = min(.05, time.time() - self.antes), time.time()
        if not self.fim:
            vel = 520 + self.pontos * 6
            self.vy -= 3000 * dt
            self.y = max(0.0, self.y + self.vy * dt)
            self.obst = [x - vel * dt for x in self.obst]
            if self.obst[0] < -60:
                self.obst.pop(0)
                self.pontos += 1
            if not self.obst or self.obst[-1] < 800:
                self.obst.append(1280 + random.random() * 500)
            self.fim = any(150 < x < 280 and self.y < 80 for x in self.obst)
        pygame.draw.line(menu.s, (200, 85, 255), (40, 640), (1240, 640), 6)
        menu.s.blit(pygame.transform.smoothscale(menu.nyvi, (110, 110)), (170, 535 - self.y))
        for x in self.obst:
            pygame.draw.polygon(menu.s, (120, 220, 255), [(x, 640), (x + 28, 560), (x + 56, 640)])
        menu.texto(f"Pontos: {self.pontos:.0f}", (640, 180), menu.titulo)
        menu.texto("Fim! Espaço ou clique para jogar de novo" if self.fim else "Espaço, ↑ ou clique para pular", (640, 720), menu.p)
