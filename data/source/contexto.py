# Devolve o OpenGL ao pygame depois que o Qt trabalha - Feito por DhaaankMK
import ctypes, sys

def guardar():
    if sys.platform == "win32":
        lib, nomes = ctypes.windll.opengl32, ("wglGetCurrentDC", "wglGetCurrentContext")
    else:
        lib, nomes = ctypes.CDLL("libGL.so.1"), ("glXGetCurrentDisplay", "glXGetCurrentDrawable", "glXGetCurrentContext")
    valores = []
    for n in nomes:
        f = getattr(lib, n)
        f.restype = ctypes.c_void_p
        valores.append(ctypes.c_void_p(f()))
    troca = lib.wglMakeCurrent if sys.platform == "win32" else lib.glXMakeCurrent
    return lambda: troca(*valores)
