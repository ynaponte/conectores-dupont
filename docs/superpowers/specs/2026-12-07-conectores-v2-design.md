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
- Impressão girada 45° no eixo do comprimento. O modelo, os sketches e os arquivos do
  FreeCAD **não** são girados.
- 4 tabs destacáveis por fenda das linguetas, igualmente espaçadas no comprimento e
  normais a ele.
- Fenda da trava: suporte do fatiador. Aderência: brim.
- Contato com a mesa: girada a 45°, a peça encosta só em uma aresta. Resolve-se no fatiador
  (afundar 0,4 mm); o modelo não tem faceta.
- Janela da trava com margem própria em Z: `win_clr_z` = `clr_mate` + 0,25 = 0,45 em volta do
  gancho (janela Z 0,35 a 4,60). A fêmea tem ±0,20 de jogo em Z no bocal; sobram 0,25 para a
  tolerância de impressão.
- Desenvolvimento com subagentes, com parada para aprovação ao fim de cada tarefa.
- Só 4 vias.

## Decisões do construtor (aprovadas no plano)

- Linguetas de 1,0 mm nas duas peças, como na V1.
- Sentido do giro: lado do pino 1 (−X) para baixo, piso voltado para a mesa.
- Tabs nas 5 fendas, 0,5 × 0,4 mm, na face do piso.
- Macho: traseira alargada até a face externa do bocal no lado −X; sem saia sob a parede +X.
- Paredes traseiras +X: suporte do fatiador.
- Polarização por degrau no teto da fêmea e no teto do bocal (mais alto do lado da trava), que
  não depende da lâmina. Um canal no teto foi descartado: criava uma quina no ar a 45°.
- Sem chanfros de mesa e sem corpos de prova.
- Aceito pelo usuário: ressalto onde a fenda externa +X passa da parede da cavidade
  (X = `W_cav`/2, Z 1,0, nas duas peças): 0,075 a 0,175 mm para `clr_x` 0,35 a 0,15
  (0,15 mm com 0,20). Sem suporte e sem mudar a geometria.

## Falha mesmo "funcionando"

- Fêmea encaixa invertida, inclusive deslocada para o lado (troca VCC e GND).
- Quina que começa no ar e não está em um lugar com suporte previsto.
- Tab que não quebra, ou lingueta que não flete depois de quebrá-la.

## Medidas finais (medidas no modelo, `clr_x` 0,20)

| Peça | X (largura) | Y (comprimento) | Z (altura) | Volume |
|---|---|---|---|---|
| Fêmea | 19,36 | 23,60 | 6,15 | 881,5 mm³ |
| Macho | 18,36 | 35,00 | 8,95 | 1800,5 mm³ |
| Acopladas | 20,76 | 44,60 | 8,95 | |

- Trava: sobreposição do gancho 0,70; folga axial 0,20; janela Y 9,0 a 11,7, Z 0,35 a 4,60.
- Tabs: 20 por peça, 0,5 (Y) × 0,4 (Z) × largura da fenda (0,5), centradas a 7,3, 9,6, 11,9 e
  14,2 mm da face de acoplamento.
- Arquivos: `stl/dupont_4v_female.stl` e `stl/dupont_4v_male.stl`, na orientação do modelo.

## Impressão

PLA, bico 0,4 mm, camada 0,1 mm.

1. No fatiador (o STL não vem girado), girar 45° em torno do comprimento (eixo Y), com o lado
   −X (pino 1) para baixo e o piso voltado para a mesa: −45° em Y pela regra da mão direita.
2. Girada, a peça só toca a mesa em uma aresta: afundá-la 0,4 mm na mesa, zerar a compensação
   de pé de elefante e usar brim.
3. As faces a 45° não podem receber suporte. O Prusa/Orca mede o limiar a partir da
   horizontal: usar menos de 45° (ex.: 40°). O Cura mede a partir da vertical: usar mais de
   45° (ex.: 50°).
4. Suporte só na fenda da trava (fêmea) e sob as paredes traseiras +X (as duas peças).
   Bloquear o resto, principalmente as fendas das linguetas.
5. Quebrar as tabs: depois de tirar brim e suportes, passar uma lâmina fina em cada fenda,
   pela face do piso, e cortar as 4 tabs. Não alavancar a lingueta. Conferir pelo degrau de
   unha que cada lingueta flete sozinha.

## Ajustar a folga `clr_x` e refazer

No console Python do FreeCAD, trocando `<repositório>` pela pasta do projeto:

```python
import sys
sys.path.insert(0, r"<repositório>/cad/scripts")
from dupont import run
run.main(stage=5, n=4, overrides={"clr_x": 0.25})
run.export()
```

- Leva de 6 a 10 minutos, com o FreeCAD sem responder: `run.main` refaz as duas peças e roda
  todas as verificações.
- Grava os arquivos reais (`cad/dupont_4v_*.FCStd` e, no `export`, `stl/`) com o valor
  trocado. Uma execução sem `overrides` volta a 0,20.
- `run.export()` só exporta peças completas (estágio 5), salvas e recalculadas; se recusar,
  salvar ou fechar o documento. Os STL antigos só são trocados quando as duas malhas passam.
- Verificações passaram com `clr_x` 0,15, 0,20, 0,25 e 0,35.

## Só a impressão confirma

Quebra das tabs (as próximas da raiz podem exigir lâmina fina), força e vida das travas,
retenção dos jumpers.
