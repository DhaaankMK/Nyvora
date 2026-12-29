# Ambientes 3D: cada cena é calculada UMA vez numa textura 360 graus (com sombras e reflexos)
# e depois só é exibida, por isso pode ser detalhada sem pesar no jogo. - Feito por DhaaankMK
import numpy as np
import moderngl
import numpy as np

# nome: (cena, cor1, cor2)
TEMAS = {"Espaço": (0, (.05, 0, .12), (.55, .25, .95)), "Cidade neon": (1, (.06, .01, .14), (1, .2, .7)),
         "Montanhas": (2, (.12, .18, .42), (1, .5, .25)), "Aurora": (3, (.01, .03, .1), (.1, 1, .6)),
         "Oceano": (4, (.16, .24, .55), (1, .6, .3)), "Lua": (5, (.02, .02, .03), (.5, .6, 1.0)),
         "Dunas": (6, (.2, .12, .35), (1, .45, .2)),
         "Synthwave": (7, (.05, 0, .14), (1, .25, .65)), "Fundo do mar": (8, (.0, .05, .12), (.1, .7, .8))}
CENAS = len(TEMAS)

VS_ASSAR = """#version 330
in vec2 pos; out vec2 uv; void main(){ uv=pos*.5+.5; gl_Position=vec4(pos,0,1); }"""

FS_ASSAR = """#version 330
uniform int cena; uniform vec3 c1, c2; in vec2 uv; out vec4 o;
const float PI=3.14159265;
float h1(vec3 p){ p=fract(p*.3183099+vec3(.1,.2,.3)); p*=17.0; return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float ruido(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.-2.*f);
  return mix(mix(mix(h1(i),h1(i+vec3(1,0,0)),f.x), mix(h1(i+vec3(0,1,0)),h1(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h1(i+vec3(0,0,1)),h1(i+vec3(1,0,1)),f.x), mix(h1(i+vec3(0,1,1)),h1(i+1.),f.x),f.y),f.z); }
float fbm(vec3 p){ float s=0.,a=.5; for(int i=0;i<6;i++){ s+=a*ruido(p); p=p*2.03+vec3(1.7,9.2,3.1); a*=.5; } return s; }

vec3 estrelas(vec3 d, float forca){
  vec3 c=vec3(0);
  for(int k=0;k<3;k++){ float esc=140.+float(k)*130.; vec3 p=d*esc, i=floor(p);
    float s=h1(i+float(k)*7.);
    if(s>.986){ float q=length(fract(p)-.5); float b=smoothstep(.45,.0,q)*(s-.986)*70.;
      c+=b*mix(vec3(.7,.8,1),vec3(1,.85,.7),h1(i+3.)); } }
  return c*forca; }

vec2 esfera(vec3 rd, vec3 centro, float r){
  float b=dot(rd,centro), h=b*b-dot(centro,centro)+r*r;
  if(h<0.) return vec2(-1); h=sqrt(h); return vec2(b-h,b+h); }
bool tapa(vec3 ro, vec3 rd, vec3 centro, float r){
  vec3 oc=ro-centro; float b=dot(oc,rd), h=b*b-dot(oc,oc)+r*r; return h>0. && -b-sqrt(h)>0.; }

float anel(float raio, float r){            // densidade dos anéis (r = raio do planeta)
  float x=raio/r; if(x<1.35||x>2.35) return 0.;
  float d=.55+.45*ruido(vec3(x*38.,0,0)); d*=.7+.3*ruido(vec3(x*140.,3,1));
  d*=smoothstep(1.35,1.45,x)*(1.-smoothstep(2.2,2.35,x));
  d*=1.-.9*(smoothstep(1.92,1.95,x)-smoothstep(2.0,2.03,x));   // divisão escura
  return d; }

vec3 espaco(vec3 rd){
  vec3 sol=normalize(vec3(.55,.45,.70));
  vec3 q=rd*2.2; vec3 w=vec3(fbm(q),fbm(q+5.2),fbm(q+9.7));
  float n=fbm(q+w*1.8);
  vec3 c=c1*.25;
  float faixa=exp(-pow(dot(rd,normalize(vec3(.25,.9,-.2)))*3.2,2.));
  c+=c2*pow(n,3.5)*1.1*(.35+faixa);
  c+=vec3(.1,.35,.65)*pow(fbm(q*1.7+w*2.),5.)*1.6;
  c+=vec3(.55,.45,.6)*faixa*pow(fbm(rd*9.),3.)*.5;
  c*=1.-.6*faixa*smoothstep(.45,.7,fbm(rd*7.+4.));
  c+=estrelas(rd,1.0+faixa);
  float sd=max(dot(rd,sol),0.); c+=vec3(1,.85,.65)*(pow(sd,3000.)*8.+pow(sd,60.)*.35);

  // planeta azul distante
  { vec3 C=vec3(.22,.30,.93)*34.; float R=6.5; vec2 t=esfera(rd,C,R);
    float perto=length(cross(rd,C)); 
    if(t.x>0.){ vec3 p=rd*t.x, N=(p-C)/R;
      float terra=smoothstep(.5,.56,fbm(N*2.6+2.));
      vec3 alb=mix(vec3(.02,.12,.32), mix(vec3(.08,.25,.07),vec3(.42,.32,.18),fbm(N*7.)), terra);
      float nuv=smoothstep(.48,.75,fbm(N*4.+fbm(N*9.)*1.3));
      float sombraN=smoothstep(.48,.75,fbm((N+sol*.02)*4.+fbm((N+sol*.02)*9.)*1.3));
      float l=max(dot(N,sol),0.);
      vec3 cp=alb*(1.-.45*sombraN)*l*1.5 + vec3(1)*nuv*(l*1.1+.01);
      cp+=vec3(1,.9,.7)*pow(max(dot(reflect(rd,N),sol),0.),40.)*(1.-terra)*(1.-nuv)*.8;
      float luzes=step(.72,ruido(N*90.))*terra*(1.-smoothstep(-.1,.15,dot(N,sol)));
      cp+=vec3(1,.7,.3)*luzes*.35;
      float borda=pow(1.-max(dot(N,-rd),0.),3.);
      c=cp+vec3(.25,.5,1)*borda*smoothstep(-.3,.5,dot(N,sol))*1.3; }
    else if(dot(rd,C)>0.) c+=vec3(.2,.45,1)*exp(-(perto-R)*3.2)*.55; }

  // lua com crateras
  { vec3 C=vec3(.64,-.12,-.755)*14.; float R=1.5; vec2 t=esfera(rd,C,R);
    if(t.x>0.){ vec3 p=rd*t.x, N=(p-C)/R; vec3 n2=N; float esc=1.;
      for(int k=0;k<3;k++){ float f=4.*pow(2.3,float(k)); vec3 g=N*f, i=floor(g), fr=fract(g)-.5;
        float raio=.18+.28*h1(i+11.); float dist=length(fr);
        if(h1(i)>.45 && dist<raio*1.3){ float x=dist/raio; vec3 dirc=normalize(fr-N*dot(fr,N)+1e-4);
          n2+=dirc*(x<1.? -x*.9 : (1.3-x)*1.6)*(1.-float(k)*.22); esc*= x<1.? .88+.12*x : 1.06; } }
      n2=normalize(n2+(vec3(fbm(N*14.),fbm(N*14.+3.),fbm(N*14.+7.))-.5)*.8);
      float alb=(.25+.4*fbm(N*3.5))*esc;
      float l=max(dot(n2,sol),0.)*smoothstep(-.08,.2,dot(N,sol));
      c=vec3(.85,.83,.86)*alb*l*1.6 + c2*alb*.04; } }

  // gigante gasoso com anéis; sombra do anel no planeta e do planeta no anel
  { vec3 C=vec3(-.62,.34,-.71)*20.; float R=3.7; vec3 eixo=normalize(vec3(.30,.82,.48));
    vec2 t=esfera(rd,C,R);
    vec3 cp=vec3(0); bool bateu=t.x>0.;
    if(bateu){ vec3 p=rd*t.x, N=(p-C)/R;
      float lat=dot(N,eixo); float turb=fbm(N*5.+fbm(N*12.)*.8);
      float b=lat*9.+turb*1.9;
      vec3 alb=mix(vec3(.80,.62,.46), vec3(.46,.24,.52), smoothstep(-.3,.6,sin(b)));
      alb=mix(alb, vec3(.93,.84,.72), smoothstep(.3,1.,sin(b*2.3+1.))*.6);
      alb=mix(alb, c2*.8, smoothstep(.65,.95,abs(lat)));
      float mancha=exp(-dot(N-normalize(vec3(.72,-.2,.66)),N-normalize(vec3(.72,-.2,.66)))*38.);
      alb=mix(alb,vec3(.85,.35,.22),mancha*.9);
      alb*=.82+.36*fbm(vec3(N.x*3.,lat*42.,N.z*3.));
      float l=smoothstep(-.12,.9,dot(N,sol));
      float den=dot(sol,eixo); float ts=dot(C-p,eixo)/den;
      float sombra = ts>0. ? anel(length(p+sol*ts-C),R) : 0.;
      cp=alb*l*(1.-.75*sombra)*1.45 + c2*.025;
      cp+=vec3(.9,.7,1)*pow(1.-max(dot(N,-rd),0.),3.)*l*.6; }
    float ta=dot(C,eixo)/dot(rd,eixo); vec3 pa=rd*ta;
    float den=anel(length(pa-C),R);
    if(bateu) c=cp;
    else if(dot(rd,C)>0.) c+=c2*exp(-max(length(cross(rd,C))-R,0.)*7.)*.22;
    if(ta>0. && den>0. && (!bateu || ta<t.x)){
      float x=length(pa-C)/R;
      vec3 ca=mix(vec3(.86,.74,.62), vec3(.55,.42,.66), ruido(vec3(x*22.,1,2)));
      float luz=tapa(pa,sol,C,R)? .08 : 1.05;
      c=mix(c, ca*luz, clamp(den*.92,0.,1.)); } }
  return c; }

vec3 ceuTarde(vec3 rd, vec3 sol){
  float y=max(rd.y,0.);
  vec3 c=mix(c2*1.05, c1*1.5, pow(y,.42));
  c=mix(c, vec3(.55,.2,.5), exp(-pow((y-.18)*5.,2.))*.45);
  float sd=max(dot(rd,sol),0.);
  c+=vec3(1,.55,.25)*pow(sd,8.)*.35 + vec3(1,.85,.55)*(pow(sd,600.)*1.2+smoothstep(.99955,.99975,sd)*6.);
  if(rd.y>0.){ vec2 p=rd.xz/(rd.y+.12);
    float n=fbm(vec3(p*1.3,2.)+fbm(vec3(p*3.,5.))*.9);
    float nuv=smoothstep(.47,.78,n);
    float n2=fbm(vec3((p+sol.xz*.16)*1.3,2.)+fbm(vec3((p+sol.xz*.16)*3.,5.))*.9);
    float claro=clamp((n-n2)*5.+.45,0.,1.);
    vec3 cn=mix(vec3(.2,.08,.28), vec3(1,.62,.45), claro)+vec3(1,.6,.3)*pow(sd,10.)*.6;
    c=mix(c,cn,nuv*smoothstep(.0,.12,rd.y)); }
  return c; }

// ---------- terrenos com sombra ----------
float r2(vec2 p){ return ruido(vec3(p,0.)); }
float altura(vec2 p){
  float d=length(p);
  if(cena==2){ float a=0.,amp=1.; vec2 q=p*.055; vec2 g=vec2(0);
    for(int i=0;i<7;i++){ float e=.01; float n=r2(q);
      g+=vec2(r2(q+vec2(e,0))-n, r2(q+vec2(0,e))-n)/e; a+=amp*n/(1.+dot(g,g)*.55); amp*=.5; q=mat2(1.6,1.2,-1.2,1.6)*q; }
    return a*16.*smoothstep(5.,42.,d) - 2.2; }
  if(cena==5){ float a=fbm(vec3(p*.08,1.))*5.-2.6;
    for(int k=0;k<3;k++){ float f=.09*pow(2.6,float(k)); vec2 q=p*f, i=floor(q), fr=fract(q)-.5;
      float raio=.15+.3*h1(vec3(i,float(k))); float x=length(fr)/raio;
      if(h1(vec3(i,9.+float(k)))>.4) a+=(x<1.? (x*x-.75) : .25*exp(-pow((x-1.)*4.,2.)))*raio/f*.42; }
    a+=fbm(vec3(p*1.4,3.))*.16;
    a+=smoothstep(35.,70.,d)*fbm(vec3(p*.035,7.))*14.;
    return a-.6; }
  vec2 q=p*.07; q.x+=fbm(vec3(q*1.3,0.))*1.6;
  float onda=1.-abs(sin(q.x*2.1+q.y*.7)); float onda2=1.-abs(sin(q.x*.9-q.y*1.6+2.));
  return (pow(onda,2.2)*2.6+pow(onda2,2.)*1.8)*smoothstep(3.,22.,d) + fbm(vec3(p*.25,1.))*.45 - 1.9
         + sin(p.x*7.+fbm(vec3(p,2.))*7.)*.012; }

float marcha(vec3 ro, vec3 rd){
  float t=.3, ant=.3;
  for(int i=0;i<260;i++){ vec3 p=ro+rd*t; float dh=p.y-altura(p.xz);
    if(dh<.002*t){ float a=ant,b=t; for(int k=0;k<6;k++){ float m=(a+b)*.5; vec3 pm=ro+rd*m;
          if(pm.y-altura(pm.xz)<0.) b=m; else a=m; } return b; }
    ant=t; t+=max(.03*(1.+t*.06), dh*.38); if(t>180. || (p.y>16. && rd.y>0.)) break; }
  return -1.; }
float sombraTerreno(vec3 p, vec3 sol){
  float s=1., t=.15;
  for(int i=0;i<70;i++){ vec3 q=p+sol*t; float dh=q.y-altura(q.xz);
    s=min(s, clamp(9.*dh/t,0.,1.)); if(s<.02) break; t+=max(.15,dh*.6); if(t>60.) break; }
  return s; }

vec3 terraNoCeu(vec3 rd, vec3 c, vec3 sol){
  vec3 C=normalize(vec3(-.35,.42,-.83))*20.; float R=2.2; vec2 t=esfera(rd,C,R);
  if(t.x>0.){ vec3 N=(rd*t.x-C)/R; float terra=smoothstep(.5,.56,fbm(N*2.4+4.));
    vec3 alb=mix(vec3(.03,.14,.4),vec3(.15,.32,.1),terra);
    alb=mix(alb,vec3(1),smoothstep(.48,.75,fbm(N*4.+fbm(N*9.)*1.4)));
    c=alb*smoothstep(-.1,.7,dot(N,sol))*1.3+vec3(.3,.55,1)*pow(1.-max(dot(N,-rd),0.),2.5)*.8; }
  else if(dot(rd,C)>0.) c+=vec3(.2,.4,1)*exp(-max(length(cross(rd,C))-R,0.)*6.)*.4;
  return c; }

vec3 sombrear(vec3 ro, vec3 rd, float t, vec3 sol){
  vec3 p=ro+rd*t; float e=.02+t*.0015;
  vec3 N=normalize(vec3(altura(p.xz-vec2(e,0))-altura(p.xz+vec2(e,0)), 2.*e,
                        altura(p.xz-vec2(0,e))-altura(p.xz+vec2(0,e))));
  float s=sombraTerreno(p+N*.03,sol); float l=max(dot(N,sol),0.)*s; float amb=.5+.5*N.y;
  vec3 c;
  if(cena==2){
    float det=fbm(vec3(p.x*1.6,p.y*4.,p.z*1.6));
    vec3 rocha=mix(vec3(.09,.07,.09),vec3(.22,.17,.16),det);
    float neve=smoothstep(.62,.8,N.y+det*.22)*smoothstep(.6,3.2,p.y+det*2.);
    vec3 mata=mix(vec3(.02,.05,.03),vec3(.06,.1,.04),fbm(p*3.));
    vec3 alb=mix(rocha,mata,smoothstep(1.6,-.4,p.y)*smoothstep(.55,.8,N.y));
    alb=mix(alb,vec3(.86,.89,.97),neve);
    c=alb*(vec3(1,.6,.38)*l*3.2 + c1*amb*1.1);
    c=mix(c, mix(c1*1.6,c2*.8,pow(max(dot(rd,sol),0.),4.)), 1.-exp(-t*.0085)); }
  else if(cena==5){
    vec3 alb=vec3(.32,.31,.33)*(.7+.6*fbm(p*1.7))*(.8+.4*fbm(p*.2));
    c=alb*(vec3(1,.96,.9)*l*2.3 + c2*.07*amb); }
  else {
    float grao=ruido(p*22.);
    vec3 alb=mix(vec3(.75,.36,.18),vec3(.9,.55,.26),fbm(p*.5))*(.92+.16*grao);
    c=alb*(vec3(1,.68,.42)*l*2.1 + c1*amb*.9);
    c+=vec3(1,.7,.4)*pow(1.-max(dot(N,-rd),0.),4.)*.15*s;
    c=mix(c, c2*.75+c1*.25, 1.-exp(-t*.008)); }
  return c; }

vec3 paisagem(vec3 rd){
  vec3 sol = cena==5 ? normalize(vec3(.8,.32,.15)) : normalize(vec3(.42,cena==2?.19:.14,-.9));
  vec3 ro=vec3(0, 0, 0); ro.y=altura(vec2(0))+ (cena==5?1.8:2.4);
  if(cena==2) ro.y=.9;
  vec3 ceu;
  if(cena==5){ ceu=estrelas(rd,1.2)+c1*.3; ceu=terraNoCeu(rd,ceu,sol); }
  else ceu=ceuTarde(rd,sol);
  float t=marcha(ro,rd);
  if(cena==2 && rd.y<-.001){                       // lago na frente das montanhas
    float nivel=-.9, tw=(ro.y-nivel)/-rd.y;
    if(t<0. || tw<t){ vec3 p=ro+rd*tw; float f=.035/(1.+tw*.05);
      vec3 N=normalize(vec3((fbm(vec3(p.x*.5,0.,p.z*1.6))-.5)*f, 1., (fbm(vec3(p.x*.5,4.,p.z*1.6))-.5)*f*2.));
      vec3 r=reflect(rd,N); r.y=abs(r.y); float tr=marcha(p+vec3(0,.02,0),r);
      vec3 refl= tr<0.? ceuTarde(r,sol) : sombrear(p,r,tr,sol);
      float fres=.25+.75*pow(1.-clamp(-rd.y,0.,1.),4.);
      return mix(vec3(.02,.04,.08), refl, fres); } }
  if(t<0.) return ceu;
  return sombrear(ro,rd,t,sol); }

// ---------- oceano ----------
float ondas(vec2 p){ float a=0.,amp=.42,f=.35;
  for(int i=0;i<6;i++){ a+=amp*(1.-abs(sin(r2(p*f)*5.+p.x*f*.6+p.y*f*.25))); p=mat2(.8,.6,-.6,.8)*p+7.; f*=1.95; amp*=.45; } return a; }
vec3 oceano(vec3 rd){
  vec3 sol=normalize(vec3(.12,.13,-.98));
  if(rd.y>-.002) return ceuTarde(vec3(rd.x,max(rd.y,0.),rd.z),sol);
  float t=2.4/-rd.y; vec3 p=rd*t; float e=.04+t*.004;
  float forca=1./(1.+t*.028);
  float h0=ondas(p.xz);
  vec3 N=normalize(vec3((h0-ondas(p.xz+vec2(e,0)))*forca, e*1.7, (h0-ondas(p.xz+vec2(0,e)))*forca));
  vec3 r=reflect(rd,N); r.y=abs(r.y);
  float fres=.03+.97*pow(clamp(1.-dot(N,-rd),0.,1.),5.);
  vec3 agua=vec3(.03,.13,.2)+vec3(.03,.16,.19)*max(h0-.35,0.) + c2*.05;
  vec3 c=mix(agua, ceuTarde(r,sol), clamp(fres+.12,0.,1.));
  c+=vec3(1,.75,.45)*pow(max(dot(r,sol),0.),180.)*2.5;
  c+=vec3(.9)*smoothstep(.78,.98,h0)*smoothstep(.55,.75,fbm(vec3(p.xz*.6,4.)))*forca*.35;
  return mix(c, ceuTarde(vec3(rd.x,.005,rd.z),sol), 1.-exp(-t*.006)); }

// ---------- aurora com lago ----------
float crista(vec3 d){ vec3 a=normalize(vec3(d.x,0,d.z));
  float m=fbm(a*2.6+3.); return m*m*.62+fbm(a*11.)*.035-.04; }
vec3 ceuAurora(vec3 rd){
  float y=max(rd.y,0.);
  vec3 c=mix(vec3(.02,.09,.14), c1*.5, pow(y,.45))+estrelas(rd,1.);
  if(rd.y>.02){ vec3 soma=vec3(0);
    for(int i=0;i<48;i++){ float alt=1.+float(i)*.045; vec2 p=rd.xz/rd.y*alt;
      float w=fbm(vec3(p*.35,1.))*3.2;
      float faixa=pow(max(0.,1.-abs(sin(p.x*.55+w+p.y*.22))),14.) + .6*pow(max(0.,1.-abs(sin(p.y*.42-w*1.3+2.))),18.);
      float raios=.45+.9*ruido(vec3(p*5.5,8.));
      float k=float(i)/48.;
      vec3 cor=mix(c2, vec3(.6,.2,1.), smoothstep(.15,.85,k));
      soma+=cor*faixa*raios*exp(-k*2.2)*exp(-length(p)*.07); }
    c+=soma*.115*smoothstep(.02,.22,rd.y); }
  return c; }
vec3 aurora(vec3 rd){
  float alt=crista(rd);
  if(rd.y>alt) return ceuAurora(rd);
  if(rd.y>-.015){ float neve=smoothstep(.09,.2,rd.y+fbm(rd*40.)*.05)*smoothstep(alt-.09,alt,rd.y);
    return mix(vec3(.006,.018,.028), vec3(.09,.17,.22), neve); }
  float t=1.6/-rd.y; vec2 p=rd.xz*t;
  vec3 N=normalize(vec3((fbm(vec3(p*vec2(.6,2.2),0.))-.5)*.05, 1, (fbm(vec3(p*vec2(.6,2.2),5.))-.5)*.09));
  vec3 r=reflect(rd,N); r.y=abs(r.y);
  vec3 refl = r.y>crista(r) ? ceuAurora(r) : vec3(.006,.018,.028);
  return refl*(.35+.5*pow(1.-clamp(-rd.y,0.,1.),3.))+vec3(.002,.008,.012); }

vec3 synth(vec3 rd){
  vec3 sol=normalize(vec3(0,.12,-1)); float y=max(rd.y,0.);
  vec3 c=mix(c2*.5,c1,pow(y,.4))+estrelas(rd,.8)*smoothstep(.15,.5,y);
  float s=smoothstep(.975,.977,dot(rd,sol))*step(.35,fract(rd.y*45.)+smoothstep(.08,.2,rd.y));
  c=mix(c,mix(vec3(1,.2,.6),vec3(1,.85,.3),smoothstep(.0,.25,rd.y)),s);
  if(rd.y<0.){ vec2 p=rd.xz*(1.5/-rd.y); vec2 g=abs(fract(p)-.5);
    c=c1*.3+c2*smoothstep(.45,.5,max(g.x,g.y))*exp(-length(p)*.07); }
  return c; }
vec3 fundomar(vec3 rd){
  vec3 c=mix(c1*.4,c2*.55,smoothstep(-.3,1.,rd.y));
  float raio=fbm(vec3(atan(rd.x,rd.z)*9.,rd.y*.6,2.));
  c+=c2*smoothstep(.5,.8,raio)*smoothstep(-.1,.8,rd.y)*.6;
  float chao=-.22+fbm(vec3(rd.x*5.,0.,rd.z*5.))*.2;
  if(rd.y<chao) c=mix(vec3(.01,.03,.05),vec3(.08,.12,.12),fbm(rd*14.))+c2*.06;
  return c; }

// ---------- cidade ----------
float predio(vec2 i){ if(length(i)<1.5) return 1.0; float a=h1(vec3(i,3.)); return 2.+a*a*13.*(.5+.5*h1(vec3(i,8.))) + (h1(vec3(i,5.))>.93?9.:0.); }
struct Bate { float t; vec3 n; vec2 cel; };
Bate grade(vec3 ro, vec3 rd){
  vec2 cel=floor(ro.xz/3.), passo=sign(rd.xz), inv=1./max(abs(rd.xz),vec2(1e-4));
  vec2 prox=(passo*(cel*3.-ro.xz)+passo*1.5+1.5)*inv;
  for(int i=0;i<90;i++){
    vec2 centro=cel*3.+1.5; float H=predio(cel), L=.95;
    vec3 mn=vec3(centro.x-L,-6.,centro.y-L), mx=vec3(centro.x+L,H,centro.y+L);
    vec3 m=1./(rd+1e-5), a=(mn-ro)*m, b=(mx-ro)*m, lo=min(a,b), hi=max(a,b);
    float tn=max(max(lo.x,lo.y),lo.z), tf=min(min(hi.x,hi.y),hi.z);
    if(tf>max(tn,0.) && tn>0.){ vec3 n = tn==lo.x? vec3(-passo.x,0,0) : tn==lo.y? vec3(0,1,0) : vec3(0,0,-passo.y);
      return Bate(tn,n,cel); }
    if(prox.x<prox.y){ prox.x+=3.*inv.x; cel.x+=passo.x; } else { prox.y+=3.*inv.y; cel.y+=passo.y; } }
  return Bate(-1.,vec3(0),vec2(0)); }
vec3 neonCeu(vec3 rd){
  float y=max(rd.y,0.);
  vec3 c=mix(c2*.42+vec3(0,0,.12), c1*.6, pow(y,.38));
  c+=estrelas(rd,.7)*smoothstep(.1,.4,y);
  vec3 lua=normalize(vec3(.3,.34,-.89)); float d=max(dot(rd,lua),0.);
  c+=vec3(1,.55,.85)*(pow(d,300.)*.5) + vec3(1,.82,.9)*smoothstep(.9988,.9991,d)*(.75+.5*fbm(rd*60.));
  c+=c2*.25*smoothstep(.5,.8,fbm(vec3(rd.xz/(y+.25)*1.5,9.)))*(1.-y);
  return c; }
vec3 predios(vec3 ro, vec3 rd, out float dist){
  Bate b=grade(ro,rd); dist=b.t;
  if(b.t<0.) return neonCeu(rd);
  vec3 p=ro+rd*b.t; vec3 sinal = h1(vec3(b.cel,21.))>.5 ? c2 : vec3(.15,.85,1.);
  vec3 c=vec3(.012,.01,.028);
  if(b.n.y<.5){ float u=abs(b.n.x)>.5? p.z : p.x;
    vec2 j=vec2(u*4.2, p.y*3.1), i=floor(j), f=fract(j);
    float janela=step(.22,f.x)*step(.28,f.y);
    float acesa=step(.66,h1(vec3(i,b.cel.x*31.+b.cel.y)));
    vec3 cj=mix(vec3(1,.72,.38), vec3(.5,.8,1), step(.6,h1(vec3(i.yx,b.cel.y))));
    c+=cj*janela*acesa*(.55+.45*h1(vec3(i,2.)))*.85 + c2*janela*(1.-acesa)*.025;
    c+=sinal*smoothstep(.09,.0,abs(p.y-predio(b.cel)+.12))*1.6;
    float ql=abs(fract(u/3.)-.5);
    if(h1(vec3(b.cel,33.))>.62) c+=sinal*smoothstep(.035,.0,abs(ql-.3))*step(1.5,p.y)*1.3; }
  else c+=c2*.04;
  return mix(c, neonCeu(vec3(rd.x,.04,rd.z))*.75, 1.-exp(-b.t*.017)); }
vec3 cidade(vec3 rd){
  vec3 ro=vec3(1.5,5.2,1.5); float d;
  vec3 c=predios(ro,rd,d);
  if(rd.y<0.){ float tc=(ro.y+1.)/-rd.y;
    if(d<0. || tc<d){ vec3 p=ro+rd*tc; vec3 r=reflect(rd,normalize(vec3((fbm(p*2.)-.5)*.06,1,(fbm(p*2.+5.)-.5)*.06))); float d2;
      vec3 refl=predios(p+vec3(0,.01,0),r,d2);
      vec2 g=abs(fract(p.xz/3.)-.5);
      float linha=smoothstep(.455,.475,max(g.x,g.y))*smoothstep(.5,.48,max(g.x,g.y));
      float molhado=smoothstep(.4,.62,fbm(vec3(p.xz*.45,2.)));
      c=vec3(.012,.01,.022)+refl*(.18+.55*molhado)+c2*linha*.9*exp(-tc*.03);
      c=mix(c, neonCeu(vec3(rd.x,.04,rd.z))*.75, 1.-exp(-tc*.017)); } }
  return c; }

void main(){
  float az=(uv.x-.5)*2.*PI, el=(uv.y-.5)*PI;
  vec3 rd=vec3(cos(el)*sin(az), sin(el), -cos(el)*cos(az));
  vec3 c = cena==7? synth(rd) : cena==8? fundomar(rd) : cena==0? espaco(rd) : cena==1? cidade(rd) : cena==3? aurora(rd) : cena==4? oceano(rd) : paisagem(rd);
  if(any(isnan(c))||any(isinf(c))) c=mix(c1*.6, c2*.5, smoothstep(-.3,.1,rd.y));
  c=max(c,0.);
  c=mix(c, 1.-exp(-c*1.0), smoothstep(.6,1.4,max(c.r,max(c.g,c.b))));   // realces sem estourar
  c=pow(c,vec3(.95));
  c+=(h1(vec3(gl_FragCoord.xy,1.))-.5)/255.;
  o=vec4(clamp(c,0.,1.),1); }"""

VS = """#version 330
uniform mat4 mvp; in vec3 pos; out vec3 d;
void main(){ d=pos; gl_Position=mvp*vec4(pos*80.0,1); }"""

FS = """#version 330
in vec3 d; out vec4 o; uniform sampler2D atual, antes; uniform float tempo, mistura, giroA, giroB; uniform int cenaA;
vec2 uvDe(vec3 v, float giro){ return vec2(atan(v.x,-v.z)/6.2831853+.5+giro, asin(clamp(v.y,-1.,1.))/3.14159265+.5); }
float h2(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
float h(vec3 p){ return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453); }
vec3 mar(vec3 v){
  float t=2.4/max(-v.y,.002); vec2 p=v.xz*t, g=vec2(0), q=p; float h=0., a=.22, f=.55, ang=.3;
  for(int i=0;i<8;i++){ vec2 dir=vec2(sin(ang),cos(ang)); float longe=exp(-t*f*.012);
    float x=dot(q,dir)*f+tempo*sqrt(9.8*f)*.55, e=exp(sin(x)-1.);
    h+=a*e*longe; g+=dir*(a*f*e*cos(x))*longe; q-=dir*e*cos(x)*a*.5; a*=.72; f*=1.38; ang+=2.4; }
  vec3 n=normalize(vec3(-g.x,1.,-g.y)), r=reflect(v,n); r.y=abs(r.y)+.004;
  vec3 sol=normalize(vec3(.12,.13,-.98)), ceu=textureLod(atual,uvDe(r,0.),0.).rgb;
  float fres=.04+.96*pow(clamp(1.-dot(n,-v),0.,1.),5.);
  vec3 agua=vec3(.005,.045,.085)+vec3(0.,.11,.12)*h*max(dot(n,sol)+.4,0.);
  vec3 c=mix(agua,ceu,clamp(fres,0.,.92));
  c+=vec3(1.,.72,.45)*pow(max(dot(r,sol),0.),220.)*1.6;
  float ruido2=h2(floor(p*14.+tempo*.6));
  c=mix(c,vec3(.82,.86,.92),smoothstep(.52,.72,h)*(.25+.35*ruido2)*exp(-t*.04));
  vec3 horizonte=textureLod(atual,uvDe(normalize(vec3(v.x,.01,v.z)),0.),0.).rgb;
  return mix(c,horizonte,1.-exp(-t*.008)); }
void main(){ vec3 v=normalize(d);
  vec3 c=textureLod(atual,uvDe(v,giroA),0.).rgb;
  if(cenaA==4 && v.y<-.002) c=mar(v);
  if(mistura<1.) c=mix(textureLod(antes,uvDe(v,giroB),0.).rgb, c, mistura);
  if(cenaA==0||cenaA==3||cenaA==5){            // estrelas piscando de leve
    float brilho=max(c.r,max(c.g,c.b));
    c*=1.+.35*smoothstep(.45,.85,brilho)*sin(tempo*2.5+h(floor(v*260.))*30.)*step(h(floor(v*60.)),.5); }
  float az=atan(v.x,-v.z), el=asin(clamp(v.y,-1.,1.));
  for(int i=0;i<5;i++){ float k=float(i), ciclo=tempo/(9.+k*3.)+k*.37, n=floor(ciclo), f=fract(ciclo)*2.2;
    float r=h2(vec2(n,k)); if(f>1. || r<.35) continue;
    float x=mod(az-(r*6.28+(r>.67?1.:-1.)*f*3.)+3.14159,6.28318)-3.14159, sinal=r>.67?1.:-1.;
    if(cenaA==1){ float y=el-.18-h2(vec2(k,n))*.4;          // carros voadores
      float farol=exp(-(x*x*2500.+y*y*9000.)), rastro=step(x*sinal,0.)*exp(x*sinal*14.-y*y*40000.);
      c+=vec3(.6,.9,1.)*farol*2.+vec3(1.,.2,.5)*rastro; }
    if((cenaA==0||cenaA==3||cenaA==5||cenaA==7) && f<.25){   // estrela cadente
      float y=el-.5-h2(vec2(k,n))*.4+f*.6;
      c+=vec3(1.)*exp(-y*y*30000.-x*x*60.); } }
  o=vec4(c,1); }"""


def reserva(tema, w, h):
    y = np.linspace(0, 1, h)[:, None]           # 0 = embaixo, 1 = alto
    c1, c2 = np.array(tema[1]), np.array(tema[2])
    cor = np.where(y < .5, c1*.4 + (c2*.6 - c1*.4)*(y*2), c2 + (c1 - c2)*(y*2 - 1))
    return np.repeat((cor*255).astype("u1")[:, None, :], w, axis=1).tobytes()


class Ambiente:
    """Gera (uma vez) e guarda a textura 360 graus do fundo."""

    def __init__(self, gl, quad_vertices, largura=4096):
        self.gl = gl
        self.tam = (min(largura, gl.info["GL_MAX_TEXTURE_SIZE"]),) * 2
        self.tam = (self.tam[0], self.tam[0] // 2)
        self.prog = gl.program(vertex_shader=VS_ASSAR, fragment_shader=FS_ASSAR)
        self.quad = gl.simple_vertex_array(self.prog, gl.buffer(quad_vertices), "pos")
        self.cache = {}

    def textura(self, tema, progresso=None):
        if tema in self.cache:
            return self.cache[tema]
        gl, (w, h) = self.gl, self.tam
        tex = gl.texture((w, h), 3)
        fbo = gl.framebuffer(tex)
        fbo.use()
        gl.disable(moderngl.DEPTH_TEST | moderngl.BLEND)
        for nome, valor in (("cena", tema[0]), ("c1", tema[1]), ("c2", tema[2])):
            if nome in self.prog:
                self.prog[nome].value = valor
        nx, ny = 8, 8          # em blocos: placas fracas não travam
        for n in range(nx * ny):
            i, j = n % nx, n // nx
            fbo.scissor = (i * w // nx, j * h // ny, w // nx, h // ny)
            self.quad.render(moderngl.TRIANGLE_STRIP)
            gl.finish()
            if progresso and n % 4 == 3:
                progresso((n + 1) / (nx * ny))
                fbo.use()
        fbo.scissor = None
        if np.frombuffer(fbo.read(), "u1")[: w * h * 3 // 2].mean() < 4 and tema[0] == 4:
            tex.write(reserva(tema, w, h))      # água preta: usa um degradê
        fbo.release()
        tex.repeat_x, tex.repeat_y = True, False
        tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        while len(self.cache) >= 3:
            self.cache.pop(next(iter(self.cache))).release()
        self.cache[tema] = tex
        return tex
