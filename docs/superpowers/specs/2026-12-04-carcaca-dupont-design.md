# Carcaça multivias para jumpers DuPont 1 pino — projeto

> **Nomes trocados em 2026-12-28.** Este documento é anterior à troca: a "fêmea" daqui é hoje o macho (com a trava) e o "macho" daqui é hoje a fêmea (com o bocal).

Data: 2026-12-04. Estado: aguardando aprovação.

## Intenção

Agrupar jumpers DuPont avulsos em um conector único de 4 ou 5 vias, para ligar um
sensor ao microcontrolador por I2C em um protótipo vestível. As travas são o
requisito crítico: o conector não pode abrir nem soltar um fio durante o uso.

## Objetivos

- A carcaça cria o conector: cada jumper entra inteiro, com a capinha 1 pino
  original e o terminal dentro dela. Nada é desmontado.
- Quatro peças: macho 4 vias, fêmea 4 vias, macho 5 vias, fêmea 5 vias.
- Travas reversíveis, só por flexão do plástico (sem dobradiças).
- Impressão FDM em PLA, com tolerâncias parametrizadas.
- Modelagem no FreeCAD via MCP, arquivos em git.

## Fora do escopo

- Vedação contra água ou suor.
- Compatibilidade com famílias JST comerciais (só o estilo da trava).
- Remover o terminal metálico da capinha: o jumper entra inteiro.

## Falha mesmo "funcionando"

- Encaixar invertido (troca VCC e GND).
- Trava que fica flexionada quando fechada e afrouxa por fluência.
- Jumper que sai quando o fio é puxado.

## Premissas

| Item | Valor | Origem |
|---|---|---|
| Capinha DuPont | 2,5 × 2,5 × 14,0 mm | informado |
| Passo | 2,54 mm, sem paredes entre capinhas | aprovado |
| Pino macho exposto | 6,0 mm | **assumido, medir** |
| Diâmetro externo do fio | até 1,3 mm | **assumido, medir** |
| Bico / camada | 0,4 / 0,1 mm | confirmado; prioridade para resolução |

## Abordagens consideradas (trava macho–fêmea)

| Opção | Como solta | Troca |
|---|---|---|
| **A — braço único no topo (escolhida)** | polegar | compacta, estilo JST; precisa de abas contra enganchamento |
| B — dois braços laterais | pinça | menos soltura acidental; ~4 mm mais larga, chave à parte |
| C — A + cunha de segurança | tira a cunha e aperta | mais segura; peça extra e mais lenta |

Você escolheu a A.

## Eixos

X = largura (fileira de vias). Y = direção de acoplamento. Z = altura (trava em cima).

## Peças

### Carcaça fêmea (plugue; recebe os jumpers fêmea)

- Cavidade única: largura `N·2,54 + 0,20`, altura `2,5 + 0,25`.
- Parede lateral 1,2; teto 1,2; piso 1,0.
- Lábio frontal de 0,8 mm, avançando 0,45 mm em cima e embaixo, como batente da capinha.
- Linguetas no piso, uma por via: 2,04 mm de largura (fendas de 0,5), 1,0 de
  espessura, ~10 mm de braço, raiz à frente e ponta atrás. Gancho de 0,6 mm
  atrás da face traseira da capinha, com folga axial de 0,2. Rebaixo para unha na ponta. A face de retenção
  do gancho é inclinada 8° para a tração puxar a lingueta para dentro (folga axial
  no topo ~0,12 mm).
- Trava de acoplamento no topo: braço de 5 × 1,0 mm, raiz junto à face frontal,
  ~16 mm de comprimento. Gancho de 0,9 mm a 9 mm da raiz, rampa na frente e
  face de retenção vertical atrás. Área do polegar entre 12,5 e 16 mm. Vão de
  2,0 mm sob o braço, que também limita o excesso de curso.
- Abas laterais ao braço, contra enganchamento, só até a boca do bocal (12,8 mm).
  Ao lado da área do polegar não há abas, para não interferirem na soltura.
- Alívio de tração: laterais prolongadas 4 mm atrás, com entalhes para linha ou
  abraçadeira de 2,5 mm.

### Carcaça macho (bocal; recebe os jumpers macho)

- Mesma cavidade, lábio, linguetas e alívio de tração.
- Bocal de 12,5 mm à frente do lábio, parede 1,2, folga de 0,2 por lado sobre a fêmea.
  O plugue entra ~7 mm no bocal antes de tocar os pinos.
- Janela no teto para o gancho, com ~2,3 mm de material entre ela e a boca.
- Fundo plano no nível do bocal; as linguetas ficam 1,2 mm recuadas.

### Consequências da geometria

- Os dois lábios afastam as faces das capinhas em 1,6 mm: dos 6 mm de pino,
  ~4,4 mm entram no contato (3,8 mm no pior caso de folgas).
- Acoplado, o bocal limita o curso das linguetas da fêmea: uma segunda trava dos
  jumpers. Para remover um jumper, desacople antes.
- No pior caso (capinha encostada no teto), o gancho da lingueta cobre só
  0,35 mm da face traseira. O corpo de prova precisa confirmar essa retenção.

### Polaridade

O bocal segue o perfil em "T" do plugue (corpo largo embaixo, trava e abas mais
estreitas em cima), então não entra invertido. O ombro interno do bocal é
inclinado (45° ou mais) para imprimir sem suporte. Marca em relevo no pino 1 nas duas peças.

## Esforços estimados nas travas (viga em balanço, PLA E ≈ 3,5 GPa)

| Trava | Deflexão | Deformação na raiz | Força |
|---|---|---|---|
| Acoplamento, ao encaixar | 0,9 mm | ~1,7 % | ~5 N |
| Acoplamento, pelo polegar | 0,9 mm no gancho | ~1,4 % | menor |
| Lingueta de jumper | 0,7 mm | ~1,1 % | ~1,3 N |

Meta: até 2 %. Todas ficam relaxadas quando fechadas. São cálculos, não ensaios:
a vida em ciclos e a força de arrancamento só se confirmam na peça impressa.

## Tamanho estimado

Largura ~15,6 mm (4 vias) e ~18,1 mm (5 vias); altura ~11 mm; ~42 mm de
comprimento acoplado.

## Impressão

- Camada de 0,1 mm.
- Deitada, piso na mesa. As tensões de flexão ficam ao longo das camadas.
- Sob o braço da fêmea e sob as linguetas do macho: suporte do fatiador. Não há
  nervuras no modelo (decisão de 2026-12-07): elas impediam o movimento das travas.
- Chanfro de 0,3 mm nas arestas da mesa (compensa pé de elefante nas fendas).
- Corpo de prova antes das peças finais: três folgas laterais de cavidade (0,15 /
  0,25 / 0,35) com linguetas. A folga em altura fica em 0,25: acima disso a
  lingueta retém menos que 0,35 mm.

## Arquivos

- `cad/` — um `.FCStd` por peça e variante, dimensionado por planilha (`N`,
  passo, folgas, paredes, travas).
- `cad/scripts/` — scripts Python que constroem o modelo, para o histórico em texto.
- `stl/` — exportação final.

## Estágios (aprovação sua ao fim de cada um)

1. Sketches das vistas críticas: face de acoplamento (XZ) e cortes pelas duas travas (YZ).
2. Blocking: volumes externos.
3. Cavidades, lábio e bocal.
4. Travas.
5. Polaridade, alívio de tração, tolerâncias e corpo de prova.
6. Variante de 5 vias, verificação e STL.

## Verificação

- Sólidos válidos; sketches totalmente restritos.
- Na posição acoplada, interferência nula entre macho e fêmea.
- Sobreposição positiva entre gancho e janela, e entre gancho e capinha no pior caso de folga.
- Inserção invertida gera interferência.
- Trocar `N` de 4 para 5 recalcula sem erro.

## Decisões deixadas para a execução

- Subagentes (autorizados) para os sketches: um por estágio, em sequência, porque
  o FreeCAD é uma instância única. O orquestrador confere antes de mostrar a você.
- Raios de raiz, ângulos de rampa e formato dos entalhes.
