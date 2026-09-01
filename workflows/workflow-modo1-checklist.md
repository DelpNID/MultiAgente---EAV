---
# ─────────────────────────────────────────────────────────────────
# WORKFLOW METADATA
# ─────────────────────────────────────────────────────────────────
workflow_id: workflow-modo1-checklist
workflow_version: 0.1.0-draft
modo: 1
descricao: Checklist documental + detecção de tipo (proposal_type + product_type)
goal: |
  Inventariar documentação dos inputs/, classificar por status (Recebido/Pendente/Ilegível)
  × criticidade (Crítico/Importante/Referência), detectar proposal_type e product_type
  com confidence, e produzir card de fechamento para gate humano.

# ─────────────────────────────────────────────────────────────────
# ORQUESTRADOR
# ─────────────────────────────────────────────────────────────────
# Stage 1 (atual): 01-tech-lead (dev-agent) lê este YAML e despacha cada step via Task tool.
# Stage 3 (futuro): Job Orchestrator em Azure Container Apps lê de Postgres workflows_table.
orchestrator_stage1: ".claude/agents/01-tech-lead.md"

# ─────────────────────────────────────────────────────────────────
# INPUTS DO WORKFLOW (variáveis do projeto)
# ─────────────────────────────────────────────────────────────────
required_inputs:
  - project_slug              # ex: P-saipem-lapa-sw-flets-ilt
  - tenant_id                 # ex: delp
  - vertical_id               # eav (fixo neste workflow)
  - inputs_path               # projetos/<tenant_id>/<vertical_id>/<project_slug>/inputs/

# ─────────────────────────────────────────────────────────────────
# OUTPUTS PERSISTIDOS DO WORKFLOW
# ─────────────────────────────────────────────────────────────────
outputs_paths:
  base: projetos/${tenant_id}/${vertical_id}/${project_slug}/analises/modo1/
  files:
    - checklist-documental.md                 # output do modo1-checklist-extractor
    - tipo-detectado.json                     # output do proposal-type-detector
    - state.json                              # state agregado para hand-off ao Modo 2
  pre_extraction_cache:
    base: projetos/${tenant_id}/${vertical_id}/${project_slug}/inputs/_extracted/
    nota: |
      Arquivos .md extraídos de PDFs/DOCX. Cache reusado em re-execuções
      (idempotency via hash do binário original).

# ─────────────────────────────────────────────────────────────────
# AUDIT + COST (P7 + P8)
# ─────────────────────────────────────────────────────────────────
audit_events_path: outputs/audit/${date_yyyy_mm_dd}/audit-events.jsonl
cost_events_path:  outputs/cost/${date_yyyy_mm_dd}/cost-events.jsonl
emit_at:
  - workflow_start
  - step_start (cada agent_run)
  - step_completion
  - human_gate_decision
  - workflow_completion
  - workflow_error

# ─────────────────────────────────────────────────────────────────
# KNOWLEDGE BINDINGS (todos os agents deste workflow)
# ─────────────────────────────────────────────────────────────────
knowledge_bindings_global:
  - kb_id: DELP-KB-01_IT-964
    path: verticals/eav/knowledge/kb/DELP-KB-01_IT-964_Fluxograma-Comercial-EAV_Rev01.md
  - kb_id: DELP-KB-05_MASTERPLAN
    path: verticals/eav/knowledge/kb/DELP-KB-05_MASTERPLAN_Analise-Documentacao-Orcamentaria_Rev00.md
    sections: [1, 2]
  - kb_id: DELP-KB-07_Classificacao
    path: verticals/eav/knowledge/kb/DELP-KB-07_Classificacao-Propostas-Tipos-Regras.md
---

# Workflow Modo 1 — Checklist documental + detecção de tipo

## Diagrama (texto)

```
[INÍCIO] (project_slug, inputs_path)
   │
   ▼
[STEP 0 — opcional] pdf-extractor
   │  condição: existem .pdf/.docx em inputs/ sem .md correspondente em inputs/_extracted/
   │  output: inputs/_extracted/*.md
   │
   ▼
[STEP 1] modo1-checklist-extractor
   │  inputs: inputs_path/ (originais + _extracted)
   │  output: analises/modo1/checklist-documental.md
   │
   ▼
[STEP 2] proposal-type-detector
   │  inputs: checklist-documental.md + inputs/ (primeira página de docs críticos)
   │  output: analises/modo1/tipo-detectado.json
   │
   ▼
[STEP 3] state aggregator (interno do orchestrator)
   │  combina outputs de STEP 1 + STEP 2 em state.json para Modo 2
   │
   ▼
[GATE HUMANO — Card Modo 1]
   │  humano aprova OU corrige proposal_type/product_type OU pede re-execução
   │
   ▼
[FIM] state.json finalizado → consumível por workflow-modo2-masterplan.md
```

---

## STEPS detalhados

### STEP 0 — `pdf-extractor` (condicional)

| Campo | Valor |
|---|---|
| **Quando rodar** | Sempre que houver binários (`*.pdf`, `*.docx`, `*.xlsx`) em `inputs/` sem extração textual correspondente em `inputs/_extracted/`. Decisão do orchestrator via comparação de paths + timestamps. |
| **Agent** | `verticals/eav/prompts/pdf-extractor.md` |
| **Input para o agent** | `inputs_path`, lista de binários a extrair |
| **Output** | `inputs/_extracted/<original-filename>.md` por binário |
| **Idempotency** | `sha256(binary_bytes)` — re-extração só se o binário mudou |
| **Fallback** | Se extração falhar para algum arquivo (PDF corrompido, OCR difícil), agent **não interrompe pipeline**; gera `_extracted/<filename>.ERROR.md` com motivo + flag `Ilegível` herdada pelo Modo 1 |
| **Timeout** | 120 segundos por documento (para Stage 1; Stage 3 terá Document Intelligence assíncrono) |

**Despacho** (instrução para o `01-tech-lead`):

> Identificar binários em `inputs/` recursivamente. Para cada `.pdf`, `.docx`, `.xlsx` sem correspondente `.md` em `inputs/_extracted/`, despachar um sub-agent com Task tool injetando `pdf-extractor.md` como system prompt. Aguardar conclusão (ou marcar timeout). Persistir `audit_event` por extração.

### STEP 1 — `modo1-checklist-extractor`

| Campo | Valor |
|---|---|
| **Agent** | `verticals/eav/prompts/modo1-checklist-extractor.md` |
| **Input** | `inputs_path/` + `inputs/_extracted/` |
| **Knowledge** | `DELP-KB-01_IT-964`, `DELP-KB-05_MASTERPLAN §1-2` |
| **Output** | `analises/modo1/checklist-documental.md` com: tabela 3-status × 3-criticidades, contagens, lacunas críticas |
| **Idempotency** | hash de (lista de arquivos em inputs/ + suas mtimes) |
| **Self-check obrigatório** | total documentos = soma das células da tabela; cada doc tem status + criticidade atribuídos; lacunas críticas listadas |

### STEP 2 — `proposal-type-detector`

| Campo | Valor |
|---|---|
| **Agent** | `verticals/eav/prompts/proposal-type-detector.md` |
| **Input** | `analises/modo1/checklist-documental.md` (lista de docs críticos) + primeira página dos top-3 docs `Crítico` |
| **Knowledge** | `DELP-KB-07_Classificacao` |
| **Output** | `analises/modo1/tipo-detectado.json` com `proposal_type` + `product_type` + `confidence` por dimensão + `signals` (texto justificando) |
| **Threshold gate** | `confidence_proposal_type < 0.85` OU `confidence_product_type < 0.85` → flag `low_confidence: true` no output, força gate humano com card destacando |
| **Idempotency** | hash de (checklist-documental.md + agent_version) |

**Decision tree implícita** (codificada no prompt do agent — ver `proposal-type-detector.md` §3):

```
Cliente final é cliente direto DELP?
├── SIM → cliente final = cliente direto → tipo = b2b ou compra (depende do nível de detalhe documental)
└── NÃO → tem EPC/integradora intermediária? → cliente final é o end-user
         ├── Detalhe documental ≥ 80% (ETs + Cronograma + STC + GTC + QHSE) → compra
         ├── Detalhe documental ~50% (RFQ + algumas specs) → b2b
         └── Apenas RFQ/email genérico → estimativa
```

Produto:
```
Produto envolve operação subsea/offshore tubulado?
├── SIM → subsea
└── NÃO → ASME Sec VIII Div 1/2 ou U-stamp?
         ├── SIM → vasos
         └── NÃO → estruturas
```

### STEP 3 — State aggregator (interno)

Não há agent runtime aqui — o `01-tech-lead` lê os 2 outputs anteriores e produz `analises/modo1/state.json`:

```yaml
schema: state.modo1.v0.1
project_slug: ${project_slug}
tenant_id: ${tenant_id}
vertical_id: eav
modo_concluido: 1
proposal_type: ${tipo-detectado.proposal_type}
proposal_type_confidence: ${tipo-detectado.confidence_proposal}
product_type: ${tipo-detectado.product_type}
product_type_confidence: ${tipo-detectado.confidence_product}
documentos:
  total: ${checklist.docs_total}
  recebidos: ${checklist.docs_recebidos}
  pendentes: ${checklist.docs_pendentes}
  ilegiveis: ${checklist.docs_ilegiveis}
lacunas_criticas: ${checklist.lacunas_criticas[]}
ready_for_modo2: ${(proposal_type_confidence >= 0.85) AND (product_type_confidence >= 0.85) AND (lacunas_criticas.size <= 5)}
audit_event_chain:
  - workflow_start
  - step.pdf-extractor (n vezes, opcional)
  - step.modo1-checklist-extractor
  - step.proposal-type-detector
```

### GATE HUMANO — Card Modo 1

Após STEP 3, o `01-tech-lead` apresenta no chat:

```markdown
# 🔎 Modo 1 concluído — projeto: ${project_slug}

## 📋 Inventário documental
| Status \ Criticidade | Crítico | Importante | Referência |
|----------------------|---------|------------|------------|
| Recebido             | X       | Y          | Z          |
| Pendente             | A       | B          | C          |
| Ilegível             | D       | E          | F          |

- **Páginas analisadas**: N
- **Tamanho total**: M MB
- **Documentos com problema** (lacunas críticas): [lista]

## 🎯 Tipo detectado
- **proposal_type**: `${proposal_type}` (confidence: ${conf_p})
  - Sinais: ${signals_proposal}
- **product_type**: `${product_type}` (confidence: ${conf_pp})
  - Sinais: ${signals_product}

${if confidence < 0.85}
> ⚠️ Atenção: confidence baixo. Recomendado humano confirmar antes de Modo 2.
${endif}

## 🔴 Lacunas críticas (Pendente × Crítico)
${list:lacunas_criticas}

---

**Aprovado para Modo 2?**
1. ✅ Sim — seguir para Modo 2 com (proposal_type, product_type) detectados
2. ✏️ Ajustar — corrigir proposal_type ou product_type manualmente
3. 🔁 Re-rodar Modo 1 — após eu adicionar documentos faltantes em inputs/
4. ❌ Cancelar — encerrar análise deste projeto
```

**Decisão humana** é registrada como `audit_event`:

```json
{
  "ts": "2026-05-22T14:35:00Z",
  "actor": "human:henrique.emiliano@delp.com.br",
  "action": "human.gate_decision",
  "modo": 1,
  "decision": "approved" | "adjusted" | "re_run" | "cancelled",
  "adjustments": { "proposal_type": "...", "product_type": "..." },
  "project_slug": "${project_slug}"
}
```

---

## Critérios de aceite do workflow (regression)

- [ ] `analises/modo1/checklist-documental.md` existe e tem tabela 3×3 preenchida
- [ ] `analises/modo1/tipo-detectado.json` existe com `proposal_type` + `product_type` + `confidence` ≥ 0 ≤ 1
- [ ] `analises/modo1/state.json` agrega corretamente os 2 outputs
- [ ] Para caso-zero SAIPEM:
  - `proposal_type == "compra"` com `confidence ≥ 0.85` (idealmente ≥ 0.95)
  - `product_type == "subsea"` com `confidence ≥ 0.85` (idealmente ≥ 0.95)
- [ ] `audit_event` emitido para cada step + decisão humana
- [ ] `cost_event` emitido para cada agent_run com `prompt_cache_read > 0`
- [ ] Tempo total ≤ 10 min wall-clock para o caso-zero SAIPEM
- [ ] Custo total ≤ USD 1.50 para o caso-zero SAIPEM

---

## Referências

- ADR-001 (arquitetura geral) — fluxo Modo 1 → 2 → 3
- ADR-002 (3-state model + flags) — usado dentro do checklist-documental
- ADR-003 (conditional execution) — define como o output do detector destrava o branching no Modo 2
- Spec §5.1 — descrição detalhada do Modo 1
- `projetos/delp/eav/P-saipem-lapa-sw-flets-ilt/README.md` — ground truth do caso-zero
