# Player 360 para vídeos do PC - Feito por DhaaankMK
import subprocess, threading, time
from pathlib import Path
import cv2, numpy as np, pygame

MODOS = ["360", "360 3D (cima/baixo)", "180 3D (lado a lado)"]
CACHE = Path(__file__).resolve().parents[1] / "cache"
VS = """#version 330
in vec2 p; out vec3 d; uniform mat4 inv;
void main(){ vec4 a=inv*vec4(p,1,1); d=a.xyz/a.w; gl_Position=vec4(p,0,1); }"""
FS = """#version 330
in vec3 d; out vec4 o; uniform sampler2D t; uniform int modo, olho;
void main(){ vec3 v=normalize(d); float lon=atan(v.x,-v.z), y=.5-asin(clamp(v.y,-1.,1.))/3.14159265;
  vec2 uv=vec2(lon/6.2831853+.5, y);
  if(modo==1) uv.y=(y+float(olho))*.5;
  if(modo==2){ if(abs(lon)>1.5708){ o=vec4(0,0,0,1); return; } uv.x=(lon/3.14159265+.5+float(olho))*.5; }
  o=vec4(textureLod(t,uv,0.).rgb,1); }"""

class Player:
    def __init__(self, gl):
        self.gl, self.prog = gl, gl.program(vertex_shader=VS, fragment_shader=FS)
        quad = gl.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], "f4").tobytes())
        self.vao = gl.vertex_array(self.prog, [(quad, "2f", "p")])
        self.tex, self.ativo, self.modo = None, False, 0

    def abrir(self, caminho):
        self.fechar()
        self.caminho, self.ativo, self.pausado = str(caminho), True, False
        self.pos, self.t0, self.quadro, self.pular = 0.0, None, None, None
        self.status = "Preparando o áudio..."
        self.thread = threading.Thread(target=self.rodar, daemon=True)
        self.thread.start()

    def relogio(self):
        return self.pos + (0 if self.pausado or self.t0 is None else time.time() - self.t0)

    def rodar(self):
        som = CACHE / "video.ogg"
        try:
            import imageio_ffmpeg
            CACHE.mkdir(parents=True, exist_ok=True)
            som.unlink(missing_ok=True)
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-i", self.caminho, "-vn", "-ac", "2", str(som)],
                           capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            cap = cv2.VideoCapture(self.caminho)
            fps = cap.get(cv2.CAP_PROP_FPS) or 30
            self.audio = som if som.is_file() and som.stat().st_size > 1000 else None
            n = 0
            while self.ativo and self.thread is threading.current_thread():
                if self.pular is not None:
                    cap.set(cv2.CAP_PROP_POS_MSEC, self.pular * 1000)
                    n, self.pular = int(self.pular * fps), None
                    self.quadro = None
                if self.t0 is None and not self.pausado:
                    self.tocar()
                if n / fps > self.relogio():
                    time.sleep(.004)
                    continue
                if not cap.grab():
                    self.status = "Fim do vídeo. Esc sai."
                    time.sleep(.2)
                    continue
                n += 1
                if n / fps < self.relogio() - .1:     # atrasado: descarta
                    continue
                ok, f = cap.retrieve()
                if ok:
                    if f.shape[1] > 2560:
                        f = cv2.resize(f, (2560, f.shape[0] * 2560 // f.shape[1]))
                    self.quadro, self.status = cv2.cvtColor(f, cv2.COLOR_BGR2RGB), ""
            cap.release()
        except Exception as e:
            self.status = f"Não abriu: {e}"

    def tocar(self):
        if self.audio:
            try:
                pygame.mixer.music.load(self.audio)
                pygame.mixer.music.play(start=self.pos)
            except pygame.error:
                self.audio = None
        self.t0 = time.time()

    def pausar(self):
        self.pos, self.pausado, self.t0 = self.relogio(), not self.pausado, None
        pygame.mixer.music.stop()

    def saltar(self, s):
        self.pos, self.t0 = max(0, self.relogio() + s), None
        self.pular = self.pos
        pygame.mixer.music.stop()

    def fechar(self):
        if self.ativo:
            self.ativo = False
            pygame.mixer.music.stop()

    def desenhar(self, vp, yaw_matriz, olho):
        f = self.quadro
        if f is None:
            return
        tam = (f.shape[1], f.shape[0])
        if self.tex is None or self.tex.size != tam:
            if self.tex:
                self.tex.release()
            self.tex = self.gl.texture(tam, 3, alignment=1)
        self.tex.write(np.ascontiguousarray(f))
        self.tex.use(0)
        self.prog["inv"].write((yaw_matriz @ np.linalg.inv(vp)).T.astype("f4").tobytes())
        self.prog["modo"], self.prog["olho"] = self.modo, olho
        self.vao.render(5)
