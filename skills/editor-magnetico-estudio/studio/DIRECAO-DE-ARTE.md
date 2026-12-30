# Direção de arte no motion (padrão do Editor Magnético Pro)

O que separa motion "com cara de IA" de motion com direção de arte: nomear e aplicar o **mecanismo exato**.
Estes 12 mecanismos valem para todo motion do Editor Magnético Pro. O template `m30-conceito-cartao` (tema `noite-amarelo`)
mostra todos juntos; use como régua de qualidade.

| # | Mecanismo | Como aplicar aqui |
|---|---|---|
| 1 | **Easing** | Nada linear. Molas (`sp(t, rigidez, amortecimento)`) ou curvas `e3`/`e5`: acelera e freia. |
| 2 | **Motion blur** | Desfoque proporcional à velocidade: forte na entrada rápida, zero quando para. O render já mistura subquadros (`SUB`). |
| 3 | **Pullback** | A câmera começa colada no detalhe (escala 2–2,5x) e recua revelando o contexto, com respiro. |
| 4 | **Parallax** | Camadas em velocidades diferentes: fundo 0,35x, meio 0,7x, frente 1,25x (grade, poeira, partículas da frente). |
| 5 | **Match cut** | Entre cenas, a mesma forma (bola, barra, cartão) atravessa o corte no mesmo lugar e tamanho. |
| 6 | **Track matte** | A tipografia vira janela: a próxima cena aparece por dentro das letras. |
| 7 | **Wipe** | Uma cena varre a outra com direção clara, sem pausa morta. |
| 8 | **Glitch** | Só na virada (antes → depois), 2–4 quadros, sem carnaval. |
| 9 | **Mask reveal** | A palavra sobe de trás de uma linha (overflow escondido), com mola e blur vertical. |
| 10 | **Split text** | Legenda palavra por palavra no tempo da voz; a palavra-chave na cor, com sublinhado que desenha. |
| 11 | **Grain** | Grão fino (8–10%) por cima de tudo, trocando a cada quadro: tira o "plástico digital". |
| 12 | **Glow e som** | Uma cor só guia o olho (brilho atrás do foco, ponto, linha). Cada impacto pede um efeito sonoro curto (`assets/sfx`). |

**Visual da referência estudada (estilo "noite"):** fundo quase preto com grade de pontos, poeira e luz suave atrás do
foco; cartões de interface escuros com etiqueta em fonte monoespaçada e ponto na cor ("● TERMOS DE MOTION");
título grande em Inter 800 com letras juntas; círculo desenhado à mão em volta da palavra do título; legenda central.
Aprendemos a linguagem, não copiamos a arte: cores, textos, logo e ilustrações são sempre do Editor Magnético Pro ou da pessoa.

**Sequência de vários conceitos:** um m30 por conceito (4–6 s cada), mudando a `demo`; entre eles, corte seco ou wipe,
e mantenha a mesma luz e o mesmo lugar do cartão (match cut). Para vídeo com a pessoa falando, use `dividido`.
