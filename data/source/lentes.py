# Ajustes de lente - Feito por DhaaankMK
FORMAS = ["Arredondada", "Retangular", "Oval", "Redonda"]
PADRAO = {"forma": 0, "tamanho": .95, "largura": 1.0, "altura": 1.05, "afastar": -4, "vertical": 0.0,
          "curva": -.01, "curva2": .02, "borda": .02, "cromatica": 0.0, "fov": 90, "profundidade": 2}
# Só o Shinecon G10 foi usado nos testes; os outros são pontos de partida
PERFIS = {"Shinecon G10": PADRAO,
          "Tipo Cardboard": {**PADRAO, "forma": 3, "curva": .34, "curva2": .12, "tamanho": .95},
          "Sem distorção": {**PADRAO, "forma": 1, "curva": 0.0, "tamanho": 1.0, "afastar": 0}}
# nome, chave, passo, mínimo, máximo
CONTROLES = [("Tamanho", "tamanho", .05, .5, 1.3), ("Largura", "largura", .05, .6, 1.4),
             ("Altura", "altura", .05, .6, 1.4), ("Afastar", "afastar", 1, -30, 30),
             ("Subir", "vertical", .02, -.4, .4), ("Curva", "curva", .03, -.3, .8),
             ("Curva nas bordas", "curva2", .02, -.2, .5), ("Canto", "borda", .05, .02, .9),
             ("Cor nas bordas", "cromatica", .003, -.03, .03), ("Campo de visão", "fov", 5, 60, 120),
             ("Profundidade 3D", "profundidade", .25, 0, 2)]

SHADER = """#version 330
uniform sampler2D tex; uniform float tam, largura, altura, curva, curva2, desloc, vertical, asp, borda, cromatica;
uniform int forma; uniform bool plano, grade;
in vec2 t; out vec4 c;
vec3 cor(vec2 p){
  if(grade){ vec2 g=abs(fract(p*4.0)-.5); if(max(g.x,g.y)>.47) return vec3(.2,1,.4); }
  return texture(tex,p*.5+.5).rgb; }
void main(){
  if(plano){ c=texture(tex,t); return; }
  vec2 p=(t*2.0-1.0-vec2(desloc,vertical))/(tam*vec2(largura,altura));
  vec2 q=p*vec2(asp,1); float r2=dot(q,q);
  p*=(1.0+curva*r2+curva2*r2*r2)/max(1.0+curva+curva2, .3);
  bool fora;
  if(forma==0) fora = length(max(abs(p)-(1.0-borda),0.0))>borda;
  else if(forma==1) fora = max(abs(p.x),abs(p.y))>1.0;
  else if(forma==2) fora = length(p)>1.0;
  else fora = length(p*vec2(asp,1))>min(asp,1.0);
  if(fora){ c=vec4(0,0,0,1); return; }
  c=vec4(cor(p*(1.0+cromatica)).r, cor(p).g, cor(p*(1.0-cromatica)).b, 1); }"""
