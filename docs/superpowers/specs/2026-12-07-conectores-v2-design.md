# Conectores DuPont, versão 2 — projeto

Data: 2026-12-07; as duas peças revistas em 2026-12-28 (seções "Revisão do macho" e "Revisão da
fêmea", que valem sobre as decisões mais antigas deste documento). Estado: as peças revistas
esperam o teste de impressão. Plano original: `docs/superpowers/plans/2026-12-07-conectores-v2.md`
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
camadas de 0,2 mm, **sem nenhum suporte**; topo plano; sem tabs.

- **Topo:** saíram o degrau de polarização e a marca do pino 1. Contra a inversão fica só a
  trava: o macho invertido ainda entra no bocal, mas deslocado 2,6 a 3 mm de lado e sem
  travar; o usuário considera isso suficiente, porque os pinos não encaixam.
- **Fendas das linguetas:** 0,8 mm (eram 0,5). As externas terminam na parede da cavidade, sem
  ressalto sobre elas. Linguetas de 1,74 mm no centro e 1,44 mm nas pontas (eram 2,04).
- **Compensação da primeira camada, no CAD:** chanfro de 0,4 mm × 45° (duas camadas) nas bordas
  das linguetas (`slit_chf`) e nas bordas externas que entram no bocal (`bed_chf`).
- **Ponta das linguetas:** reta até a mesa, sem o degrau de unha. Soltar o jumper por trás.
- **Gancho da trava:** começa em Z 0,6 (`hook_z0`) e abre a 45° por baixo; encaixe total de
  Z 1,5 a 4,2 (2,7 mm).
- **Alturas em múltiplos de 0,2 mm:** cavidade 2,8, corpo 5,0, lábio 0,4. Folga vertical total
  no bocal 0,40; retenção mínima do jumper na lingueta 0,30 (era 0,35).
- Só três lugares atravessam o vazio, como pontes: o teto da cavidade e o lábio (10,4 mm) e os
  entalhes de baixo da abraçadeira (2,6 mm). `checks.bed_print_check` fatia a peça a cada
  0,2 mm e recusa qualquer outro balanço além de 45°.

## Revisão da fêmea (2026-12-28)

Mesmos problemas e mesmas regras do macho: face Base na mesa, camadas de 0,2 mm, sem suportes,
sem tabs. As medidas comuns (cavidade, corpo, lábio, linguetas, fendas, chanfros) são agora as
mesmas nas duas peças, em `PARAMS` (`params.py`).

- **Linguetas:** ficavam 1,2 mm acima da base e imprimiam no ar. Agora ficam deitadas na mesa,
  com o mesmo 1,0 mm de espessura: até a altura antiga teriam 2,2 mm e seriam cerca de 10 vezes
  mais rígidas. O jumper continua na mesma altura, alinhado com o macho, apoiado no piso
  à frente das raízes e em um apoio na ponta de cada lingueta (`rest_y`). Uma rampa de 45° na
  raiz guia o jumper até o piso. Deformação na raiz: 1,1 %.
- **Paredes traseiras:** as duas vão até a mesa, com os entalhes da abraçadeira na mesma altura.
- **Topo do bocal:** teto interno plano em Z 5,2; topo externo em 6,2 (era 7,35). Folga de 0,20
  sobre o macho.
- **Abertura dos jumpers:** Z 1,4 a 3,4, igual à do macho (era 1,45 a 3,30).
  `checks.aperture_checks` compara as duas. No bocal ela parece deslocada para o lado porque o
  bocal tem espaço extra para a trava; em X está centrada com a do macho.
- **Janela da trava:** Z 0,4 a 4,6: o jogo vertical do macho (±0,20) mais 0,2 mm de tolerância.
- **Marca do pino 1:** mantida no topo do bocal.
- Atravessam o vazio, como pontes: o teto do bocal (16 mm), o teto da cavidade e o lábio
  (10,4 mm), a janela da trava (2,7 mm) e os entalhes de baixo da abraçadeira (2,6 mm).

## Decisões do usuário (2026-12-07)

As de impressão de lado, tabs, suportes, brim e margem da janela foram substituídas pelas
revisões acima.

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

## Decisões do construtor (aprovadas no plano de 2026-12-07)

As de tabs, saia sob a parede +X, polarização, chanfros de mesa e ressalto da fenda externa
foram substituídas pelas revisões acima.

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
- Lingueta que não flete.

## Medidas finais (medidas no modelo, `clr_x` 0,20)

| Peça | X (largura) | Y (comprimento) | Z (altura) | Volume |
|---|---|---|---|---|
| Macho | 19,36 | 23,60 | 5,00 | 781,6 mm³ |
| Fêmea | 18,36 | 35,00 | 7,80 | 1632,5 mm³ |
| Acopladas | 20,76 | 44,60 | 7,80 | |

- Trava: sobreposição do gancho 0,70; folga axial 0,20; janela da fêmea Y 9,0 a 11,7, Z 0,4 a 4,6.
- Arquivos: `stl/dupont_4v_male.stl` e `stl/dupont_4v_female.stl`, prontos para imprimir sem girar.

## Impressão das duas peças

PLA, bico 0,4 mm, camada 0,2 mm (a primeira também).

1. Importar o STL sem girar: a face Base já está para baixo. Sem suportes.
2. Compensação de pé de elefante no Orca: manter 0,1. Ela soma com os chanfros do CAD: 0,4 mm
   por lado na primeira camada (eram 0,1). Com mais que isso, a base das linguetas das pontas
   (0,84 mm no CAD) fica fina demais para aderir.
3. Ajustar as pontes: teto da cavidade (10,4 mm) e, na fêmea, teto do bocal (16 mm).

## Ajustar a folga `clr_x` e refazer

No console Python do FreeCAD, trocando `<repositório>` pela pasta do projeto:

```python
import sys
sys.path.insert(0, r"<repositório>/cad/scripts")
from dupont import run
run.main(stage=5, n=4, overrides={"clr_x": 0.25})   # só uma peça: save=("male",)
run.export()                                        # só uma peça: parts=("male",)
```

- Leva cerca de 5 minutos, com o FreeCAD sem responder: `run.main` refaz as duas peças e roda
  todas as verificações.
- Grava os arquivos reais (`cad/dupont_4v_*.FCStd` e, no `export`, `stl/`) com o valor trocado.
  Uma peça fora de `save` é montada só para conferir o encaixe, em um documento `_tmp`. Uma
  execução sem `overrides` volta a 0,20.
- `run.export()` só exporta peças completas (estágio 5), salvas e recalculadas; se recusar,
  salvar ou fechar o documento. Os STL antigos só são trocados quando as duas malhas passam.
- Verificações passaram com `clr_x` 0,15, 0,20 e 0,35.

## Só a impressão confirma

Se as fendas de 0,8 mm ficam abertas e as linguetas flexionam; se as pontes não cedem sobre os
jumpers (cavidade) e sobre o macho (bocal, 16 mm de vão e 0,20 de folga); se o jumper corre bem
entre o piso e o apoio da ponta na fêmea; força e vida das travas; retenção dos jumpers.
