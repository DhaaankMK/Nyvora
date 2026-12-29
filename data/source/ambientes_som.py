# Som de cada ambiente, gerado no próprio PC em loop sem emenda - Feito por DhaaankMK
import wave
from pathlib import Path
import numpy as np

PASTA = Path(__file__).resolve().parents[1] / "SFX" / "ambientes"
TAXA, DUR = 22050, 16
# cena: (ruído de Hz, até Hz, ondulações no loop, notas em Hz, força do ruído)
RECEITAS = {1: (60, 700, 3, (55, 110), .5),        # cidade: zumbido e trânsito
            2: (150, 900, 2, (220, 330, 440), .3), # vento suave e acorde
            3: (100, 1400, 5, (174,), .5),
            4: (40, 1800, 2, (), 1.0),             # ondas do mar
            6: (80, 600, 4, (196, 294), .4),
            7: (30, 200, 32, (110, 165, 220), .3), # synthwave: pulso
            8: (20, 320, 3, (65, 98), .8)}         # fundo do mar

def arquivo(cena):
    destino = PASTA / f"ambiente_{cena}.wav"
    if destino.is_file():
        return destino
    lo, hi, ondas, notas, forca = RECEITAS.get(cena, RECEITAS[2])
    n, rng = TAXA * DUR, np.random.default_rng(cena)
    t = np.arange(n) / TAXA
    f = np.fft.rfftfreq(n, 1 / TAXA)
    canais = []
    for c in range(2):
        esp = np.fft.rfft(rng.standard_normal(n)) * ((f > lo) & (f < hi)) / np.sqrt(np.maximum(f, 20))
        ruido = np.fft.irfft(esp, n)
        ruido /= np.abs(ruido).max()
        onda = .35 + .65 * (.5 - .5*np.cos(2*np.pi*(ondas*t/DUR + .15*c))) ** 2
        x = ruido * onda * forca
        for i, hz in enumerate(notas):      # ciclos inteiros: o loop não estala
            x += .07 * np.sin(2*np.pi*round(hz*DUR)/DUR*t + c) * (.6 + .4*np.sin(2*np.pi*(i+1)*t/DUR))
        canais.append(x)
    x = np.stack(canais, 1)
    PASTA.mkdir(parents=True, exist_ok=True)
    with wave.open(str(destino), "wb") as w:
        w.setparams((2, 2, TAXA, 0, "NONE", ""))
        w.writeframes((x / np.abs(x).max() * 16000).astype("<i2").tobytes())
    return destino
