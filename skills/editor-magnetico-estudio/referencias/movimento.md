# Padrão de movimento e acabamento (Polir)

Regras para todo motion do Editor Magnético Pro parecer feito por um motion designer, e não "gerado". Valem para templates novos, cenas sob medida e ajustes. Inspiradas nas boas práticas de interface (curvas do Emil Kowalski, o "polish" do Impeccable, o "gosto" da Taste Skill), adaptadas para vídeo vertical a 30 fps.

## 0. Linguagem de movimento única (vale para o vídeo inteiro; teste A/B de 21/12/2026)
Um vídeo = uma linguagem. Escolha no começo e não misture:
- **Duas curvas só:** entrada `expo.out` (chega rápido e assenta), saída `power3.in` (acelera para sair). Câmera e trocas de painel: `power3.inOut`. Sem quique/elástico, a não ser num único elemento de marca.
- **Unidade de tempo de 0,4 s:** toda duração e todo atraso é múltiplo de 0,4 s (0,4 · 0,8 · 1,2). Escalonamento entre itens: 0,08–0,12 s.
- **Um só momento "uau" por vídeo:** o resultado/virada principal (ex.: "explodiu") ganha o maior movimento e o único impacto sonoro; antes dele, 1–2 s de silêncio de efeitos. Nos outros momentos, movimento contido.
- **Uma fonte só**, variando peso e tamanho (Inter 500–900). No `r02`: `fonte:'uma'`. Serifa itálica só se a pessoa pedir ou o estilo exigir.
- **Legenda sem "pop" por palavra** quando o painel já está movimentado (`legenda:'seca'` no `r02`).

## 0b. Tempo da fala (regras do talking-head-b-roll)
- A **estrutura** (cartão, lista, eixo do gráfico) entra **0,2 s (6 quadros) antes** da palavra que ela ilustra.
- O **fato** (número, nome, item) aparece **no segundo exato** em que é dito. Contador termina no número falado (`tNum` no `saldo` do `r02`), nunca subindo depois que a pessoa já disse o valor.
- O **resultado/conclusão** só entra **depois** de ser dito. Nada revela o que vem antes da fala: o cabeçalho do `r02` escreve cada palavra no tempo em que ela é falada (padrão `cabecalho:'fala'`).
- Itens de lista: um tempo por item (`itens[i].t` em `lista`/`contas`, `tempos[i]` em `aceita`), tirado da transcrição, no lugar de `passo` fixo.
- O `escolher_motions.py` já marca a entrada 0,2 s antes da palavra-gatilho.

## 1. Curvas (easing)
O motor já tem as curvas em `motor3d.js`: `e5`/`e3` (entra e sai suave), `sp(t, rigidez, amortecimento)` (mola) e `K([...])` (quadros-chave).

| Movimento | Curva | Por quê |
|---|---|---|
| Algo **entrando** (texto, cartão, foto) | começa rápido e freia: saída suave (`1-(1-x)^5`) ou mola `sp(t, 13–24, .55–.72)` | o olho vê o objeto já chegando; parece decidido |
| Algo **saindo** | começa devagar e acelera (`x^3`), **mais curto que a entrada** (60–70% do tempo) | a saída não pode roubar a atenção da próxima coisa |
| Algo **mudando de lugar na tela** (zoom de câmera, janela que cresce) | suave nas duas pontas (`e3`/`e5` simétrico) | começou e terminou parado |
| Movimento **constante** (giro de fundo, feixe de luz, rolagem, partículas) | linear | velocidade fixa não pode "respirar" |
| **Impacto** (carimbo, número que bate, selo) | mola com amortecimento .4–.5 e começo grande (escala 1.8–2.2 → 1) | o único lugar com quique visível |

Nunca:
- entrada que começa devagar (parece travada);
- mola com quique em todo lugar (o quique é reservado para impacto, no máximo 1 por cena);
- duas coisas grandes animando ao mesmo tempo sem escalonar.

## 2. Tempos (a 30 fps)
| Elemento | Duração da entrada |
|---|---|
| ícone, selo, chip, número pequeno | 0,25–0,35 s |
| frase / título | 0,35–0,5 s |
| cartão, foto, janela de vídeo | 0,45–0,6 s |
| troca de cena | 0,35–0,5 s (com faixa de luz ou flash curto no corte) |
| escalonamento entre itens de uma lista | 0,06–0,12 s entre um e outro, ou no tempo exato da palavra falada |

Outros tempos:
- **Leitura:** todo texto fica parado e nítido pelo menos 1,2 s, mais ~0,25 s por palavra a partir da 4ª.
- **Câmera viva:** deriva de no máximo 10–12 px e ±0,6°. "Soco" de zoom de até 7%, só nos momentos fortes da fala (número, carimbo, virada), decaindo em ~0,4 s.
- **Desfoque de movimento:** sempre renderize com subquadros (`SUB=2` ou mais no `render3d.js`).

## 3. Tipografia
- **No máximo 2 famílias:** Manrope (texto) + Instrument Serif itálica (palavra de destaque). A serifada só em 1–3 palavras por cena.
- **Escala de tamanhos (1080×1920):**
  - rótulo em caixa alta: 28–36 px, espaçamento .14–.34em;
  - texto de apoio: 40–60 px;
  - título: 84–130 px;
  - número herói: 150–230 px.
  - Nada abaixo de 24 px.
- **Títulos grandes:** espaçamento negativo (-.03 a -.05em) e altura de linha 1–1.1.
- **Quebras de linha:** nunca deixe uma palavra sozinha na última linha. Quebre à mão (`<br>`) ou use `white-space:nowrap` no trecho que não pode separar (ex.: "US$ 5 mil", "A SUA AGORA ✓").
- **Cor do texto:**
  - sobre vídeo, foto ou fundo: branco/marfim com sombra, ou dourado/cor de destaque;
  - texto escuro só dentro de caixinha ou selo com fundo próprio (regra da casa: nunca texto preto solto sobre o vídeo).

## 4. Cor e espaço
- **Proporção de cores:** fundo/neutros 60%, cor da marca 30%, destaque 10% (a cor de destaque marca só o que importa: número, palavra-chave, CTA).
- **Margens e espaços:**
  - margens laterais de 70–110 px;
  - espaços entre blocos em múltiplos de 8 px (16, 24, 40, 64);
  - um mesmo tipo de elemento sempre com o mesmo raio de borda.
- **Zona segura do Reels:** nada importante nos 250 px de cima, nos 420 px de baixo e na coluna de 160 px da direita a partir de y≈1000.

## 5. Polir: a revisão automática (antes de toda prévia)
Toda página de motion que vai virar vídeo passa pelo Polir antes da prévia:

```
node studio/motor/polir.js <pagina.html> ["tema=...&formato=..."] --fotos <projeto>/polir
```

Ele percorre o vídeo inteiro a cada 0,25 s e lista, com o segundo exato:
- **ERRO** (corrija sempre):
  - texto saindo da tela;
  - texto cortado por uma moldura (janela, cartão);
  - texto escuro solto sobre o fundo.
- **aviso** (corrija ou decida conscientemente):
  - texto nas zonas dos botões e da legenda do Reels;
  - pedacinho sozinho na última linha;
  - textos encavalados;
  - letra menor que 24 px.

Funcionamento:
- **Só conta o que fica na tela pelo menos 0,5 s.** Entradas, saídas e deslizes rápidos não viram alarme falso.
- **Fotos:** com `--fotos`, salva um quadro de cada problema com o texto marcado em vermelho e uma `folha.jpg`. Olhe a folha.
- **Código de saída:** sai com código 1 se houver ERRO. Não mostre a prévia com ERRO.
- **Elementos decorativos:** para tirar da revisão um elemento de propósito (marca d’água, @ fixo no topo), marque com `data-polir="ignorar"`. Numa moldura que corta o texto de propósito (efeito de fatias), use `data-polir="corte"`.
- **Zona segura:** é ajustável por variável de ambiente (`ZS_TOPO`, `ZS_BAIXO`, `ZS_DIR`, `ZS_DIR_DE`).

Depois do Polir, confira ainda a folha de contato (`quadros.js`) para o que só o olho vê:
- ritmo;
- se a imagem certa cai na palavra certa;
- rosto coberto;
- se o vídeo "respira".
