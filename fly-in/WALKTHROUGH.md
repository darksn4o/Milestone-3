# WALKTHROUGH — Fly-in (guia de leitura)

> Guia para você entender, explicar e depois redividir o projeto à mão.
> O código funciona e está verificado (68 testes, flake8, mypy --strict, 10/10 benchmarks <= 1.25x).
> O objetivo aqui não é "decorar", é entender o **porquê** de cada parte.

## 1. O que o projeto faz (em 30 segundos)

Lê um arquivo `.map` descrevendo uma rede de zonas (hubs) e conexões, coloca `N` drones no hub inicial e calcula os movimentos turno a turno até todos chegarem no hub final, respeitando:

- capacidade de zona (`max_drones`)
- capacidade de conexão (`max_link_capacity`)
- zona bloqueada = proibida
- zona restrita = atravessar custa 2 turnos (1 turno na conexão + chega no próximo)
- todas as decisões de um turno são tomadas com base no estado do **início** do turno
- saída no formato exato do PDF: `D1-A D2-B`

## 2. Como rodar / verificar

```bash
# no seu Windows (use py; python3 é stub da Store)
py fly_in.py maps/benchmarks/easy/01_linear_path.txt
py fly_in.py maps/benchmarks/hard/01_maze_nightmare.txt --plain   # saída crua PDF
py fly_in.py maps/basic.map --no-color

py -m unittest discover -s tests -v   # 68 testes
py -m flake8 .
py -m mypy . --strict
```

## 3. Mapa dos arquivos (por onde ler)

Leia nesta ordem. A coluna "responsabilidade" é o que você precisa saber explicar.

| Ordem | Arquivo | Linhas | Responsabilidade | Funções-chave |
|---:|---|---:|---|---|
| 1 | `fly_in.py` | ~174 | CLI: lê args, chama parse/simulate, imprime, trata erros com mensagem limpa | `main`, `build_parser`, `_print_result` |
| 2 | `helper/models.py` | ~66 | Tipos de dados: `Zone`, `Connection`, `SimulationStep`, `NoRouteError` | dataclasses |
| 3 | `helper/parse.py` | ~593 | Lê o `.map`, valida tudo, devolve dict com zonas/conexões. Erros sempre `Line N: ...` | `parse_map`, `_handle_line`, `_apply_hub`, `_apply_connection` |
| 4 | `helper/graph.py` | ~306 | Monta grafo (sem zonas bloqueadas) e calcula rotas mais curtas (Dijkstra + Yen k-shortest) | `build_graph`, `shortest_path`, `k_shortest_paths` |
| 5 | `helper/simulator.py` | ~1104 | **O coração.** Simula turno a turno respeitando todas as regras | `Simulation.run/_run_turn/_attempt_turn/_resolve` |
| 6 | `helper/visualization.py` | ~200 | Render compacto colorido (linhas de turno + chegada) | `render_simulation`, `supports_color` |
| 7 | `tests/` | ~1070 | Prova de comportamento + benchmarks oficiais | `test_fly_in.py`, `test_benchmarks.py` |

> Regra de ouro: se você entende 1-4, já entende 70% do projeto. O 5 é o difícil.

## 4. Fluxo de ponta a ponta

```
main.py/fly_in.py
  -> parse_map(path)                  # helper/parse.py
       valida sintaxe e regras
       retorna {nb_drones, start_hub, end_hub, zones, connections}
  -> simulate_detailed(mapping)        # helper/simulator.py
       Simulation(mapping).run()
       retorna [SimulationStep, ...]   # um por turno
  -> render_simulation(steps, ...)     # helper/visualization.py
       imprime linhas coloridas
```

`--plain` pula a visualização e imprime só `simulate()` = linhas cruas do PDF.

## 5. O parser (`helper/parse.py`) — o que importa explicar

**Entrada:** texto linha a linha. **Saída:** dict com as 4 estruturas que o simulador usa.

Regras que o avaliador adora perguntar:

- `start_hub`/`end_hub`/`hub` declaram zona com `nome x y [metadata]`
- `max_drones` em start/end é **ignorado** (capacidade infinita) — não é erro
- `zone=blocked|restricted|priority|normal` (inválido = erro)
- conexão duplicada rejeitada nos dois sentidos (`a-b` e `b-a`)
- nome de zona não pode ter espaço nem `-`
- conexão só pode referenciar zona já declarada
- todo erro é `ValueError` com `Line N: ...`
- mapa desconectado é sintaticamente válido (o erro vem depois, na simulação)

Estrutura interna: `parse_map` cria um `_ParseState`, itera linhas chamando `_handle_line`, que despacha para `_apply_nb_drones/_apply_hub/_apply_connection`, e no fim `_validate_declarations` garante que start/end/nb_drones existem.

## 6. O grafo (`helper/graph.py`) — simples

- `build_graph` monta adjacência. **Zonas bloqueadas não entram no grafo** — nem nó, nem aresta. Isso garante fisicamente que nunca serão usadas.
- `shortest_path` = Dijkstra. Sem caminho → `NoRouteError("No valid route from X to Y")`.
- `k_shortest_paths` = Yen's algorithm. Usado para dar rotas alternativas aos drones (distribuir carga).
- Peso/custo da aresta considera tipo da zona destino (priority mais barato que normal, restricted mais caro) — veja `_edge_weight/_zone_weight`.

## 7. O simulador (`helper/simulator.py`) — o difícil, explicado devagar

### 7.1 Ideia central

Cada turno segue o mesmo ciclo:

1. **Aterrissar** travessias restritas que estavam em voo (elas foram comprometidas no turno anterior e *não podem esperar*).
2. **Propor** o próximo movimento de cada drone que está parado numa zona.
3. **Resolver conflitos** (capacidade de zona, capacidade de link, viabilidade da aterrissagem futura).
4. **Aplicar** os movimentos aprovados simultaneamente.
5. **Registrar** o `SimulationStep`.

Se nada conseguiu mover e ninguém está em trânsito → deadlock/erro. Se ficou travado mas dá pra rerrotear, tenta uma vez com rotas novas.

### 7.2 Estado que o `Simulation` guarda

- `positions[drone_id] = zone_ou_conexao` — onde está agora
- `routes[drone_id] = [z1, z2, ..., end]` — caminho planejado
- `route_index[drone_id]` — índice atual na rota
- `occupancy[zone]` — quantos drones dentro da zona
- `in_transit[drone_id] = _Transit(...)` — drone atravessando conexão restrita (em voo)
- `delivered` — conjunto de drones que chegaram

### 7.3 Por que travessia restrita é especial

Regra do PDF: mover para zona restrita custa 2 turnos.
- **Turno T (saída):** drone sai da zona origem, ocupa a **conexão** por 1 turno. Não está na zona destino ainda.
- **Turno T+1 (chegada):** drone aterrissa na zona destino. Não pode esperar no meio.

Isso cria o caso mais chato: no turno T você só pode *começar* a travessia se tiver certeza que no turno T+1 a zona destino terá espaço. Por isso existe `_landing_turn_ok` / `_future_proposals` — uma “olhada” no turno seguinte.

### 7.4 Como o conflito é resolvido (`_resolve`)

Ideia: começa com todos os candidatos (`kept`) e vai removendo o “vítima” até sobrar um conjunto viável.

Ordem de remoção (do pior para o menos ruim):
1. estouro de capacidade de **link** (`_victim_link`)
2. estouro de **fila pendente** de zona restrita (`_victim_queued`)
3. estouro de capacidade de **zona** no fim do turno (`_victim_zone`)

Quem pode ser vítima? Só quem é `releasable`: cancelar o movimento dele não cria outro problema (por exemplo, não pode cancelar uma saída que era necessária para liberar espaço de quem está aterrissando).

Se depois de cancelar o possível ainda está impossível → `_reject_impossible` levanta `RuntimeError` com mensagem clara. Se o turno ficou vazio mas não tinha conflito duro → tenta rerrotear uma vez (`_reroute_all`).

### 7.5 Exemplo concreto (o bug que a gente corrigiu)

`tests/fixtures/restricted_queue.map`: 2 drones, `A --(cap1)-- R(restricted,cap1) -- B -- G`

Sequência correta (5 turnos):
```
T1: D1-A-R          (D1 entra na conexão para R)
T2: D1-R D2-A-R     (D1 aterrissa em R; D2 já pode entrar na conexão no mesmo turno — conexão liberou na chegada)
T3: D1-B D2-R       (D1 sai de R e D2 aterrissa no mesmo turno — espaço liberou)
T4: D1-G D2-B
T5: D2-G
```

O bug antigo: o simulador olhava a capacidade de R “no fim do turno atual” e achava que R ainda estava cheia, então fazia D2 esperar 1 turno a mais. A correção: considerar que quem já está saindo/aterrissando libera espaço no tempo certo (look-ahead de aterrissagem).

## 8. A visualização (`helper/visualization.py`)

Simples de propósito: para cada `SimulationStep`, imprime a linha de movimentos com nome de zona colorido por tipo, e anota chegadas:

```
D1-goal D2-final_stretch3  Drone D1 arrived at goal
All drones reached the destination.
```

- `supports_color` respeita `NO_COLOR`, `FORCE_COLOR`, TTY, `--no-color`.
- `--plain` (em `fly_in.py`) ignora a visualização e imprime só a saída crua do PDF.

## 9. Mapa “regra do PDF → onde está no código”

| Regra | Onde olhar |
|---|---|
| Formato de saída `D<id>-<zona>` | `simulator.py` grava moves; `simulate()` devolve strings |
| Decisões no início do turno | `_attempt_turn` / `_collect_proposals` / `_resolve` |
| Zona bloqueada nunca usada | `graph.build_graph` ignora bloqueadas; parser aceita tipo |
| Capacidade de zona | `_reject_zone`, `_victim_zone`, `occupancy` |
| Capacidade de conexão | `_reject_link`, `_victim_link`, `conn` tracking |
| Restrita = 2 turnos, conexão ocupada, sem esperar em trânsito | `_Transit`, `_collect_proposals`, `_landing_turn_ok`, `_apply_moves` |
| Desconectado = erro claro, sem crash | `graph.shortest_path` → `NoRouteError`; `fly_in._error` |
| Múltiplos caminhos / eficiência | `k_shortest_paths` + round-robin em `_assign_routes` |

## 10. Perguntas típicas de avaliador (ensaie em voz alta)

1. **“Como você garante que não estoura capacidade de zona/conexão?”**  
   → “No início do turno eu proponho movimentos, calculo ocupação final, e removo conflitos por ordem (link, fila restrita, zona) até ficar viável. Só aplico o conjunto viável.”

2. **“Como funciona zona restrita?”**  
   → “São 2 turnos: no primeiro o drone ocupa a conexão; no segundo aterrissa. Eu modelo como `_Transit` forçado. Antes de entrar na conexão, eu verifico se a aterrissagem do próximo turno é viável.”

3. **“Por que zona bloqueada nunca é usada?”**  
   → “Ela nem entra no grafo em `build_graph`, então nenhum caminho pode passar por ela.”

4. **“O que acontece se o mapa é desconectado?”**  
   → “`shortest_path` levanta `NoRouteError('No valid route from ... to ...')`, o `main` captura e imprime mensagem limpa, sem traceback.”

5. **“Como você distribui drones por caminhos diferentes?”**  
   → “Uso Yen k-shortest paths e atribuo rotas round-robin no `_assign_routes`.”

6. **“Onde você usou IA?”**  
   → Seja honesto e específico (refatoração, geração de testes, debugging de casos de borda, checklist do audit). O README já tem uma seção — alinhe sua fala com ela.

## 11. Como redividir o projeto à mão (seu plano)

Quando você for refazer, uma divisão que fica fácil de explicar:

```
fly_in.py                  # CLI
models/                    # zone.py, connection.py, step.py, errors.py
parser/                    # parser.py, validators.py, metadata.py, errors.py
pathfinding/               # graph.py, dijkstra.py, yen.py
simulation/                # state.py, proposals.py, resolve.py, transit.py, engine.py
ui/                        # terminal.py (render)
tests/
```

Dicas para não se perder:
- **Mova um bloco por vez** e rode `py -m unittest discover -s tests -v` depois de cada movimento.
- Comece pelo fácil: `models.py` → `models/*.py`.
- Depois `parse.py` → `parser/*` (já está em funções pequenas).
- `simulator.py` por último: separe em `state` (dados), `proposals` (coleta), `resolve` (conflitos), `engine` (loop de turnos).
- Mantenha os nomes de função pública / imports que os testes usam, ou atualize os testes junto.
- Não mude comportamento enquanto redivide — refatoração pura primeiro, melhoria depois.

## 12. Checklist rápido antes da avaliação

- [ ] Sei explicar o fluxo: parse → grafo → simulação → render
- [ ] Sei explicar zona restrita (2 turnos, conexão, sem esperar em trânsito)
- [ ] Sei explicar como evito estouro de capacidade
- [ ] Sei explicar por que bloqueada nunca entra
- [ ] Sei rodar `--plain` e mostrar saída exata do PDF
- [ ] Sei rodar testes/lint/mypy
- [ ] Sei dizer onde usei IA, com honestidade
