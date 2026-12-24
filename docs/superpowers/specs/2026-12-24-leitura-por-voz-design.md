# Leitura por voz dos cantos — desenho

Data: 24/12/2026. Estado: aprovado.

## Intenção

Ouvir um canto enquanto se lê, com controle fácil: tocar tudo ou parte por parte, pausar, retomar de onde parou e saltar para frente e para trás. Leitura do motivo (suposição): acompanhar e entender melhor o texto, ou ouvir sem ficar preso à tela.

## Objetivos

- Botão "Ascolta" na página do canto, que abre uma barra fixa no rodapé com anterior, tocar/pausar, próximo, velocidade, modo e fechar.
- A barra mostra o canto e o trecho atual (ex.: "Canto I · terzina 4 di 46").
- O que é lido segue a vista na tela:

| Vista | Trecho (unidade de avanço) |
|---|---|
| Testo | uma terzina |
| Parafrasi | um parágrafo de paráfrase |
| Affiancati | as terzine de um bloco e, em seguida, o parágrafo correspondente |
| Riassunto | um bloco do resumo |

- Modo "Tutto": toca em sequência. Modo "A passi": lê um trecho e espera o toque.
- O trecho falado fica destacado e a página rola até ele.
- Com a barra aberta, tocar num trecho começa a leitura dali.
- Retomada a partir do início do trecho onde parou, mesmo depois de fechar o site.
- Ao fim do canto, a leitura para e oferece o canto seguinte.
- Interface em italiano, como o resto do site; funciona no celular e no computador.

## Fora do escopo

- Áudio com a tela bloqueada ou em segundo plano.
- Vozes neurais geradas antes, gravações humanas, download de áudio.
- Áudio nas páginas que não são de canto (letture, citazioni, jogo).

## O que seria um fracasso

- A voz ler números de verso, ícones, marcas de nota ou rótulos da interface.
- Os controles mudarem o funcionamento da leitura sem áudio.
- A leitura continuar depois de sair do canto.

## Restrições

- Site estático, que abre com duplo clique: sem servidor, sem bibliotecas novas, sem arquivos de áudio.
- Voz do navegador (`speechSynthesis`), em italiano. A qualidade varia com o aparelho.

## Caminhos considerados

- **A. Voz do navegador (escolhido):** grátis, sem arquivos, vale para todos os cantos já publicados. Contra: qualidade desigual e, em geral, não toca com a tela bloqueada.
- **B. Áudios neurais gerados antes:** voz melhor e toca bloqueado. Contra: serviço de voz, geração e hospedagem de milhares de arquivos.
- **C. Gravações humanas:** descartado pelo trabalho de sincronização.

O Enzo escolheu A por ser o mais simples.

## Decisões minhas (para revisar)

- O texto falado vem dos dados do canto, não do HTML da tela.
- A voz fica num módulo separado dos controles, para permitir trocar por B no futuro.
- Pausar e continuar recomeça o trecho atual desde o início (a pausa nativa falha em alguns celulares).
- Trechos longos são enviados à voz frase por frase (alguns navegadores cortam falas longas).
- Posição, velocidade e modo ficam salvos só no aparelho, sem sincronizar com o perfil.
- A rolagem automática conta como leitura para o progresso, como a rolagem manual.
- Se houver mais de uma voz italiana, dá para escolher; se não houver nenhuma, o site avisa.

## A cargo de quem implementa

Visual da barra (seguindo o estilo do site), ícones e atalhos de teclado.
