---
workflow_id: workflow-modo3-vd002
workflow_version: 0.1.0-draft
modo: 3
descricao: VD-002 (21 categorias × 6 dimensões) + cálculo de contingência por proposal_type
goal: |
  Avaliação crítica final + cálculo objetivo de contingência. Output: VD-002 preenchido +
  alertas para Reunião de Fechamento (Etapa 13 IT-964).

orchestrator_stage1: ".claude/agents/01-tech-lead.md"

required_inputs:
  - project_slug
  - tenant_id
  - vertical_id
  - state_modo2_path                # analises/modo2/state.json (gate Modo 2 aprovado)

outputs_paths:
  base: projetos/${tenant_id}/${vertical_id}/${project_slug}/analises/modo3/
  files:
    - vd002.md                       # 21 cat × 6 dim + contingência calculada + alertas
    - state.json                     # state final (entrega Sub-projeto 1)

audit_events_path: outputs/audit/${date_yyyy_mm_dd}/audit-events.jsonl
cost_events_path:  outputs/cost/${date_yyyy_mm_dd}/cost-events.jsonl

knowledge_bindings_global:
  - kb_id: DELP-KB-03_VD-002
    path: verticals/eav/knowledge/kb/DELP-KB-03_VD-002_Analise-Critica-Orcamentos_Rev28.md
    sections: all                    # VD-002 completo (vs preview no Modo 2)
  - kb_id: DELP-KB-07_Classificacao
    path: verticals/eav/knowledge/kb/DELP-KB-07_Classificacao-Propostas-Tipos-Regras.md
---

# Workflow Modo 3 — VD-002 + cálculo de contingência

## Pré-condição

Gate Modo 2 aprovado pelo humano. State `analises/modo2/state.json` consumível.

## Diagrama (texto)

```
[INÍCIO] (state_modo2.json — todos análise-items + proposal_type + product_type)
   │
   ▼
[STEP 1] modo3-vd002-evaluator
   │  inputs: state_modo2.json + analises/modo2/*.md
   │  knowledge: DELP-KB-03 (Rev28 completo), DELP-KB-07
   │
   │  faz:
   │   1. Para cada uma das 21 categorias VD-002, avaliar 6 dimensões (D1-D6):
   │       - D1 Clareza | D2 Completude | D3 Consistência
   │       - D4 Risco   | D5 Premissa   | D6 Impacto
   │       → 21 × 6 = 126 scores (0-10) + 21 comentários textuais
   │
   │   2. Calcular contingência conforme proposal_type (ADR-003 §2.3):
   │       - estimativa: 5% fixo
   │       - b2b:        banda 3-8% baseada em scores D4_risco × pesos
   │       - compra:     Σ(impacto_R$) arredondado múltiplo de R$ 10k + 3%
   │
   │   3. Listar alertas para Reunião de Fechamento (Etapa 13 IT-964):
   │       - itens com score < 4 em D4 Risco OU D6 Impacto = "alto"
   │       - flags BLOQUEANTE não-respondidas
   │       - NAO_IDENTIFICADO crítico
   │
   │  output: analises/modo3/vd002.md
   │
   ▼
[STEP 2] state aggregator (interno)
   │  analises/modo3/state.json
   │
   ▼
[GATE HUMANO — Card Modo 3 + Aprovação para Reunião de Fechamento]
   │
   ▼
[FIM Sub-projeto 1]
   ├── if proposal_type == estimativa OR b2b → workflow termina
   └── if proposal_type == compra → segue para workflow-modo4-rtc (Sub-projeto 2, deferred)
```

---

## STEP 1 — `modo3-vd002-evaluator` (único agent)

### Inputs

```yaml
project_slug: ${project_slug}
proposal_type: ${state_modo2.proposal_type}
product_type: ${state_modo2.product_type}
items_modo2_count: ~70 (consolidado)
items_count_by_state:
  CONFIRMADO: ${state_modo2.items_confirmados}
  PREMISSA: ${state_modo2.items_premissas}
  NAO_IDENTIFICADO: ${state_modo2.items_nao_identificados}
flags_bloqueantes_resolvidos_no_gate2: ${state_modo2.flags_bloqueantes_resolvidos}
flags_relevantes_open: ${state_modo2.flags_relevantes_open}
specialist_output: analises/modo2/${product_type}-specialist.md
modo2_redteam_output: analises/modo2/redteam.md   # (se existe; ausente em Estimativa)
```

### Estrutura de output (`vd002.md`)

```yaml
---
agent: modo3-vd002-evaluator
agent_version: 0.1.0-draft
produced_at: 2026-MM-DDTHH:MM:SSZ
project_slug: ${project_slug}
tenant_id: ${tenant_id}
proposal_type: ${proposal_type}
product_type: ${product_type}
contingencia_calculada:
  metodo: ${5_fixo|banda_3_8|soma_impactos_mais_3}
  percentual: ${if_applicable}
  valor_brl: ${if_applicable}
  justificativa: ${text}
itens_alerta_reuniao_fechamento_count: ${int}
---

# VD-002 — ${project_slug}

## Tabela 21 × 6

| # | Categoria | D1 Clareza | D2 Completude | D3 Consistência | D4 Risco | D5 Premissa | D6 Impacto | Comentário |
|---|-----------|:----------:|:-------------:|:---------------:|:--------:|:-----------:|:----------:|------------|
| 1 | Projeto | 8 | 9 | 10 | 3 | 2 | médio | ... |
| 2 | Cliente | 10 | 10 | 10 | 1 | 0 | baixo | ... |
| ... |
| 21 | Internos (capacidade/expertise) | 6 | 7 | 5 | 7 | 4 | alto | ... |

## Cálculo de contingência

(detalhar conforme proposal_type — vide §2.3 ADR-003)

## Alertas para Reunião de Fechamento (Etapa 13 IT-964)

1. [BLOQUEANTE não-respondido] ...
2. [NAO_IDENTIFICADO crítico] ...
3. [Score D4 Risco ≥ 7 em categoria X] ...
```

### Self-check obrigatório

- [ ] Exatamente 21 categorias preenchidas (sem skip)
- [ ] Cada categoria tem os 6 scores D1-D6 (sem campo vazio)
- [ ] Cálculo de contingência feito conforme `proposal_type`
- [ ] Pelo menos 3 alertas para Reunião de Fechamento (ou explicitar "nenhum alerta — proposta limpa")
- [ ] Total de items na justificativa bate com `state_modo2.items_*`

---

## Gate humano — Card Modo 3

```markdown
# 📊 Modo 3 concluído — VD-002 final — projeto: ${project_slug}

## 🎯 Recomendação geral
${if_avg_scores >= 7}: ✅ Proposta apta para Reunião de Fechamento
${if_avg_scores 5-7}: ⚠️ Proposta com pontos de atenção — revisar antes
${if_avg_scores < 5}: 🔴 Proposta com riscos materiais — recomenda revisão antes de comprometer

## 💰 Contingência calculada
- Método: ${metodo} (proposal_type=${proposal_type})
- Valor: ${pct}% ou R$ ${valor}
- Justificativa: ${justificativa}

## 🔔 Alertas para Reunião de Fechamento
${list_alertas_top}

## 📋 Médias VD-002 por dimensão
| Dimensão | Média (0-10) |
|----------|--------------|
| D1 Clareza | X.X |
| D2 Completude | X.X |
| D3 Consistência | X.X |
| D4 Risco | X.X (invertido — menor é melhor) |
| D5 Premissa | X.X (invertido) |
| D6 Impacto | qualitativo |

---

**Aprovado VD-002 final?**
1. ✅ Sim — encerrar Sub-projeto 1 (Estimativa/B2B) OU seguir para Modo 4 (Compra → Sub-projeto 2)
2. ✏️ Ajustar scores ou contingência manualmente
3. 🔁 Re-rodar com inputs revisados
```

## Critérios de aceite (regression SAIPEM)

- [ ] `vd002.md` tem 21 categorias × 6 scores preenchidas
- [ ] Contingência calculada conforme `proposal_type == compra` → Σ(impactos) + 3%
- [ ] Pelo menos 3 alertas para Reunião de Fechamento
- [ ] Tempo ≤ 8 min
- [ ] Custo ≤ USD 2 (KB-03 com cache_control ephemeral)

## Referências

- ADR-003 §2.3 (cálculo de contingência)
- Spec §5.3 (Modo 3 detalhado)
- `verticals/eav/knowledge/kb/DELP-KB-03_VD-002_Analise-Critica-Orcamentos_Rev28.md`
- Etapa 13 IT-964 (Reunião de Fechamento) em `verticals/eav/knowledge/kb/DELP-KB-01_IT-964_Fluxograma-Comercial-EAV_Rev01.md`
