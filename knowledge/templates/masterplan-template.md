# Template — MASTERPLAN preenchido (output consolidado do Modo 2)

> **Uso**: estrutura que o `01-tech-lead` consolida a partir dos 5 outputs do Modo 2 antes de apresentar o Card. **Não preencher manualmente** — preenchido pelos agentes.
>
> **Base**: `DELP-KB-05_MASTERPLAN_Analise-Documentacao-Orcamentaria_Rev00.md` (11 seções, ~70 perguntas).

---

```yaml
---
agent: modo2-consolidator           # consolidação do orchestrator, não agent runtime único
produced_at: <ISO-8601>
project_slug: <project_slug>
tenant_id: <tenant_id>
vertical_id: eav
proposal_type: <estimativa|b2b|compra>
product_type: <subsea|vasos|estruturas>

# Agregados Modo 2
items_total: <int>                   # ~70 (Tech: 21 + Commercial: 13 + Specialist: 36)
items_confirmados: <int>
items_premissas: <int>
items_nao_identificados: <int>
confidence_media: <0.0-1.0>
flags_bloqueantes: <int>
flags_relevantes: <int>
flags_observacoes: <int>
red_heuristics_fired: [<list>]       # do specialist subsea/vasos/estruturas
redteam_contradicoes: <int>
mode_hint_aplicado: <complete|simplified>
---
```

# MASTERPLAN — ${project_slug}

## §1. Informações Gerais do Projeto _(modo2-tech-engineer)_

(items 1.1 ... 1.8 — 8 perguntas)

## §2. Escopo de Fornecimento _(modo2-tech-engineer)_

(items 2.1 ... 2.6 — 6 perguntas)

## §3. Normas, Códigos e Requisitos Técnicos _(modo2-tech-engineer)_

(items 3.1 ... 3.5 — 5 perguntas)

## §4. Materiais e Construção _(modo2-<product>-specialist)_

(items 4.1 ... 4.8 — 8 perguntas, com red_heuristics aplicadas)

## §5. Soldagem e Fabricação _(modo2-<product>-specialist)_

(items 5.1 ... 5.7 — 7 perguntas)

## §6. Inspeção, Testes e Qualidade _(modo2-<product>-specialist)_

(items 6.1 ... 6.9 — 9 perguntas)

## §7. Pintura, Revestimento e Proteção _(modo2-<product>-specialist)_

(items 7.1 ... 7.7 — 7 perguntas)

## §8. Documentação Técnica _(modo2-<product>-specialist)_

(items 8.1 ... 8.5 — 5 perguntas)

## §9. Logística e Entrega _(modo2-commercial-log)_

(items 9.1 ... 9.6 — 6 perguntas)

## §10. Condições Comerciais _(modo2-commercial-log)_

(items 10.1 ... 10.7 — 7 perguntas)

## §11. Riscos e Premissas de Orçamento _(modo2-riscos-flagger)_

(items 11.1 ... 11.6 — 6 perguntas + flags consolidados de §1-§10)

---

## Schema de cada item (referência rápida — esquema completo em `schemas/_common/analysis-item.yaml`)

```yaml
- id: m2.<agent>.<section>.<n>
  label: <pergunta MASTERPLAN>
  state: CONFIRMADO | PREMISSA | NAO_IDENTIFICADO
  value: <resposta ou premissa explicitada>
  confidence: 0.0-0.99
  source: {doc, section, page, excerpt}     # obrigatório se CONFIRMADO
  assumption_basis: <texto>                  # obrigatório se PREMISSA
  flag: bloqueante | relevante | observacao | null
  flag_reason: <texto se flag != null>
  proposed_action: <texto se NAO_IDENTIFICADO crítico ou flag=bloqueante>
  red_heuristic_triggered: <ID se aplicável>
  norm_cited: <ID em external_norms_consulted se aplicável>
```

## Sumário consolidado (preenchido pelo orchestrator antes do Card Modo 2)

| Métrica | Valor | Esperado SAIPEM | Status |
|---------|-------|-----------------|--------|
| Items total | <int> | ~70 | ✅/⚠️/🔴 |
| % CONFIRMADO | <int>% | ≥ 60% | ✅/⚠️/🔴 |
| Flags BLOQUEANTE | <int> | 0-5 (cada com proposed_action) | ✅/⚠️/🔴 |
| Confidence média | <float> | ≥ 0.75 | ✅/⚠️/🔴 |
| Red heuristics fired | <int> | depende do projeto | informativo |
| Contradições do redteam | <int> | 0-3 (acima → red_team errou ou inputs inconsistentes) | ✅/⚠️/🔴 |
