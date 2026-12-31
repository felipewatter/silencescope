# SilenceScope

[![CI](https://github.com/felipewatter/silencescope/actions/workflows/ci.yml/badge.svg)](https://github.com/felipewatter/silencescope/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-286090)](pyproject.toml)
[![MIT](https://img.shields.io/badge/license-MIT-087f65)](LICENSE)

**Descubra por quanto tempo uma manutenção pode silenciar todos os alertas de um serviço.** O SilenceScope cruza exportações do Prometheus Alertmanager com um inventário de alertas críticos, autorizações por janela e requisitos mínimos de cobertura. Funciona localmente, sem credenciais, chamadas de rede ou dependências de execução além do Python.

[English](README.en.md) · [Contrato de dados](docs/SCHEMA.md) · [Arquitetura](docs/ARCHITECTURE.md) · [Ameaças](docs/THREAT_MODEL.md) · [Operação](docs/OPERATIONS.md) · [Testes](docs/VALIDATION.md) · [Releases](https://github.com/felipewatter/silencescope/releases)

## O incidente que o exemplo evita

A equipe quer manter pelo menos um de dois alertas disponível para o checkout. O alerta interno da API será silenciado das 10h05 às 10h25. A sonda externa entra em manutenção às 10h20. Uma terceira regra, criada para outro ajuste, também atinge a API até 10h40. Os horários do exemplo estão em UTC.

![Janelas m1 e m3 silenciam a API e m2 silencia a sonda. O intervalo sem cobertura vai das 10h20 às 10h35. No plano corrigido a sonda começa às 10h25.](docs/images/timeline.svg)

| Medida | Plano proposto | Plano corrigido |
|---|---:|---:|
| API silenciada | 35 min | 20 min |
| Sonda silenciada | 15 min | 10 min |
| Ambos silenciados | **15 min** | **0 min** |
| Decisão com a política de exemplo | BLOCK | PASS |

A API acumula 20 + 25 − 10 = 35 minutos. Às 10h20, retirar apenas `m3` ainda deixaria os dois alertas silenciados por cinco minutos. A correção remove `m3` e adia o início de `m2` para 10h25. O gráfico é reproduzível com `python scripts/timeline.py`.

> **Limite de interpretação** — PASS descreve os alertas e intervalos fornecidos. Uma exportação incompleta, um alerta sem regra de disparo ou um receptor indisponível podem deixar a equipe sem avisos mesmo assim. A ferramenta é experimental e ainda não passou por auditoria independente.

## Primeira execução

Use Python 3.11 ou superior. A instalação a partir do código pode baixar ferramentas de construção. Para uso offline, instale o wheel da release com `python -m pip install --no-index --no-deps caminho/do/pacote.whl`.

```bash
git clone https://github.com/felipewatter/silencescope.git
cd silencescope
python -m venv .venv
source .venv/bin/activate
python -m pip install .
silencescope examples/policy.json examples/approved.json
```

No Windows PowerShell, substitua a ativação por `.\\.venv\\Scripts\\Activate.ps1`. Também funciona com `python -m silencescope` após a instalação.

### Reproduzir o bloqueio

```bash
silencescope examples/policy.json examples/candidate.json --baseline examples/baseline.json
```

O comando termina intencionalmente com código 1. Confira as linhas principais da saída.

```text
SilenceScope 1.0.0 | BLOCK
api total=2100s longest=2100s added=900s removed=0s
  unapproved m3 [2026-12-30T10:15:00Z, 2026-12-30T10:40:00Z)
probe total=900s longest=900s added=900s removed=0s
group checkout deficit=900s
  worst 2026-12-30T10:20:00Z {"api": ["m1", "m3"], "probe": ["m2"]}
SS01 api
SS02 api
SS03 api
SS04 checkout
```

Com `--json`, a saída passa a seguir o [relatório de referência](examples/report.json). O processo mantém o mesmo código de saída. Os horários são normalizados para UTC e os campos terminados em `Us` medem microssegundos inteiros.

## Como a decisão é tomada

```mermaid
flowchart TD
    P["Política e inventário"] --> V{"Entradas válidas?"}
    S["Plano e referência opcional"] --> V
    V -->|Não| I["INVALID · 2"]
    V -->|Sim| M["Aplicar filtros e recortar janelas"]
    M --> A["Autorizações por regra"]
    M --> U["Unir intervalos por alerta"]
    U --> D["Orçamentos e diferenças"]
    U --> G["Cobertura dos grupos"]
    A --> R{"Há violação?"}
    D --> R
    G --> R
    R -->|Sim| B["BLOCK · 1"]
    R -->|Não| O["PASS · 0"]
```

| Regra | Quando bloqueia | Ação de revisão |
|---|---|---|
| SS01 | Um silêncio afeta um alerta fora da autorização para esse par de IDs | Conferir filtro, chamado e intervalo |
| SS02 | A união das janelas ultrapassa o tempo total permitido | Reduzir o tempo acumulado |
| SS03 | Um período contínuo ultrapassa o limite, inclusive por janelas adjacentes | Garantir uma interrupção real |
| SS04 | Menos alertas que o mínimo do grupo ficam livres dos silenciamentos | Escalonar manutenções e conferir `mutedBy` |
| SS05 | Com `--deny-new`, surge qualquer trecho silenciado ausente na referência | Revisar os novos intervalos, mesmo com total igual |

Uma autorização cobre apenas SS01. Os limites de tempo e cobertura continuam valendo. Sem `--deny-new`, a comparação é informativa. Com essa opção, até uma janela autorizada nova bloqueia. Sem `--baseline`, solicitar esse modo resulta em erro de entrada.

## Aplicação no dia a dia

1. Defina os alertas a proteger, inclusive os que não estão disparando. Use os rótulos efetivos após qualquer transformação. Modele fontes independentes de detecção no mesmo grupo.
2. Parta de [policy.json](examples/policy.json). Defina a janela avaliada, limites em segundos e autorizações com ID de chamado. Submeta a política a revisão independente.
3. Use uma exportação completa de `GET /api/v2/silences` como referência. Monte uma cópia com as alterações planejadas. A entrada precisa obedecer ao [subconjunto suportado](docs/SCHEMA.md).
4. Execute a análise em ambiente protegido. Trate 1 e 2 como impedimentos à mudança. Investigue os intervalos indicados antes de editar a escala.
5. Após a mudança, repita com uma nova exportação e os IDs reais. Verifique a entrega das notificações por um processo independente.

### Exemplo de integração

Com a ferramenta já instalada e arquivos provenientes de fontes controladas, este passo propaga o código da análise para o GitHub Actions. Mantenha relatórios operacionais fora de logs públicos.

```yaml
- name: Validar janela de manutenção
  shell: bash
  run: |
    silencescope policy.json proposed.json --baseline previous.json --json > "$RUNNER_TEMP/report.json"
```

## Estrutura e desenvolvimento

| Local | Responsabilidade |
|---|---|
| [model.py](src/silencescope/model.py) | Contrato, horários, validação, filtros e limites |
| [engine.py](src/silencescope/engine.py) | União, subtração, varredura temporal e evidências |
| [CLI](src/silencescope/__main__.py) | Interface de terminal e códigos de saída |
| [Exemplos](examples/) | Cenários sintéticos, política e resultado esperado |
| [Testes](tests/) | Regressão, entradas recusadas, simulação independente e terminal |
| [CI](.github/workflows/ci.yml) | Matriz de testes, empacotamento e publicação condicionada |

```bash
python -m unittest discover -s tests -v
python -m pip wheel . --no-deps -w dist
python scripts/smoke.py dist
```

Use uma pasta `dist` limpa. O último comando instala o wheel em ambiente temporário e verifica os três códigos de saída. Veja [como contribuir](CONTRIBUTING.md), [conduta](CODE_OF_CONDUCT.md), [segurança](SECURITY.md) e [histórico](CHANGELOG.md).

## Referências e autoria

O [Alertmanager](https://prometheus.io/docs/alerting/latest/alertmanager/) gerencia os silenciamentos. O [Karma](https://github.com/prymitive/karma) oferece um painel operacional e o [Alert Operator](https://github.com/jacksgt/alert-operator) permite gestão declarativa. O [silence-audit](https://github.com/moveeeax/silence-audit) descreve auditoria de escopo e duração. O SilenceScope simula uma mudança sobre um inventário independente e mede o tempo de perda simultânea de cobertura.

Projeto independente de [Felipe Watter](https://github.com/felipewatter) · [Licença MIT](LICENSE). Sem vínculo oficial com o Prometheus.
