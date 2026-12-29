# Terminal do Nyvora (só comandos internos, nada vai para o Windows) - Feito por DhaaankMK
import socket, threading
import servicos as sv, temas, plugins, atualizar, telas

COMANDOS = {}

def comando(nome, ajuda):
    def registrar(f):
        COMANDOS[nome] = (f, ajuda)
        return f
    return registrar

@comando("help", "lista os comandos")
def _help(args, escrever):
    return "\n".join(f"{n:<10} {a}" for n, (_, a) in COMANDOS.items()) + "\nclear      limpa a tela"

@comando("version", "versão do Nyvora")
def _versao(args, escrever):
    return atualizar.VERSAO

@comando("theme", "theme [nome]: lista ou troca o ambiente")
def _tema(args, escrever):
    todos = {**temas.TEMAS, **plugins.fundos}
    nome = next((n for n in todos if n.lower() == " ".join(args).lower()), None)
    if not nome:
        return ", ".join(todos)
    sv.cfg["tema"] = nome
    return "Ambiente: " + nome

@comando("track", "track <1-6|auto>: escolhe a faixa")
def _faixa(args, escrever):
    if args[:1] not in ([x] for x in ("1", "2", "3", "4", "5", "6", "auto")):
        return "uso: track <1-6|auto>"
    sv.cfg["faixa"] = "" if args[0] == "auto" else f"faixa_{args[0]}.mp3"
    sv.tocar_musica()
    return "ok"

@comando("volume", "volume <music|fx> <0-10>")
def _volume(args, escrever):
    if len(args) != 2 or args[0] not in ("music", "fx") or not args[1].isdigit():
        return "uso: volume <music|fx> <0-10>"
    sv.cfg["musica" if args[0] == "music" else "efeitos"] = min(10, int(args[1])) / 10
    if args[0] == "music":
        import pygame
        pygame.mixer.music.set_volume(sv.cfg["musica"])
    return "ok"

@comando("screens", "screens reset: volta as 3 telas ao padrão")
def _telas(args, escrever):
    if args != ["reset"]:
        return "Ctrl+Alt: setas movem, +/- tamanho, PgUp/PgDn distância, D solta, 0 reinicia"
    telas.reiniciar(sv.cfg)
    return "ok"

@comando("ip", "IP deste PC na rede")
def _ip(args, escrever):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "sem rede"
    finally:
        s.close()

@comando("update", "procura atualização")
def _update(args, escrever):
    def tarefa():
        try:
            escrever(atualizar.atualizar())
        except Exception as e:
            escrever(f"Falhou: {e}")
    threading.Thread(target=tarefa, daemon=True).start()
    return "Verificando..."

def executar(linha, escrever):
    nome, *args = linha.split() or [""]
    if not nome:
        return ""
    if nome not in COMANDOS:
        return f"{nome}: comando não encontrado (digite help)"
    r = COMANDOS[nome][0](args, escrever)
    sv.salvar_cfg()
    return r
