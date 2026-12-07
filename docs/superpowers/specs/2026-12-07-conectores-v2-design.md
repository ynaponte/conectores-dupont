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
- Aceito pelo usuário: ressalto de 0,15 mm onde a fenda externa +X passa da parede da
  cavidade (X 5,18, Z 1,0, nas duas peças). Sem suporte e sem mudar a geometria.

## Falha mesmo "funcionando"

- Fêmea encaixa invertida, inclusive deslocada para o lado (troca VCC e GND).
- Quina que começa no ar e não está em um lugar com suporte previsto.
- Tab que não quebra, ou lingueta que não flete depois de quebrá-la.

## Medidas finais (medidas no modelo, `clr_x` 0,20)

| Peça | X (largura) | Y (comprimento) | Z (altura) | Volume |
|---|---|---|---|---|
| Fêmea | 19,36 | 23,60 | 6,15 | 881,5 mm³ |
| Macho | 18,36 | 35,00 | 8,95 | 1802,1 mm³ |
| Acopladas | 20,76 | 44,60 | 8,95 | |

- Trava: sobreposição do gancho 0,70; folga axial 0,20.
- Tabs: 20 por peça, 0,5 (Y) × 0,4 (Z) × largura da fenda (0,5), centradas a 7,3, 9,6, 11,9 e
  14,2 mm da face de acoplamento.
- Arquivos: `stl/dupont_4v_female.stl` e `stl/dupont_4v_male.stl`, na orientação do modelo.

## Impressão

PLA, bico 0,4 mm, camada 0,1 mm.

1. No fatiador (o STL não vem girado), girar 45° em torno do comprimento (eixo Y), com o lado
   −X (pino 1) para baixo e o piso voltado para a mesa: −45° em Y pela regra da mão direita.
2. Brim.
3. Limiar de suporte abaixo de 45° (as faces a 45° não levam suporte).
4. Suporte só na fenda da trava (fêmea) e sob as paredes traseiras +X (as duas peças).
   Bloquear o resto, principalmente as fendas das linguetas.
5. Quebrar as tabs: depois de tirar brim e suportes, passar uma lâmina fina em cada fenda,
   pela face do piso, e cortar as 4 tabs. Não alavancar a lingueta. Conferir pelo degrau de
   unha que cada lingueta flete sozinha.

## Só a impressão confirma

Quebra das tabs (as próximas da raiz podem exigir lâmina fina), força e vida das travas,
retenção dos jumpers.
