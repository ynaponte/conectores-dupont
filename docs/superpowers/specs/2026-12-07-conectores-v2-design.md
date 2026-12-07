# Conectores DuPont, versão 2 — projeto

Data: 2026-12-07. Estado: aprovado. Plano: `docs/superpowers/plans/2026-12-07-conectores-v2.md`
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

## Falha mesmo "funcionando"

- Fêmea encaixa invertida, inclusive deslocada para o lado (troca VCC e GND).
- Quina que começa no ar e não está em um lugar com suporte previsto.
- Tab que não quebra, ou lingueta que não flete depois de quebrá-la.

## Só a impressão confirma

Quebra das tabs (as próximas da raiz podem exigir lâmina fina), força e vida das travas,
retenção dos jumpers. No fatiador, o limiar de suporte deve ficar abaixo de 45°.
