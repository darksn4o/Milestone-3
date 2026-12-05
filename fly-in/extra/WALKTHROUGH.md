# Walkthrough - Fly-in (estado atual)

Este guia descreve a estrutura **atual** do projeto (`fly/`) e onde mexer com seguranca.

## 1) Visao geral

Projeto: simulador de rotas de drones entre zonas (hubs), com saida no formato do PDF.

- Entrada: arquivo `.map`
- Saida padrao: visualizacao colorida no terminal (compacta, com nomes completos de zonas)
- Saida `--plain`: linhas cruas no formato exato do PDF (`D<id>-<zone|conexao>`)
- Erro: mensagens em `stderr` e exit code `1`

## 2) Estrutura do projeto (pasta `fly/`)

```text
fly/
  main.py                  # CLI (argumentos, execucao, erros)
  fly_in.py                # wrapper de compatibilidade (chama main)
  Makefile                 # install/run/debug/clean/lint/test
  .flake8 / mypy.ini       # qualidade
  README.md / .gitignore

  models/                  # tipos/dados do dominio
    zone.py
    connection.py
    step.py
    errors.py

  parser/                  # leitura e validacao do .map
    reader.py              # parse_map() e fluxo principal
    zone_parser.py         # parsing/validacao de zonas
    connection_parser.py   # parsing/validacao de conexoes
    metadata.py            # [key=value], tipos, capacidades
    state.py               # estado interno do parser

  pathfinding/             # grafo e rotas
    graph.py               # monta grafo (ignora zonas blocked)
    dijkstra.py            # menor caminho
    yen.py                 # k caminhos mais curtos
    weights.py             # pesos por tipo de zona

  simulation/              # motor da simulacao (turnos)
    simulation.py          # classe Simulation + simulate()/simulate_detailed()
    base.py                # interface tipada compartilhada (mypy strict)
    routing.py             # rotas/capacidades/indices
    proposals.py           # propostas de movimento
    resolver.py            # resolucao de conflitos
    checks.py              # validacoes de capacidade/ocupacao
    engine.py              # aplicar movimentos/gerar snapshot
    runner.py              # loop de turnos/reroteamento
    helpers.py             # helpers puros
    types.py               # tipos internos (_Transit, _Proposal, etc.)

  ui/                      # renderizacao no terminal
    renderer.py            # linhas por turno + resumo final
    colors.py              # cores/estilos/nomes de zonas

  helper/                  # compatibilidade com imports antigos (usado por testes)
  tests/                   # testes unitarios + fixtures
  maps/                    # mapas (inclui benchmarks oficiais)
```

## 3) Fluxo real (end-to-end)

1. `main.py` lê argumentos (`map`, `--plain`, `--no-color`)
2. `parser.reader.parse_map()` valida e carrega o mapa
3. `simulation.simulation.simulate_detailed()` executa os turnos
4. `ui.renderer.render_simulation()` formata a saida colorida (ou `simulate()` para `--plain`)
5. Em erro, `main.py` imprime `Error: ...` no `stderr` e retorna exit code `1`

## 4) Onde mexer (por tipo de mudanca)

- **Formato/validacao do `.map`**: `parser/*` (normalmente `zone_parser.py`, `connection_parser.py`, `metadata.py`, `reader.py`)
- **Regras de rota/caminho**: `pathfinding/*` (e `simulation/routing.py` para escolha de rota)
- **Regras de movimento/conflito/capacidade**: `simulation/*`
- **Saida visual/cores/legibilidade**: `ui/*` (nao quebrar `--plain`)
- **CLI/erros/comportamento de comando**: `main.py`

## 5) Regras importantes preservadas

- Formato PDF: `D<id>-<zone>` por movimento (ex.: `D1-hub D2-forest`)
- `--plain` imprime **somente** as linhas cruas de movimento
- Zonas `blocked` nao entram em rota
- `restricted` leva 2 turnos para atravessar (entra na conexao, depois pousa)
- Conexoes e zonas respeitam capacidade/max drones
- Simulacao evita deadlock com reroteamento quando necessario

## 6) Como executar

No diretorio `fly/`:

```bash
py main.py maps/basic.map
py main.py maps/basic.map --plain
py main.py maps/basic.map --no-color
```

Compatibilidade:

```bash
py fly_in.py maps/basic.map --plain
```

## 7) Qualidade / verificacao

No diretorio `fly/`:

```bash
py -m unittest discover -s tests -v
py -m flake8 .
py -m mypy . --strict
```

Makefile (Windows neste ambiente):

```bash
make PYTHON=py lint-strict
make PYTHON=py test
```

## 8) Observacoes de manutencao

- `helper/` existe por compatibilidade com os testes/imports antigos; a implementacao real esta nos pacotes novos (`models/parser/pathfinding/simulation/ui`).
- `simulation/base.py` concentra assinaturas/tipos compartilhados dos mixins para manter `mypy --strict` limpo.
- Se mudar comportamento, rode pelo menos: testes + flake8 + mypy.
