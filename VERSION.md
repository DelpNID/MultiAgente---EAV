---
version: 0.7.0
built_at: 2026-05-25
previous_version: 0.6.0
status: production-ready (16 secoes navegaveis - +Resumo Executivo §0 + Ficha Tecnica §3.5)
---

# Versão do bundle EAV piloto

**Versão atual**: `v0.7.0`
**Data de build**: 2026-05-25
**Versão anterior**: `v0.6.0` (2026-05-25, dashboard HTML interativo 14 secoes)

---

## v0.7.0 (2026-05-25)

**Trigger:** Diretoria + revisor técnico precisam (a) contexto do projeto em ≤5s antes da
recomendação, (b) ficha técnica curada do equipamento antes de mergulhar no MASTERPLAN.

**Implementação:**
- §0 Resumo Executivo (antes do Hero): parágrafo determinístico sintetizado de ProjectData
  + grade de 7 fatos rich (cliente direto, cliente final, operador/local, proposta, produto,
  documentação, análise). Skip-aware: fatos vazios não aparecem.
- §3.5 Ficha Técnica (entre §3 Checklist e §4 MASTERPLAN): cards expansíveis <details> com
  12 specs curados (tech-engineer + subsea-specialist). Curation product-aware: subsea populado,
  vasos/estruturas mostram placeholder. Cards mostram TODOS os states (CONFIRMADO/PREMISSA/
  NAO_IDENTIFICADO/MISSING) — lacunas são dado em si.

**Novas dependências:** nenhuma.
**Determinismo:** preservado (zero LLM no build, zero schema bump no modo2).

---

## v0.6.0 (2026-05-25)

**Trigger:** Necessidade de entregavel navegavel interativo para analista PTC e Diretoria, complementando RTC.docx (texto longo), VD-002.xlsx (planilha) e slides.pptx (apresentacao).

**Implementacao:**
- 4o arquivo `relatorio-interativo.html` (~4.6 MB self-contained, 14 secoes navegaveis com sidebar+scroll-spy, 12 visualizacoes: hero KPI, radar VD-002, heatmap MASTERPLAN, diagrama 5 agentes Mermaid, sankey lacunas M1->M2 D3, items explorer 76 com filtros JS, painel red-team gauge, waterfall contingencia, audit trail timeline, dark mode toggle, Ctrl+K busca, print PDF).
- Refator arquitetural: script monolitico ~4000 LOC decomposto em `scripts/builders/{rtc,vd002,slides,html}_builder.py` + `scripts/html_sections/*.py` (14 modulos) + `scripts/templates/*.j2`.
- Entrypoint slim: 112 LOC (era ~4000).
- Vendor assets pinned via `scripts/assets/vendor/MANIFEST.json` (Chart.js 4.4.1, Mermaid 10.9.0, D3 7.8.5 + d3-sankey 0.12.3, Inter font).
- VendorInliner SHA-validates assets at build time; null SHA in manifest aborts build.

**Novas dependencias:** `jinja2>=3.1.0` (runtime), `html5lib>=1.1` + `pytest-mock` (dev).

**Anti-silent-failure ampliado:** baseline smoke test agora valida 3 arquivos pre-existentes + (em Group 15 / E2) 4 arquivos com size ranges.

**Custos:** Modo 4 full continua a ~$0.05 (LLM apenas para orquestracao); render Python eh deterministico.

---

## Changelog v0.5.1 → v0.5.2 (2026-05-24, items detalhados por seção MASTERPLAN)

### Trigger

Feedback usuário: "sobre o masterplan, gostaria que detalhe as respostas retiradas de cada seção e não apenas numere, tem que ser tudo explícito como detalhe retirado respondendo cada seção."

### Insight

Os 70 items respondidos pelos agentes Modo 2 (21 tech + 13 commercial + 36 subsea + 6 flagger §11 = 76 com flagger) tem **valor analítico denso** em campos como `value` (resposta extraída do dossie), `source` (doc + section + excerpt), `flag_reason`, `proposed_action`. Mas v0.5.1 só mostrava counters agregados, ofuscando esse trabalho.

### Implementação

Novo parser `parse_modo2_agent_items(body, agent_key)` que lê items de TODOS os formatos YAML usados pelos agentes:
- Fenced blocks ```yaml...``` (tech-engineer, commercial-log, riscos-flagger)
- Raw YAML no body (subsea-specialist v0.1 — sem fence)
- Múltiplos blocos individuais (commercial-log usa 13 blocos separados)

Cada item é enriquecido com: `agent_key` (qual agente produziu), `section_id` (1-11, derivado do id `m2.tech.1.1`), `item_num` (numero item dentro da §).

### RTC Word — nova §4.1 "Respostas detalhadas por seção do MASTERPLAN"

11 subseções (§1 a §11), cada uma com:
- KPI line: "Estado: X CONFIRMADO / Y PREMISSA / Z NAO_IDENT. Flags: A BLOQ / B REL / C OBS."
- Tabela 5 colunas: ID | Pergunta | Estado | Resposta resumida (≤280 chars) | Confidence
- Cor row por flag (BLOQ vermelho / REL amarelo / OBS azul / NAO_IDENT laranja)
- Para items COM flag BLOQ/REL: sub-paragrafo abaixo da resposta com "→ Ação: ..."

Sections antigas §4.1-§4.4 renumeradas para §4.2-§4.5.

### XLSX — nova aba "Items MASTERPLAN"

70+ rows (uma por item), 12 colunas com auto-filter:
- ID | Agente | Seção | Item # | Pergunta MASTERPLAN | Estado | Resposta extraída do dossie | Confiança | Flag | Razão da flag | Ação proposta | Heurística

Recursos:
- Auto-filter A4:L<N> — permite filtrar por seção (ex: ver só §5 Soldagem) e/ou estado (ex: só NAO_IDENTIFICADO) e/ou flag (ex: só BLOQUEANTES)
- Freeze panes em A5 (header sempre visivel)
- Cor row por flag/estado (vermelho/amarelo/azul/laranja)
- Resposta com wrap_text + row height proporcional ao conteudo
- Confidence formatada 0.00, ordenavel

### Trade-off documentado

Parser body markdown — abordagem v0.4.0 evita. Justificativa neste caso:
- YAML estruturado tem schema fixo (id, label, state, value, confidence, flag)
- Fallback: se body parse falha, exibe nada (items_detalhados fica vazio, secoes 4.2-4.5 continuam OK)
- Alternativa "campo state.modo2.items_detalhados array" exigiria prompt update + re-run dos 5 agentes
- Versao futura (v0.6+): formalizar items_detalhados como campo state.modo2.v0.3.schema.json

### Custos

- Tempo wallclock: ~1h
- Tokens LLM: ~3k (apenas edits)
- USD: ~$0.10
- Sem re-run dos agentes — body markdown ja em disco

---

## Changelog v0.5.0 → v0.5.1 (2026-05-24, Flags tab completa com filtro)

---

## Changelog v0.5.0 → v0.5.1 (2026-05-24, Flags tab completa com filtro)

### Trigger

Feedback usuário: "seria melhor na aba de flags no excel, colocar todos os flags bloqueantes (já está), relevantes e observações. Podendo filtrar por severidade."

### Mudança

Aba "Flags" do XLSX agora mostra **TODAS as flags** (não só 4 BLOQUEANTES):
- **4 BLOQUEANTES** (do state.modo2.bloqueantes_top4)
- **13 RELEVANTES** (parseadas do body de riscos-flagger.md)
- **12 OBSERVAÇÕES** (parseadas do body de riscos-flagger.md)
- **Total: 29 flags consolidadas pos-dedup**

### Implementação

Novo parser dedicado `parse_riscos_flagger_all_flags(body)` lê as 3 tabelas markdown do riscos-flagger.md:
- `### 🔴 BLOQUEANTES` (9 cols)
- `### 🟡 RELEVANTES` (9 cols com red_heuristic)
- `### 🔵 OBSERVAÇÕES` (8 cols sem red_heuristic)

Retorna lista unificada com flag_id + label + severidade + prioridade + source_agent + source_item_id + flag_reason + proposed_action + red_heuristic. Fallback automatico para bloqueantes_top4 do state.json se parse falhar.

### UX da aba Flags

- **9 colunas** (de 7): Flag ID · Severidade · Prioridade · Item-fonte · Descricao · Razao · Acao · Agente · Heuristica
- **Auto-filter** ativo em A4:I33 (filtro por Severidade na coluna 2)
- **Cor por severidade** (vermelho claro BLOQ / amarelo claro REL / azul claro OBS)
- **Ordenacao**: BLOQ primeiro → REL → OBS, por prioridade asc dentro de cada
- **Freeze panes** em A5 (header sempre visível ao scrollar)
- **Row height** auto-ajustado pelo tamanho do label+razao

### Trade-off documentado

Parser le body markdown — abordagem que tentamos evitar em v0.4.0. Mas neste caso especifico:
- Estrutura markdown table do flagger e estavel e bem-definida (3 secoes com header de severidade fixo)
- Alternativa "incluir todas as flags em state.modo2.json" exigiria prompt update do riscos-flagger.md + re-run
- Fallback para bloqueantes_top4 se parse falhar (anti-silent-failure preservado)

Em v0.4.x futuro: formalizar `state.modo2.flags_completas` array via prompt update.

### Custos

- Tempo wallclock: ~30 min
- Tokens LLM: ~3k
- USD: ~$0.10
- Sem re-run

---

## Changelog v0.4.0 → v0.5.0 (2026-05-24, valorizar profundidade analitica Modo 2 nos entregaveis)

---

## Changelog v0.4.0 → v0.5.0 (2026-05-24, valorizar profundidade analitica Modo 2 nos entregaveis)

### Trigger

Feedback do analista após v0.4.0: "precisamos mostrar as análises feitas pelos agentes no modo 2 de forma mais rica. Valorizar as análises no produto final."

### Insight

A análise dos 5 agentes Modo 2 (tech-engineer, commercial-log, subsea-specialist, riscos-flagger, redteam) é substantiva mas v0.4.0 só surfava 4 BLOQUEANTES consolidados + counters agregados. **Os ricos campos de `state.modo2.json` (secao_11_riscos com 6 narrativas, lacunas_modo1_status com resolução pos-Modo 2, redteam_patches detalhados, items_breakdown.<agent> com confidence_media + red_heuristics_fired + hh_ton_band) NÃO estavam sendo lidos pelo script.**

### Mudanças

#### Novos campos em `ProjectData` (8)
- `modo2_agents` — por agente: total + counters + confidence_media + red_heuristics_fired + hh_ton_band
- `modo2_secao_11` — 6 narrativas §11.1 a §11.6 (premissas, lacunas, cronograma, scope creep, contingência, revisões)
- `modo2_lacunas_modo1_status` — como cada lacuna Modo 1 foi resolvida/reduzida no Modo 2
- `modo2_redteam_patches_detalhados` — objetos completos (patch_id, tipo, alvo, descricao)
- `modo2_redteam_summary` — items_auditados + paranoia_ratio + veredito + red_lines_preservadas
- `modo2_modo3_input_recommendations` + custos do Modo 2 (tokens + minutos)

#### Catálogo `RED_HEURISTICS_CATALOG` (22 heurísticas)
- Mapping TECH-RH-*, COM-RH-*, SUB-RH-*, VAS-RH-*, EST-RH-* → descrição curta
- Permite que XLSX/RTC mostrem "SUB-RH-007: Phased Array UT não previsto (subsea típico exige)" em vez de só "SUB-RH-007"

#### RTC Word — 4 novas subseções §4.1-§4.4
- **§4.1 Análises detalhadas por agente especialista**: tabela consolidada (Agente × Cobertura × Items × Confidence × BLOQ/REL/OBS) + subseção per agente com KPIs + red heuristics aplicadas com descrição + HH/ton band
- **§4.2 Riscos consolidados (MASTERPLAN §11)**: 6 narrativas §11.1-§11.6 com nível auto-detectado (ALTO/PARCIAL/CRITICO)
- **§4.3 Resolução de lacunas do Modo 1**: cada lacuna com status pós-Modo 2 (IMPACTO REDUZIDO em verde, ainda CRITICO em vermelho) + razão + follow-up flag
- **§4.4 Auditoria adversarial (red-team)**: veredito destacado por cor + 6 KPIs auditoria (items_auditados, alucinações, premissas frouxas, contradições, paranoia ratio, red-lines) + tabela de 5 patches detalhados

#### XLSX — 5 novas abas (de 7 para 12 abas)
- **"Analise por Agente"**: KPIs por agente paralelo + heurísticas com descrição + HH/ton band + custos Modo 2
- **"§11 Riscos"**: 6 narrativas consolidadas com Nivel column color-coded
- **"Lacunas M1→M2"**: status auto-colorido + razão + follow-up
- **"Auditoria Red-Team"**: veredito destacado + 7 KPIs com semáforo
- **"Patches Red-Team"**: 5 patches com auto-filter (Patch ID × Tipo × Alvo × Descricao × Aplicar em)

### Impacto para usuário

Analista PTC / Coordenador / Diretoria agora ve no documento:
- **Antes (v0.4.0)**: "Items 70 (57C/8P/5N) | Flags 4B/14R/13O | Recomendacao atencao"
- **Agora (v0.5.0)**: A profundidade dos 99 items auditados, as 5 red heuristics SUB-RH-* fired no subsea, o HH/ton band 200-300 (analogy), os 5 patches do red-team com tipo+alvo+descricao, as 6 questoes §11 com narrativa, a resolucao de 2 lacunas Modo 1, o veredito SAUDAVEL com paranoia ratio 0.029.

### Custos

- Tempo wallclock: ~1h
- Tokens LLM: ~5k (apenas edits, sem re-run)
- USD: ~$0.20
- Sem mudancas em prompts ou agentes (todos os dados ja estavam em state.modo2.json desde v0.1)

---

## Changelog v0.3.0 → v0.4.0 (2026-05-24, refator arquitetural state.json como SSoT)

---

## Changelog v0.3.0 → v0.4.0 (2026-05-24, refator arquitetural state.json como SSoT)

### Trigger

Primeira execução real do piloto pelo analista (2026-05-24) revelou que o Modo 4 full v0.3.0
produzia entregáveis com counters corretos mas **conteúdo de detalhe quase 100% vazio ou errado**.
Catalogado 20 bugs em 2 documentos de feedback:
- `outputs/feedback/2026-05-24-modo4-contract-bugs.md` (3 bugs contract)
- `outputs/feedback/2026-05-24-modo4-entregaveis-vazios-CRITICO.md` (17 bugs rendering)

### Causa-raiz arquitetural

Script `generate-entregaveis.py` v0.3.0 ignorava os `state.json` consolidados (que existiam e
eram ricos) e re-parseava body markdown via regex frágeis que falhavam silenciosamente.

### Fix arquitetural (Plan v0.4.0)

`state.json` agora é **single-source-of-truth do rendering**. Detalhes:

#### 1. Schemas formais (`schemas/state.modo*.v0.2.schema.json`)

3 schemas JSON Schema 2020-12 definindo contracts estritos:
- `state.modo1.v0.2`: documentos + matriz_3x3 + lacunas_criticas + client_final + epc
- `state.modo2.v0.2`: items_breakdown por agente + flags_finais_pos_redteam + bloqueantes_top4 + redteam_summary
- `state.modo3.v0.2`: vd002_completo.categorias (array de 21 objetos com d1-d6) + contingencia + alertas P1/P2/P3 + next_steps

#### 2. Validate contracts script (`scripts/validate-contracts.py`)

Anti-silent-failure efetivo. Valida state.json contra schemas formais. Gate antes de
`generate-entregaveis.py` no agente `modo4-entregaveis-full`.

- Modo strict: errors → exit 2 (bloqueia Modo 4)
- Tolerância v0.1: warnings (campos v0.2-only ausentes não bloqueiam)
- Detecta categorias array ausente, matriz_3x3 ausente, section_id ausente etc.

#### 3. Rewrite `load_project_data()` em `scripts/generate-entregaveis.py`

Lê primary de `state.modo*.json`. Anti-silent-failure no topo:
- `proposal_type_confidence == 0.0` → abort
- `items_total == 0` com bloqueantes presentes → abort

9 funções `extract_*(body)` foram tornadas dead code (`extract_matrix_3x3`, `extract_lacunas`, `extract_cgf_conflitos`, `extract_flags_consolidados`, `extract_categorias_vd002`, `extract_alertas`, `extract_contingencia_breakdown`, `extract_recomendacao_justificativa`, `extract_proximos_passos`). Mantidas no arquivo como compat shim apenas (não invocadas pelo novo `load_project_data`). Cleanup formal em v0.4.1+ quando o pattern v0.2 estiver totalmente validado em re-run real.

#### 4. 7 prompts editados v0.1.0-draft → v0.2.0

- `proposal-type-detector.md`: tipo-detectado.json em JSON puro (Contract B1)
- `modo2-tech-engineer.md`: frontmatter counters obrigatórios (Contract B2)
- `modo2-commercial-log.md`: counters + TASK-0021 N1 (COM-RH-003 limite 20% → 10% per KB-04 §10.4)
- `modo2-subsea-specialist.md`: counters + TASK-0021 N4 (red_heuristics_coverage annotation)
- `modo2-riscos-flagger.md`: flags_consolidados_* counters + red_lines_count
- `modo2-redteam.md`: paranoia_ratio + veredito explícito
- `modo3-vd002-evaluator.md`: state.json output formal v0.2 + categorias array obrigatório (Class D fix) + d6_numeric+d6_label (D1) + flat contingencia keys top-level (Contract B3) + score_medio_invertido_corrigido (D6 fórmula) + TASK-0021 N2 (recomendacao_geral rule clarification)

#### 5. UX polish dos writers

- Signals formatados como bullets readable (Class J: não Python dict repr)
- Lacunas críticas com tipo_documento + proposed_action (Class B-detail)
- CGF conflitos com label + severidade do state.json (Class E-detail)
- Contingência warning "pendente PFP" quando valor_brl=null (Class O)
- Breakdown table com impacto_pct worst (Class P)
- Aprovações com nome do analista via `--analista` flag (Class Q)
- Alertas como strings formatadas P1-XXX (Class H)
- Próximos passos do `state.next_steps` (Class I)

### Bug-to-fix matrix (20 bugs)

| Bug | Severidade | Phase resolve | Status |
|-----|-----------|---------------|--------|
| Contract B1 tipo JSON puro | Alto | Phase 2 (prompt) | ✅ |
| Contract B2 frontmatter counters | Alto | Phase 2 (prompts) + Phase 1 (state.json) | ✅ |
| Contract B3 vd002 flat keys | Alto | Phase 2 (prompt) | ✅ |
| Class A Cliente final | Crítico | Phase 1 (state.json read) | ✅ |
| Class B Lacunas detail | Alto | Phase 1 + Phase 3 (writer) | ✅ |
| Class C Matriz 3×3 cross-tab | Médio | Phase 2 (prompt v0.2) | ⏳ requer re-run Modo 1 v0.2 |
| Class D VD-002 21 categorias | Crítico | Phase 2 + re-run | ⏳ requer re-run Modo 3 v0.2 |
| Class E Conflitos CGF | Crítico | Phase 1 + Phase 3 | ✅ |
| Class F Flags consolidados | Alto | Phase 1 | ✅ |
| Class G Top BLOQUEANTES | Crítico | Phase 1 (cascade F) | ✅ |
| Class H Alertas Reunião | Crítico | Phase 1 | ✅ |
| Class I Próximos passos | Alto | Phase 3 | ✅ |
| Class J Sinais formatados | Alto | Phase 3 (format_signal_line) | ✅ |
| Class K Recomendação narrativa | Alto | Phase 1 (rationale) | ✅ |
| Class L Score médio fórmula | Médio | Phase 2 (prompt formula) | ⏳ Modo 3 v0.2 |
| Class M D6 numeric vs label | Médio | Phase 2 + Phase 1 + Phase 3 | ✅ (D6 "8 (alto)") |
| Class N §11 flags 0/0 | Alto | Phase 1 (no division) + Phase 2 (section_id) | ✅ (column kept; attribution v0.2) |
| Class O Contingência R$ 0 warning | Médio | Phase 3 | ✅ |
| Class P Contingência breakdown | Médio | Phase 1 + Phase 3 | ✅ |
| Class Q Aprovações analista | Baixo | Phase 3 | ✅ |

**Resolvidos imediatamente**: 16/20 (Phase 1 + Phase 3 + Phase 2 prompt edits sem re-run)
**Pendentes re-run Modo 1+3 v0.2**: 4/20 (C, D, L parcial, N attribution)

### Anti-silent-failure formalizado

- `load_project_data()`: aborta se `proposal_type_confidence==0.0` OU `items_total==0` com bloqueantes
- `validate-contracts.py`: gate antes do rendering
- modo4-entregaveis-full v0.2.0: invoca validate-contracts antes do generate-entregaveis

### Stage 1 orchestrator responsibility (documentar)

Para v0.4.0 bundle (Stage 1):
- Modo 1: orchestrator escreve `state.modo1.json` após `checklist-extractor` + `proposal-type-detector`
- Modo 2: orchestrator escreve `state.modo2.json` após os 5 agentes
- Modo 3: `vd002-evaluator` v0.2 emite `state.modo3.json` diretamente

Para Stage 2/3 (SaaS): formalizar via "consolidator agent" ou Python aggregator script.

### TASKs

- TASK-0023 v0.4.0 hotfix + full ✅ completed
- TASK-0021 N1-N4 ✅ folded em Phase 2
- TASK-0024 ✅ folded em TASK-0023 (Opção B)

### Custos do refator

- Tempo wallclock: ~3h (advisor-guided, sem re-run E2E)
- Tokens LLM: ~50k (edits + 2 advisor calls)
- USD: ~$2 (sem E2E re-run; mock v0.2 test data validou loader)
- Bundle pronto para v0.2 outputs reais quando analista rodar E2E

---

## Changelog v0.2.1 → v0.3.0 (2026-05-23, Sub-projeto 1.5 entregue)

### Novidade: Modo 4 full (Sub-projeto 1.5 desbloqueado)

**TASK-0019** estava deferida desde 2026-05-22; entregue em 2026-05-23 após feedback do usuário pedindo entregáveis "vistosos e organizados como produto final".

🆕 **`scripts/generate-entregaveis.py`** (~1100 linhas Python) — gerador determinístico que consome outputs Modo 1+2+3 e renderiza 3 entregáveis production-grade:

- **`RTC-resumo-tecnico-comercial.docx`** (~12 páginas) — Word com paleta DELP `#C00000`:
  - Capa branded com classificação CONFIDENCIAL — USO INTERNO DELP
  - 9 seções: Sumário Executivo · Tipo · Checklist · MASTERPLAN · VD-002 · Contingência · Alertas P1/P2/P3 · Recomendação · Assinaturas
  - Tabelas com headers vermelhos, conditional cell coloring por severidade
  - KPIs em boxes destacados, top 3 BLOQUEANTES, conflitos CGF

- **`VD-002-analise-critica-orcamento.xlsx`** (6 abas) — Excel com conditional formatting:
  - **Dashboard** — KPIs principais + médias por dimensão (gradient verde/amarelo/vermelho) + recomendação destacada
  - **Matriz 21×6** — 21 categorias × 6 dimensões com ColorScaleRule (D4/D5 invertidos), frozen panes
  - **Items detalhados** — distribuição por seção MASTERPLAN
  - **Flags** — flags consolidados com auto-filter + cor por severidade (CRITICA=vermelho claro, ALTA=laranja, MEDIA=amarelo)
  - **CGF Conflitos** — conflitos contratuais com resolução proposta
  - **Contingência** — breakdown por categoria + total formatado em BRL
  - **Alertas Reunião** — P1/P2/P3 com cor por prioridade

- **`reuniao-fechamento.pptx`** (11 slides, layout 16:9) — PowerPoint executivo:
  - Capa full-bleed vermelha #C00000 com título + cliente + tipo
  - Tipo de proposta detectado (2 boxes side-by-side com confiança)
  - Checklist documental sumário (4 KPI boxes)
  - MASTERPLAN counters (4 metric boxes coloridos)
  - Top 5 BLOQUEANTES com ação proposta
  - Conflitos CGF críticos com severity badges
  - VD-002 radar chart (médias por dimensão, D4/D5 invertidos para display)
  - Contingência (2 big-number boxes: valor + percentual)
  - Alertas P1 com red dots
  - Recomendação final (slide full-bleed colorido por severity)
  - Próximos passos com number badges

🆕 **`prompts/modo4-entregaveis-full.md`** — novo agente orquestrador:
- Verifica Python 3.10+ + pacotes (`python-docx`, `openpyxl`, `python-pptx`, `pyyaml`)
- Auto-install via `pip install --user` se faltarem
- Invoca o script com `--project-dir` + `--output-dir` + `--analista`
- Verifica os 3 arquivos (size > 5 KB cada — anti-silent-failure)
- Emit audit/cost events
- Apresenta Card Modo 4 full

### Atualizações de CLAUDE.md (analyst-facing)

- §1 tabela: Modo 4-MVP e Modo 4 full listados separadamente com use-cases distintos
- §2 estrutura: prompts/ agora tem 13 agentes; scripts/ é nova pasta
- §3 instruções: bloco dedicado "Importante: Modo 4 (duas variantes — MVP e full)" com workflow detalhado

### Quando usar cada variante de Modo 4

| Variante | Output | Tempo | Custo | Quando |
|---|---|---|---|---|
| Modo 4-MVP | 3 arquivos `.md`/`.csv` | 2-3 min | ~$0.50 | Preview iterativo durante análise; rascunho |
| **Modo 4 full** | 3 arquivos `.docx`/`.xlsx`/`.pptx` | **15 segundos** | **~$0.05** | Shipment real (cliente / Diretoria / Reunião de Fechamento) |

Default (analista diz apenas "rode o Modo 4") = **full** (production-grade).

### Sandbox de teste preservado

🗂️ `projetos/P-saipem-lapa-sw-flets-ilt/entregaveis_test_v030/` — 3 entregáveis Modo 4 full gerados a partir dos dados do smoke test v0.2.1 arquivado. Use para inspeção visual + benchmark futuro.

### Dependências Python (instaladas no perfil do analista)

```
python-docx>=1.0.0
openpyxl>=3.1.0
python-pptx>=0.6.21
pyyaml>=6.0
```

Total: ~7 MB. Instalação one-shot via `pip install --user` (sem permissões admin).

---

## Changelog v0.2.0 → v0.2.1 (2026-05-23, durante smoke test dinâmico)

### Phantom fix retro-aplicado

- **M10 (efetivamente aplicado agora)** — `modo3-vd002-evaluator.md` §7 self-check: adicionado item explícito reforçando `knowledge_bindings_used` como **array de OBJETOS** `{kb_id, rev, sections}` com exemplo CORRETO/ERRADO. **Por que retro-fix**: a verificação estática pré-smoke-test descobriu que o changelog v0.2.0 declarava M10 aplicado mas o prompt body NÃO continha a reinforço. Corrigido em ambos `equipe-engenharia_aplicacoes_vendas/verticals/eav/prompts/modo3-vd002-evaluator.md` E `eav-piloto/prompts/modo3-vd002-evaluator.md`. Smoke test dinâmico então validou que vd002-evaluator emite formato objeto corretamente em vivo.

### Documentação adicional

- 🆕 `outputs/feedback/2026-05-23-smoke-test-v0.2.0-validation.md` — relatório consolidado do smoke test dinâmico v0.2.0 (13 fixes validados em comportamento real LLM + 4 novos findings + comparação com baseline v0.1.0)
- 🆕 `projetos/P-saipem-lapa-sw-flets-ilt/analises_v010_smoke_2026-05-22/` — snapshot do baseline v0.1.0 preservado para diff futuro
- 🆕 Outputs frescos em `analises/modo1/`, `analises/modo2/`, `analises/modo3/` — produzidos pelo smoke test v0.2.0 (substituem v0.1.0)

### Findings deferidos para v0.3.0 (não bloqueiam shipment)

- **N1 (MED)**: `modo2-commercial-log.md` COM-RH-003 diz "20%" mas KB-04 §10.4 primary source diz "ten percent (10%)". Cap real DELP = 10%. Agente já aplica primary-source-wins corretamente; correção do prompt fica para próxima rev.
- **N2 (LOW)**: regra de `recomendacao_geral` em vd002-evaluator pode dar `atencao` quando contingência é >> banda KB-03 §13. Decidir override quando contingência alta + 8+ P1 alerts.
- **N3 (LOW)**: paralelos têm inconsistências aritméticas entre frontmatter e body (subsea-specialist 11/8/17 vs breakdown 8/12/16). Self-check precisa de cross-consistency.
- **N4 (LOW)**: red_heuristics coverage parcial sem pdf-extractor. Anotar no card de fechamento Modo 2.

---

## Changelog v0.1.0 → v0.2.0

### Fixes HIGH (4) — corrigidos antes de shipment

- **H1** — `modo2-redteam.md`: adicionado pré-passo OBRIGATÓRIO de `Read tool` nos 4 arquivos antes de auditar. Resolve falso positivo + alucinação de excerpts detectada no smoke test.
- **H2** — `modo3-vd002-evaluator.md`: adicionada regra de preservar **red-lines do flagger** (FLAG-R-XXX prioridade=1 OU cgf_conflito CRÍTICO/ALTA) como alertas P1 — não só score-driven. Resolve omissão do FLAG-R-029 (liability cap) detectada no smoke test.
- **H3** — `modo1-checklist-extractor.md`: clarificada semântica `docs_total` vs `docs_pendentes` (distinção arquivos físicos vs lacunas esperadas). Resolve inconsistência aritmética (84+8+8=100 ≠ docs_total=92).
- **H4** — `CLAUDE.md` analyst-facing: trocado `subagent_type=claude` por `subagent_type=general-purpose` (bundle não é repo git, evita falha de worktree).

### Fixes MEDIUM (11)

- **M1** — `proposal-type-detector.md` §5: refatorada fórmula confidence (`× ajuste_completude` adicionado, "desconto soft" removido)
- **M2** — `proposal-type-detector.md` §5: ceiling 0.99 clarificado como CAP (clamp), não desconto
- **M3** — `proposal-type-detector.md` §7: adicionada instrução "USE EXATAMENTE os paths como aparecem; NÃO normalize"
- **M4** — Todos os 11 prompts: reforçado `agent_version: 0.1.0-draft` no body (não só frontmatter)
- **M5** — `modo2-commercial-log.md`: enum flag estrito documentado (não inventar `NEUTRO`)
- **M6** — `modo2-subsea-specialist.md`: formato flag paralelo (não nested object) documentado
- **M7** — `modo2-riscos-flagger.md`: pré-passo `Read tool` obrigatório nos 3 arquivos paralelos
- **M8** — `modo2-riscos-flagger.md`: instrução de usar tabelas em vez de YAML expandido (~30% menos tokens)
- **M9** — Resolvido por H1 (Read tool obrigatório resolve typo de path)
- **M10** — `modo3-vd002-evaluator.md`: reforçado formato objeto `{kb_id, rev, sections}` em knowledge_bindings_used
- **M11** — Esclarecimento sobre campos extras informacionais aceitos (decisão schema additionalProperties pendente)

### Novidade: Modo 4-MVP (Entregáveis)

🆕 **NOVO**: `verticals/eav/prompts/modo4-entregaveis-mvp.md` — agente que consolida Modo 1+2+3 em 3 entregáveis distribuíveis ao líder PTC:

1. **`RTC-resumo-executivo.md`** — 11 seções, 2-3 páginas, leitura em 5 min
2. **`VD-002-matriz-21x6.csv`** — planilha simples (abre em Excel/Google Sheets)
3. **`reuniao-fechamento-slides.md`** — slides Marp/Slidev/Pandoc-ready

Caso-zero SAIPEM já tem os 3 entregáveis pré-populados em `projetos/P-saipem-lapa-sw-flets-ilt/entregaveis/`.

**Roadmap Sub-projeto 1.5** (deferred): versões profissionais via Python local:
- `RTC.docx` (python-docx + paleta DELP `#C00000`)
- `VD-002.xlsx` (openpyxl + gráficos radar e bar)
- `reuniao-fechamento.pptx` (python-pptx + template DELP)

### Findings LOW (11) — não aplicados (oportunística)

L1-L11 documentados em `outputs/feedback/2026-05-22-smoke-test-findings-consolidados.md`. Sem impacto na 1ª execução produtiva.

---

## Conteúdo desta versão

| Pasta | Arquivos | Conteúdo |
|---|---:|---|
| `prompts/` | **12** | 11 agentes existentes + novo `modo4-entregaveis-mvp.md` |
| `workflows/` | 3 | modo1-checklist, modo2-masterplan, modo3-vd002 |
| `knowledge/kb/` | 8 | DELP-KB-01 a 07 + CUSTOM_INSTRUCTIONS_ANALISTA_PTC |
| `knowledge/templates/` | 3 | MASTERPLAN, VD-002, red-team-checklist |
| `knowledge/exemplos/` | 1 | RTC SAIPEM referência |
| `projetos/P-saipem-lapa-sw-flets-ilt/` | preservado | Caso-zero pré-populado + outputs Modo 1+2+3 + entregáveis Modo 4-MVP |
| `projetos/_template_/` | preservado | Molde p/ novos projetos |
| `outputs/audit/` | preservado | Histórico audit_events da 1ª execução smoke test |
| `outputs/cost/` | preservado | Histórico cost_events |
| `outputs/feedback/` | preservado | 2 arquivos: findings consolidados + modo1 |

---

## Como testar v0.2.0

1. **Limpar outputs Modo 1+2+3 do caso-zero SAIPEM** (preservar inputs/, context/, entregaveis/):
   ```powershell
   Remove-Item -Recurse projetos\P-saipem-lapa-sw-flets-ilt\analises\modo1\*
   Remove-Item -Recurse projetos\P-saipem-lapa-sw-flets-ilt\analises\modo2\*
   Remove-Item -Recurse projetos\P-saipem-lapa-sw-flets-ilt\analises\modo3\*
   ```
2. Abrir Claude Code na pasta `eav-piloto/` (`claude .`)
3. Digitar: "rode o Modo 1 no projeto P-saipem-lapa-sw-flets-ilt"
4. Comparar outputs com v0.1.0 — esperar:
   - ✅ `agent_version: 0.1.0-draft` corretamente reportado
   - ✅ `docs_total` aritmeticamente consistente com matriz
   - ✅ `confidence` calculada com `ajuste_completude` (não "desconto soft")
   - ✅ Modo 2 redteam usando Read tool antes de auditar
   - ✅ Modo 3 incluindo FLAG-R-029 (CGF liability) nos alertas P1
5. Após Modo 3, rodar Modo 4-MVP:
   ```
   rode o Modo 4-MVP no projeto P-saipem-lapa-sw-flets-ilt
   ```
   Gera 3 arquivos em `entregaveis/`.

---

## Histórico de versões

| Versão | Data | Sumário |
|---|---|---|
| **v0.7.0** | 2026-05-25 | +§0 Resumo Executivo (parágrafo + 7 fatos determinísticos) · +§3.5 Ficha Técnica (12 specs subsea expansíveis). 16 seções totais. |
| **v0.6.0** | 2026-05-25 | 4o entregavel: dashboard HTML interativo (~4.6 MB self-contained, sidebar+scroll-spy, 12 visualizacoes). Refator builders/ + html_sections/. Vendor pinned. |
| **v0.3.0** | 2026-05-23 | Sub-projeto 1.5 entregue: Modo 4 full (.docx/.xlsx/.pptx production-grade via Python determinístico; paleta DELP #C00000); 13º agente runtime; nova pasta `scripts/` |
| v0.2.1 | 2026-05-23 | M10 retro-fix (phantom corrigido) + smoke test dinâmico completo validando 13 fixes em vivo + 4 novos findings catalogados |
| v0.2.0 | 2026-05-23 | 15 fixes (4 HIGH + 11 MEDIUM) + Modo 4-MVP entregáveis — **descontinuada** dentro de horas pelo phantom M10 |
| v0.1.0 | 2026-05-22 | Versão piloto inicial — Modos 1+2+3 com SAIPEM Lapa SW |

---

## Próximas versões previstas

- **v0.3.0** — após 1ª execução real do analista com pdf-extractor habilitado. Espera-se calibração de:
  - red_heuristics dos specialists baseadas em dados reais
  - target KPIs ajustados (items_confirmados, flags_bloqueantes)
  - clareza dos cards de fechamento
- **v0.5.0** — Modo 4 expandido (Sub-projeto 1.5): `.docx` + `.xlsx` + `.pptx` profissionais via Python local
- **v1.0.0** — após validação ≥3 propostas reais

---

## Como solicitar nova versão

Contate a equipe de engenharia DELP com:
1. Esta versão (`v0.2.0`)
2. Feedbacks coletados em `outputs/feedback/`
3. Eventuais bugs/screenshots
