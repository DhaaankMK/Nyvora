# Nyvora Hub

Central de VR para PC usada com um celular como headset (testada com óculos no estilo Shinecon G10). Feito por **DhaaankMK**.

## Recursos

- Tela dividida com correção de lente e movimento da cabeça pelo celular
- Três telas flutuantes, ajustáveis em posição, tamanho e distância
- Ambientes 3D com som próprio e Faixas 1 a 6
- Store dos mods de Mobile VR (Minecraft e Bonelab)
- Navegador, arquivos, terminal interno e outros aplicativos
- Modo Cinema e Player 360 para vídeos do PC
- Mini-jogos: Caça-estrelas, Dino do Nyvi e Defesa 360

## Requisitos

- Windows 10 ou 11 (64 bits)
- App Nyvora no celular, na mesma rede do PC
- [Sunshine](https://github.com/LizardByte/Sunshine) no PC e [Moonlight](https://moonlight-stream.org) no celular, para a imagem

## Como usar

**Pelo executável:** baixe o `Nyvora-1.0-Windows.zip` em *Releases*, extraia tudo e abra `Nyvora.exe`.

**Pelo código:** instale o Python 3.13 (64 bits) e rode, dentro da pasta:

    py -3.13 Nyvora.py

Na primeira vez ele baixa as dependências.

## Conectar o celular

1. Abra o Sunshine no PC e adicione o PC no Moonlight.
2. Abra o Nyvora e transmita a tela pelo Moonlight.
3. No app Nyvora, conecte ao PC. Se ele não aparecer, libere a porta **UDP 4242** no firewall.

## Controles

| Tecla | Função |
|---|---|
| F5 | Centraliza a visão |
| F8 | Traz as telas para onde você está olhando |
| F7 | Restaura a lente |
| Ctrl+Alt + setas | Move a tela |
| Ctrl+Alt + `+` / `-` | Tamanho da tela |
| Ctrl+Alt + PgUp / PgDn | Distância das telas |
| Ctrl+Alt + D / 0 | Solta a tela / restaura tudo |
| Botão direito + arrastar | Olhar em volta sem o celular |
| Esc | Voltar |

## Compilar

    py -3.13 build_exe.py

O resultado fica em `dist/Nyvora`.

## Licença

Veja o arquivo [LICENSE](LICENSE). Bibliotecas de terceiros mantêm as próprias licenças.

Projeto independente, sem vínculo com os criadores dos jogos.
