# Conectores DuPont, versão 2 — projeto

Data: 2026-12-07. Estado: modelado; falta o teste de impressão. Plano: `docs/superpowers/plans/2026-12-07-conectores-v2.md`
(medidas completas na seção "Geometry").

## Intenção

A V1 (tag `v1`) não imprime: a trava no topo e o teto da cavidade pedem suportes que
ficam presos dentro da peça. A V2 mantém o uso (agrupar jumpers DuPont para um I2C em um
protótipo vestível, travas críticas) e muda a geometria para imprimir bem.

## Abordagens consideradas

| Abordagem | Troca | Resultado |
|---|---|---|
| Trava no topo, sem as abas | muda pouco; ainda precisa de suporte sob o braço | não escolhida |
| **Trava lateral (lâmina)** | projeto novo desde os sketches; fácil de imprimir | **escolhida pelo usuário** |

## Decisões do usuário

- Trava lateral na fêmea. Soltura acidental não é preocupação.
- Impressão **de lado**, sobre a face −X (pino 1 para baixo). Confirmado para o macho; para a
  fêmea, provável, a confirmar. O modelo, os sketches e os arquivos do FreeCAD **não** são
  girados. (Substitui o giro de 45° da primeira versão deste documento.)
- 5 tabs destacáveis por fenda das linguetas, normais ao comprimento: 4 igualmente
  espaçadas e 1 na ponta, construídas como as aletas de suporte do usuário: soltas, sem tocar a peça,
  com 0,1 mm de folga em cima e embaixo, 1,0 mm de parede.
- Os demais suportes ficam fora do CAD; o usuário os adiciona na preparação da impressão.
- Fenda da trava: suporte do fatiador. Aderência: brim.
- Janela da trava com margem própria em Z: `win_clr_z` = `clr_mate` + 0,25 = 0,45 em volta do
  gancho (janela Z 0,35 a 4,60). A fêmea tem ±0,20 de jogo em Z no bocal; sobram 0,25 para a
  tolerância de impressão.
- Desenvolvimento com subagentes, com parada para aprovação ao fim de cada tarefa.
- Só 4 vias.

## Decisões do construtor (aprovadas no plano)

- Linguetas de 1,0 mm nas duas peças, como na V1.
- Tabs nas 5 fendas, em um corpo separado (`Tabs`) em cada arquivo. Nas 2 fendas das pontas
  têm 0,8 mm em Z em vez de 1,0: ali as paredes laterais avançam 0,15 mm sobre a fenda, acima
  (e, no macho, abaixo) da espessura da lingueta, e uma tab de 1,0 encostaria nelas.
- Macho: traseira alargada até a face externa do bocal no lado −X; sem saia sob a parede +X.
- Polarização por degrau no teto da fêmea e no teto do bocal (mais alto do lado da trava), que
  não depende da lâmina. Um canal no teto foi descartado quando a peça seria impressa a 45°.
- Sem chanfros de mesa e sem corpos de prova.
- Aceito pelo usuário: ressalto onde a fenda externa +X passa da parede da cavidade
  (X = `W_cav`/2, Z 1,0, nas duas peças): 0,075 a 0,175 mm para `clr_x` 0,35 a 0,15
  (0,15 mm com 0,20). Sem mudar a geometria.

## Falha mesmo "funcionando"

- Fêmea encaixa invertida, inclusive deslocada para o lado (troca VCC e GND).
- Tab que gruda e não sai, ou lingueta que não flete depois de tirá-la.

## Medidas finais (medidas no modelo, `clr_x` 0,20)

| Peça | X (largura) | Y (comprimento) | Z (altura) | Volume |
|---|---|---|---|---|
| Fêmea | 19,36 | 23,60 | 6,15 | 879,4 mm³ |
| Macho | 18,36 | 35,00 | 8,95 | 1798,5 mm³ |
| Acopladas | 20,76 | 44,60 | 8,95 | |

- Trava: sobreposição do gancho 0,70; folga axial 0,20; janela Y 9,0 a 11,7, Z 0,35 a 4,60.
- Tabs: 25 por peça, 1,0 (Y) × 1,0 (Z) × 0,3 (X, a altura na impressão), 0,1 mm das duas
  faces da fenda de 0,5; nas fendas das pontas, 0,8 em Z. Centradas a 7,3, 9,6, 11,9, 14,2 e
  15,9 mm da face de acoplamento (a da ponta termina 0,1 mm antes do fim da lingueta). Volumes da tabela: só a peça, sem as tabs.
- Arquivos: `stl/dupont_4v_female.stl` e `stl/dupont_4v_male.stl`, na orientação do modelo,
  cada um com a peça e as 25 tabs soltas (26 sólidos).

## Impressão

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
run.main(stage=5, n=4, overrides={"clr_x": 0.25})
run.export()
```

- Leva cerca de 5 minutos, com o FreeCAD sem responder: `run.main` refaz as duas peças e roda
  todas as verificações.
- Grava os arquivos reais (`cad/dupont_4v_*.FCStd` e, no `export`, `stl/`) com o valor
  trocado. Uma execução sem `overrides` volta a 0,20.
- `run.export()` só exporta peças completas (estágio 5), salvas e recalculadas; se recusar,
  salvar ou fechar o documento. Os STL antigos só são trocados quando as duas malhas passam.
- Verificações passaram com `clr_x` 0,15, 0,20 e 0,35.

## Só a impressão confirma

Se as tabs soltas imprimem no lugar sem serem arrastadas pelo bico, se sustentam as
linguetas e saem com facilidade; força e vida das travas; retenção dos jumpers.
