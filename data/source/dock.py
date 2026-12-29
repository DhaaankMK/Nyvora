# Dock estilo headset - Feito por DhaaankMK
import time
from pathlib import Path
import pygame
import servicos

ICONES = Path(__file__).resolve().parents[1] / "img" / "Icons"
ITENS = [("Início", "home", "inicio"), ("Navegador", "globe", "web"), ("Arquivos", "attachment", "arquivos"),
         ("Sistema", "info", "sistema"), ("Ajustes", "settings", "ajustes"), ("Apps", "Apps", "apps")]

class Dock:
    W, H = 1280, 180

    def __init__(self):
        self.s = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        self.f = pygame.font.SysFont("segoeui", 26, bold=True)
        self.icones, self.zoom = [], [0.0]*len(ITENS)
        for _, arq, _ in ITENS:
            i = pygame.image.load(ICONES / f"{arq}.png")
            i.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
            self.icones.append(i)

    def em(self, x):
        return max(0, min(len(ITENS)-1, int((x - 20) // 102)))

    def desenhar(self, x, ligado, bateria=None):
        s = self.s
        s.fill((0, 0, 0, 0))
        pygame.draw.rect(s, (30, 14, 48, 235), (0, 40, self.W, 140), border_radius=70)
        for n, img in enumerate(self.icones):
            alvo = 1.0 if x is not None and self.em(x) == n else 0.0
            self.zoom[n] += (alvo - self.zoom[n])*.3
            z, cx = self.zoom[n], 71 + n*102
            pygame.draw.circle(s, (int(60+100*z), int(30+20*z), int(90+130*z)), (cx, int(110-6*z)), int(42+8*z))
            t = int(52 + 12*z)
            s.blit(pygame.transform.smoothscale(img, (t, t)), (cx - t//2, int(110-6*z) - t//2))
            if alvo:
                rot = self.f.render(ITENS[n][0], True, (255, 255, 255))
                s.blit(rot, rot.get_rect(center=(cx, 18)))
        cel = ("Celular " + (f"{bateria}%" if bateria is not None else "--%")) if ligado else "Sem celular"
        for y, txt, cor in ((88, time.strftime("%H:%M"), (255, 255, 255)),
                            (132, cel, (130, 255, 180) if ligado else (170, 150, 190))):
            r = self.f.render(txt, True, cor)
            s.blit(r, r.get_rect(center=(1170, y)))
        if time.time() < servicos.toast[1]:
            r = self.f.render(servicos.toast[0][:60], True, (255, 220, 120))
            s.blit(r, r.get_rect(center=(640, 18)))
