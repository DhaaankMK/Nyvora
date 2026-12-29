# Posição, tamanho e distância das telas - Feito por DhaaankMK
ANG, DIST = 1.17, 1.7

def padrao():
    return {str(i): {"ang": (i-1)*ANG, "alt": 0.0, "esc": 1.0, "solta": None} for i in range(3)}

def tela(cfg, i):
    return cfg.setdefault("telas", padrao())[str(i)]

def reiniciar(cfg):
    cfg["telas"], cfg["distancia"] = padrao(), DIST

def mudar(cfg, i, chave, delta, lo, hi):
    if chave == "distancia":
        cfg["distancia"] = round(max(lo, min(hi, cfg.get("distancia", DIST) + delta)), 2)
    else:
        t = tela(cfg, i)
        t[chave] = round(max(lo, min(hi, t[chave] + delta)), 2)

def soltar(cfg, i, ancora):          # solta: fica no lugar e não segue o F8
    t = tela(cfg, i)
    t["solta"] = None if t["solta"] else list(ancora)

ACOES = {"esquerda": ("ang", -.1, -3.1, 3.1), "direita": ("ang", .1, -3.1, 3.1),
         "subir": ("alt", .08, -1, 1.2), "descer": ("alt", -.08, -1, 1.2),
         "maior": ("esc", .1, .5, 1.8), "menor": ("esc", -.1, .5, 1.8),
         "longe": ("distancia", .1, 1.1, 3.0), "perto": ("distancia", -.1, 1.1, 3.0)}
