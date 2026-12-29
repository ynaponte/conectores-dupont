# Conectores DuPont, versão 2 — projeto

Data: 2026-12-07; macho revisto em 2026-12-28 (seção "Revisão do macho", que vale sobre o
resto do documento no que toca ao macho). Estado: o macho revisto espera o teste de impressão;
a fêmea não imprime e será refeita em outra tarefa. Plano: `docs/superpowers/plans/2026-12-07-conectores-v2.md`
(medidas completas na seção "Geometry").

> **Nomes trocados em 2026-12-28.** Macho é a peça com a trava lateral, que entra no bocal;
> fêmea é a peça com o bocal. Até essa data os nomes estavam invertidos, e continuam invertidos
> nos documentos da V1, no plano da V2, nas imagens de `docs/sketches/` e na tag `v1`.

## Intenção

A V1 (tag `v1`) não imprime: a trava no topo e o teto da cavidade pedem suportes que
ficam presos dentro da peça. A V2 mantém o uso (agrupar jumpers DuPont para um I2C em um
protótipo vestível, travas críticas) e muda a geometria para imprimir bem.

## Abordagens consideradas

| Abordagem | Troca | Resultado |
|---|---|---|
| Trava no topo, sem as abas | muda pouco; ainda precisa de suporte sob o braço | não escolhida |
| **Trava lateral (lâmina)** | projeto novo desde os sketches; fácil de imprimir | **escolhida pelo usuário** |

## Revisão do macho (2026-12-28)

O teste de impressão mostrou as linguetas fundidas entre si e com as paredes, e as pontas
delas sem apoio. Decisões do usuário: imprimir o macho sobre a face da vista Base (Z 0), em
camadas de 0,2 mm, **sem nenhum suporte**; topo plano; sem tabs. A fêmea não mudou.

- **Topo:** saíram o degrau de polarização e a marca do pino 1. Contra a inversão fica só a
  trava: o macho invertido ainda entra no bocal atual, mas deslocado 2,6 a 3 mm de lado e sem
  travar; o usuário considera isso suficiente, porque os pinos não encaixam.
- **Fendas das linguetas:** 0,8 mm (eram 0,5). As externas terminam na parede da cavidade, sem
  ressalto sobre elas. Linguetas de 1,74 mm no centro e 1,44 mm nas pontas (eram 2,04).
- **Compensação da primeira camada, no CAD:** chanfro de 0,4 mm × 45° (duas camadas) nas bordas
  das linguetas (`slit_chf`) e nas bordas externas que entram no bocal (`bed_chf`).
- **Ponta das linguetas:** reta até a mesa, sem o degrau de unha. Soltar o jumper por trás.
- **Gancho da trava:** começa em Z 0,6 (`hook_z0`) e abre a 45° por baixo; encaixe total de
  Z 1,5 a 4,2 (2,7 mm).
- **Alturas em múltiplos de 0,2 mm:** cavidade 2,8, corpo 5,0, lábio 0,4. Folga vertical total
  no bocal 0,35 (era 0,40); retenção mínima do jumper na lingueta 0,30 (era 0,35).
- Só três lugares atravessam o vazio, como pontes: o teto da cavidade e o lábio (10,4 mm) e os
  entalhes de baixo da abraçadeira (2,6 mm). `checks.bed_print_check` fatia a peça a cada
  0,2 mm e recusa qualquer outro balanço além de 45°.
- Os valores próprios do macho estão em `MALE` e `MALE_EXTRA` (`params.py`).

## Decisões do usuário

- Trava lateral no macho. Soltura acidental não é preocupação.
- Impressão **de lado**, sobre a face −X (pino 1 para baixo). Confirmado para a fêmea; para o
  macho, provável, a confirmar. O modelo, os sketches e os arquivos do FreeCAD **não** são
  girados. (Substitui o giro de 45° da primeira versão deste documento.)
- 5 tabs destacáveis por fenda das linguetas, normais ao comprimento: 4 igualmente
  espaçadas e 1 na ponta, construídas como as aletas de suporte do usuário: soltas, sem tocar a peça,
  com 0,1 mm de folga em cima e embaixo, 1,0 mm de parede.
- Os demais suportes ficam fora do CAD; o usuário os adiciona na preparação da impressão.
- Fenda da trava: suporte do fatiador. Aderência: brim.
- Janela da trava com margem própria em Z: `win_clr_z` = `clr_mate` + 0,25 = 0,45 em volta do
  gancho (janela Z 0,35 a 4,60). O macho tem ±0,20 de jogo em Z no bocal; sobram 0,25 para a
  tolerância de impressão.
- Desenvolvimento com subagentes, com parada para aprovação ao fim de cada tarefa.
- Só 4 vias.

## Decisões do construtor (aprovadas no plano)

- Linguetas de 1,0 mm nas duas peças, como na V1.
- Tabs nas 5 fendas, em um corpo separado (`Tabs`) em cada arquivo. Nas 2 fendas das pontas
  têm 0,8 mm em Z em vez de 1,0: ali as paredes laterais avançam 0,15 mm sobre a fenda, acima
  (e, na fêmea, abaixo) da espessura da lingueta, e uma tab de 1,0 encostaria nelas.
- Fêmea: traseira alargada até a face externa do bocal no lado −X; sem saia sob a parede +X.
- Polarização por degrau no teto do macho e no teto do bocal (mais alto do lado da trava), que
  não depende da lâmina. Um canal no teto foi descartado quando a peça seria impressa a 45°.
- Sem chanfros de mesa e sem corpos de prova.
- Aceito pelo usuário: ressalto onde a fenda externa +X passa da parede da cavidade
  (X = `W_cav`/2, Z 1,0, nas duas peças): 0,075 a 0,175 mm para `clr_x` 0,35 a 0,15
  (0,15 mm com 0,20). Sem mudar a geometria.

## Falha mesmo "funcionando"

- Macho trava invertido (troca VCC e GND).
- Tab que gruda e não sai, ou lingueta que não flete depois de tirá-la.

## Medidas finais (medidas no modelo, `clr_x` 0,20)

| Peça | X (largura) | Y (comprimento) | Z (altura) | Volume |
|---|---|---|---|---|
| Macho | 19,36 | 23,60 | 5,00 | 781,6 mm³ |
| Fêmea | 18,36 | 35,00 | 8,95 | 1798,5 mm³ |
| Acopladas | 20,76 | 44,60 | 8,95 | |

- Trava: sobreposição do gancho 0,70; folga axial 0,20; janela da fêmea Y 9,0 a 11,7, Z 0,35 a 4,60.
- Tabs (só na fêmea): 25, 1,0 (Y) × 1,0 (Z) × 0,3 (X, a altura na impressão), 0,1 mm das duas
  faces da fenda de 0,5; nas fendas das pontas, 0,8 em Z. Centradas a 7,3, 9,6, 11,9, 14,2 e
  15,9 mm da face de acoplamento (a da ponta termina 0,1 mm antes do fim da lingueta). Volumes da tabela: só a peça, sem as tabs.
- Arquivos: `stl/dupont_4v_male.stl`, só a peça, com a face de impressão em Z 0;
  `stl/dupont_4v_female.stl`, na orientação do modelo, com a peça e as 25 tabs (26 sólidos).

## Impressão do macho

PLA, bico 0,4 mm, camada 0,2 mm (a primeira também).

1. Importar o STL sem girar: a face Base já está em Z 0. Sem suportes.
2. Compensação de pé de elefante no Orca: manter 0,1. Ela soma com os chanfros do CAD: 0,4 mm
   por lado na primeira camada (eram 0,1). Com mais que isso, a base das linguetas das pontas
   (0,84 mm no CAD) fica fina demais para aderir.
3. Ajustar a ponte para o teto da cavidade (vão de 10,4 mm).

## Impressão da fêmea (versão atual, a refazer)

PLA, bico 0,4 mm, camada 0,1 mm.

1. No fatiador (o STL não vem girado), deitar a peça sobre a face −X (pino 1 para baixo):
   −90° em Y pela regra da mão direita.
2. Manter a peça e as tabs juntas: importar o STL como um objeto só, sem separar em partes
   soltas nem reposicionar. Usar brim.
3. As tabs não substituem os outros suportes (cavidade, bocal, paredes traseiras, trava):
   adicioná-los na preparação. Nenhum suporte dentro das fendas das linguetas.
4. Depois de imprimir, empurrar as tabs para fora das fendas (estão soltas; se alguma grudar,
   passar uma lâmina fina). Conferir pelo degrau de unha que cada lingueta flete sozinha.

## Ajustar a folga `clr_x` e refazer

No console Python do FreeCAD, trocando `<repositório>` pela pasta do projeto:

```python
import sys
sys.path.insert(0, r"<repositório>/cad/scripts")
from dupont import run
run.main(stage=5, n=4, overrides={"clr_x": 0.25})   # só o macho; fêmea: save=("female",)
run.export()                                        # só o macho; fêmea: parts=("female",)
```

- Leva cerca de 5 minutos, com o FreeCAD sem responder: `run.main` refaz as duas peças e roda
  todas as verificações.
- Grava os arquivos reais do macho (`cad/dupont_4v_male.FCStd` e, no `export`, `stl/`) com
  o valor trocado; a fêmea é montada só para conferir o encaixe, em um documento `_tmp`. Uma execução sem `overrides` volta a 0,20.
- `run.export()` só exporta peças completas (estágio 5), salvas e recalculadas; se recusar,
  salvar ou fechar o documento. Os STL antigos só são trocados quando as duas malhas passam.
- Verificações passaram com `clr_x` 0,15, 0,20 e 0,35.

## Só a impressão confirma

Macho: se as fendas de 0,8 mm ficam abertas e as linguetas flexionam; se as pontes do teto não
descem sobre os jumpers. Fêmea: se as tabs soltas imprimem no lugar sem serem arrastadas pelo bico, se sustentam as
linguetas e saem com facilidade; força e vida das travas; retenção dos jumpers.
