---
workflow_id: workflow-modo2-masterplan
workflow_version: 0.1.0-draft
modo: 2
descricao: MASTERPLAN (11 seções, ~70 perguntas) com 3 paralelos + flagger + redteam
goal: |
  Produzir análise técnico-comercial-logística completa em 3-state model com flags
  transversais. Output: 5 arquivos em analises/modo2/ + rascunho VD-002 §1-9.

orchestrator_stage1: ".claude/agents/01-tech-lead.md"

required_inputs:
  - project_slug
  - tenant_id
  - vertical_id
  - inputs_path
  - state_modo1_path        # analises/modo1/state.json (deve existir, gate Modo 1 aprovado)

outputs_paths:
  base: projetos/${tenant_id}/${vertical_id}/${project_slug}/analises/modo2/
  files:
    - tech-engineer.md            # §1-3 (Identificação, Escopo, Normas)
    - commercial-log.md           # §9-10 (Logística, Comercial)
    - ${product_type}-specialist.md  # §4-8 (depende do product_type detectado)
    - riscos-flagger.md           # §11 (Riscos) + flags + VD-002 §1-9 draft (skip em Estimativa)
    - redteam.md                  # adversarial audit (skip em Estimativa)
    - state.json                  # state agregado para Modo 3

audit_events_path: outputs/audit/${date_yyyy_mm_dd}/audit-events.jsonl
cost_events_path:  outputs/cost/${date_yyyy_mm_dd}/cost-events.jsonl

knowledge_bindings_global:
  - kb_id: DELP-KB-02_PGQ
    path: verticals/eav/knowledge/kb/DELP-KB-02_PGQ-7.2.2-01_Elaboracao-Propostas-Analise-Contratos_Rev31.md
  - kb_id: DELP-KB-03_VD-002
    path: verticals/eav/knowledge/kb/DELP-KB-03_VD-002_Analise-Critica-Orcamentos_Rev28.md
    sections: [preview-1-9]      # apenas §1-9 (rascunho), VD-002 completo em Modo 3
  - kb_id: DELP-KB-04_CGF
    path: verticals/eav/knowledge/kb/DELP-KB-04-EN_CGF-DELP_General-Supply-Terms_v1-2023.md
  - kb_id: DELP-KB-05_MASTERPLAN
    path: verticals/eav/knowledge/kb/DELP-KB-05_MASTERPLAN_Analise-Documentacao-Orcamentaria_Rev00.md
  - kb_id: DELP-KB-06_Contexto
    path: verticals/eav/knowledge/kb/DELP-KB-06_Contexto-Tecnico-DELP-RFQ.md
---

# Workflow Modo 2 — MASTERPLAN (com branching por product_type)

## Pré-condição

Gate Modo 1 aprovado pelo humano (`audit_event.human.gate_decision[modo=1].decision == "approved"` ou `"adjusted"`). Sem essa entrada, o workflow recusa execução.

## Diagrama (texto)

```
[INÍCIO] (state_modo1.json — proposal_type, product_type, confidence_*, lacunas_criticas)
   │
   ▼
[GUARD] confidence_product_type < 0.85?
   ├── SIM → pausa, card humano: "Confirmar product_type antes de prosseguir"
   └── NÃO → continua
   │
   ▼
[GUARD] proposal_type == "estimativa"?
   ├── SIM → mode_hint = "simplified"; pula flagger + redteam (vide ADR-003 §2.2)
   └── NÃO → mode_hint = "complete"; roda flagger + redteam
   │
   ▼
[STEP 1 PARALELO — 3 agents simultâneos]
   ┌──────────────────────┐ ┌─────────────────────┐ ┌──────────────────────────┐
   │ modo2-tech-engineer  │ │ modo2-commercial-log│ │ modo2-${product}-specialist │
   │ cobre §1, §2, §3     │ │ cobre §9, §10       │ │ cobre §4, §5, §6, §7, §8 │
   │ ~21 itens            │ │ ~13 itens           │ │ ~36 itens (12 se simpl.) │
   └──────────────────────┘ └─────────────────────┘ └──────────────────────────┘
   │
   ▼ aguarda conclusão dos 3
   ▼
[STEP 2] modo2-riscos-flagger  ← skip se proposal_type == estimativa
   │  inputs: 3 arquivos acima
   │  output: riscos-flagger.md (§11 + flags consolidados + VD-002 §1-9 draft)
   │
   ▼
[STEP 3] modo2-redteam         ← skip se proposal_type == estimativa
   │  inputs: 4 arquivos acima
   │  output: redteam.md (audit + flags reescritas)
   │
   ▼
[STEP 4] state aggregator (interno)
   │  produz analises/modo2/state.json
   │
   ▼
[GATE HUMANO — Card Modo 2]
   │
   ▼
[FIM] → consumível por workflow-modo3-vd002.md
```

---

## Despacho do STEP 1 paralelo

**Instrução para o `01-tech-lead`** (Stage 1):

> Numa única resposta, dispare 3 Task tool calls em paralelo (Claude Code suporta dispatch concorrente de sub-agents no mesmo turn). Cada call:
>
> 1. **`modo2-tech-engineer`**: system prompt = conteúdo de `verticals/eav/prompts/modo2-tech-engineer.md`; injetar `state_modo1.json` + KBs relevantes (com `cache_control: ephemeral`); `mode_hint: ${complete|simplified}` no input.
> 2. **`modo2-commercial-log`**: idem para `verticals/eav/prompts/modo2-commercial-log.md`.
> 3. **`modo2-${product_type}-specialist`**: idem para `verticals/eav/prompts/modo2-${product_type}-specialist.md`. **Importante**: usa o `product_type` do `state_modo1.json` para selecionar (subsea | vasos | estruturas).
>
> Aguardar os 3 outputs. Persistir cada um como arquivo `.md` separado em `analises/modo2/`. Emitir 1 `audit_event` por step.

### Tratamento de erro num dos 3 paralelos

| Falha | Ação |
|---|---|
| 1 dos 3 agents retorna erro recuperável (rate limit Anthropic, retry) | Re-tentar até 3x; se persistir, marcar step `failed` e seguir com 2/3 |
| 1 dos 3 agents falha silenciosamente (não emite `audit_event.completion`) | Detectado pelo `silent-failure-hunter` na regression; bloqueia gate humano |
| 2+ dos 3 falham | Workflow interrompe; humano deve revisar inputs/ ou re-rodar Modo 1 |

## STEPs 2 e 3 — sequenciais (skip em Estimativa)

```yaml
if proposal_type != "estimativa":
  - dispatch: modo2-riscos-flagger
    inputs:
      - analises/modo2/tech-engineer.md
      - analises/modo2/commercial-log.md
      - analises/modo2/${product_type}-specialist.md
    knowledge: [DELP-KB-03 preview, DELP-KB-04 CGF]
    output: analises/modo2/riscos-flagger.md
    contents:
      - secao_11_riscos: análise §11 do MASTERPLAN (riscos e premissas)
      - flags_consolidados: dedup e priorização de todos os flags BLOQUEANTE/RELEVANTE/OBSERVACAO
      - vd002_draft_§1_9: rascunho preliminar das primeiras 9 categorias do VD-002

  - dispatch: modo2-redteam
    inputs:
      - todas as saídas acima
    knowledge: []  # red-team adversarial sem KB
    output: analises/modo2/redteam.md
    contents:
      - contradicoes_encontradas
      - premissas_frouxas
      - nao_identificados_sem_acao
      - flags_reescritas (sobrescreve riscos-flagger.md flags se discordar)
```

## Gate humano — Card Modo 2

```markdown
# 🎯 Modo 2 concluído — projeto: ${project_slug}

## 📊 Sumário consolidado
- Total análise-items: ~70 (Tech: 21, Commercial: 13, ${product}-specialist: 36)
- **CONFIRMADO**: X (${pct_x}%)
- **PREMISSA**: Y (${pct_y}%)
- **NAO_IDENTIFICADO**: Z (${pct_z}%)
- Confiança média: ${conf_avg}

## 🔴 Top BLOQUEANTES (humano DEVE responder)
${list_top_5_bloqueantes_with_proposed_action}

## 🟡 Top RELEVANTES
${list_top_10_relevantes}

## 🔍 Achados do red-team
${redteam.contradicoes_encontradas}
${redteam.premissas_frouxas}

## 📝 Preview VD-002 §1-9 (rascunho)
${riscos-flagger.vd002_draft_§1_9}

---

**Aprovado para Modo 3?**
1. ✅ Sim
2. ✏️ Ajustar premissas / responder NAO_IDENTIFICADO antes
3. 🔁 Re-rodar agente específico
4. ❌ Cancelar
```

## Critérios de aceite (regression SAIPEM)

- [ ] 5 arquivos em `analises/modo2/` (ou 3 se proposal_type == estimativa)
- [ ] `state.json` agregado consumível pelo Modo 3
- [ ] `items_confirmados ≥ 60%` no caso-zero SAIPEM
- [ ] `flags_bloqueantes_antes_gate ∈ [0, 5]` (cada um com `proposed_action`)
- [ ] Specialist subsea aplicou ≥ 8 das 12 `red_heuristics` (cobre §4-8)
- [ ] Tempo total ≤ 20 min wall-clock
- [ ] Custo total ≤ USD 6 (com cache hit > 70%)

## Referências

- ADR-001 §2.2 (fluxo); ADR-002 (state × flag); ADR-003 (branching)
- Spec §5.2 (Modo 2 detalhado)
- `verticals/eav/prompts/modo2-subsea-specialist.md` (template canônico — pattern para os outros 4)
