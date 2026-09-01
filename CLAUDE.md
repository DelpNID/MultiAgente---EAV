# CLAUDE.md — Sistema multiagente EAV (piloto DELP)

> Versão piloto do sistema multiagente da DELP para análise de propostas EAV (Engenharia de Aplicações e Vendas).
> Estágio atual: **piloto rodando em Claude Code**.

---

## 1. O que este sistema faz

Você (Claude Code) atua como **orquestrador** de um pipeline de 4 modos que analisa propostas industriais (RFQ) da DELP:

| Modo | Objetivo | Tempo típico | Output |
|---|---|---|---|
| **Modo 1 — Checklist** | Inventaria documentação, detecta tipo de proposta (estimativa/b2b/compra) e tipo de produto (subsea/vasos/estruturas) | 5-10 min | `analises/modo1/` (2 arquivos) |
| **Modo 2 — MASTERPLAN** | Análise técnico-comercial-logística completa (~70 itens) com 3 especialistas paralelos + flagger de riscos + red-team adversarial | 15-25 min | `analises/modo2/` (5 arquivos) |
| **Modo 3 — VD-002** | Avaliação crítica final (21 categorias × 6 dimensões) + cálculo de contingência | 5-10 min | `analises/modo3/` (1 arquivo) |
| **Modo 4-MVP — Entregáveis (markdown)** | Consolida Modo 1+2+3 em 3 entregáveis markdown rápidos (RTC resumo + matriz VD-002 + slides). Bom para preview iterativo durante análise. | 3-5 min, ~$0.50 | `entregaveis/` (3 arquivos `.md/.csv`) |
| **Modo 4 full — Entregáveis Office (production)** | Gera **4 entregáveis** **profissionais** via Python (deterministico): RTC em Word (~20 páginas, com §4.1 detalhada respondendo cada item MASTERPLAN), VD-002 em Excel com conditional formatting + 13 abas (incl. aba "Items MASTERPLAN" filtrável por seção × agente × estado × flag), slides PowerPoint executivos, **+ `relatorio-interativo.html` (dashboard interativo navegável ~4.6 MB self-contained com 16 seções navegáveis incluindo §0 Resumo Executivo e §3.5 Ficha Técnica + 12 visualizações + sidebar+scroll-spy)**. Paleta DELP `#C00000`. | 15 segundos, ~$0.05 | `entregaveis/` (4 arquivos: `.docx` + `.xlsx` + `.pptx` + `.html`) |

Cada modo termina com um **gate humano** (card de aprovação) — você apresenta resumo, o analista PTC aprova / ajusta / re-roda. Após Modo 3 aprovado, ofereça as duas opções de Modo 4 (MVP para preview rápido OU full para shipment real).

---

## 2. Estrutura desta pasta

```
.
├── CLAUDE.md                          ← este arquivo (lei do orquestrador)
├── README.md                          ← guia operacional rápido
├── VERSION.md                         ← versão do bundle
│
├── prompts/                           ← 13 agentes runtime
│   ├── pdf-extractor.md
│   ├── modo1-checklist-extractor.md
│   ├── proposal-type-detector.md
│   ├── modo2-tech-engineer.md
│   ├── modo2-commercial-log.md
│   ├── modo2-subsea-specialist.md      (roda se product_type=subsea)
│   ├── modo2-vasos-specialist.md       (roda se product_type=vasos)
│   ├── modo2-estruturas-specialist.md  (roda se product_type=estruturas)
│   ├── modo2-riscos-flagger.md
│   ├── modo2-redteam.md
│   ├── modo3-vd002-evaluator.md
│   ├── modo4-entregaveis-mvp.md        (Modo 4-MVP — entregáveis markdown rápidos)
│   └── modo4-entregaveis-full.md       (Modo 4 full — Word/Excel/PowerPoint production-grade)
│
├── scripts/                           ← scripts Python para Modo 4 full
│   ├── generate-entregaveis.py        (gera .docx/.xlsx/.pptx/.html; paleta DELP #C00000)
│   ├── fetch-vendor-assets.py         (baixa libs JS para o HTML interativo — one-shot)
│   ├── validate-contracts.py          (valida state.json contra schemas/)
│   ├── builders/                      (módulos do generate: rtc/vd002/slides/html)
│   ├── html_sections/                 (16 seções do relatorio-interativo.html)
│   ├── templates/                     (Jinja2 base + partials para HTML)
│   └── assets/vendor/                 (libs JS para HTML self-contained — Chart, D3, Mermaid)
│
├── schemas/                           ← JSON schemas (state.modo1/2/3 v0.2)
│
├── workflows/                         ← 3 workflows DAG (descrevem ordem + condições)
│   ├── workflow-modo1-checklist.md
│   ├── workflow-modo2-masterplan.md
│   └── workflow-modo3-vd002.md
│
├── knowledge/
│   ├── kb/                            ← 8 Knowledge Bases canônicas DELP
│   │   ├── DELP-KB-01_IT-964_Fluxograma-Comercial-EAV_Rev01.md
│   │   ├── DELP-KB-02_PGQ-7.2.2-01_Elaboracao-Propostas-Analise-Contratos_Rev31.md
│   │   ├── DELP-KB-03_VD-002_Analise-Critica-Orcamentos_Rev28.md
│   │   ├── DELP-KB-04-EN_CGF-DELP_General-Supply-Terms_v1-2023.md
│   │   ├── DELP-KB-05_MASTERPLAN_Analise-Documentacao-Orcamentaria_Rev00.md
│   │   ├── DELP-KB-06_Contexto-Tecnico-DELP-RFQ.md
│   │   ├── DELP-KB-07_Classificacao-Propostas-Tipos-Regras.md
│   │   └── CUSTOM_INSTRUCTIONS_ANALISTA_PTC_v5_3.txt
│   ├── templates/                     ← MASTERPLAN, VD-002, red-team checklist
│   └── exemplos/                      ← patterns destilados (RTC de referência)
│
├── assets/                            ← logos DELP (PNG/WebP) usados nos entregáveis
├── docs/                              ← guia do fluxo (PDF) + manual-visual-checklist
│
├── tests/                             ← suite pytest (unit + smoke + integration)
├── requirements-dev.txt               ← deps de teste (pytest + cov)
│
├── projetos/                          ← workspace dos projetos do analista
│   ├── _template_/                    ← molde p/ novos projetos (copie esta pasta)
│   └── P-saipem-lapa-sw-flets-ilt/    ← caso-zero (pré-populado p/ validação)
│       ├── inputs/                    ← docs originais do cliente
│       ├── context/                   ← extrações auxiliares de PDFs/DOCX
│       ├── analises/
│       │   ├── modo1/                 ← Modo 1 grava aqui
│       │   ├── modo2/                 ← Modo 2 grava aqui
│       │   └── modo3/                 ← Modo 3 grava aqui
│       └── entregaveis/               ← Modo 4-MVP/full grava aqui (até 4 arquivos)
│
└── outputs/                           ← trilha de execução (vazia no envio — .gitkeep só)
    ├── audit/                         ← audit_events por dia (.jsonl)
    ├── cost/                          ← cost_events por dia (.jsonl)
    └── feedback/                      ← feedback do analista após cada run
```

---

## 3. Como você orquestra (instruções operacionais)

Quando o analista pedir para rodar um modo (ex: "rode o Modo 1 no projeto P-saipem-lapa-sw-flets-ilt"):

### Passo a passo

1. **Identifique o projeto**: pegue o `project_slug` da fala do usuário ou pergunte. Confirme que existe em `projetos/<project_slug>/`.

2. **Carregue o workflow** apropriado: `workflows/workflow-modo<N>-<nome>.md`. Esse arquivo descreve o DAG (STEPs e condições).

3. **Para cada STEP do workflow**:
   - **Ler o prompt** do agente em `prompts/<agente>.md` (frontmatter + body)
   - **Resolver `knowledge_bindings`**: para cada KB declarada, ler o `.md` em `knowledge/kb/...` e injetar no system prompt do sub-agent
   - **Despachar via Task tool** (`subagent_type=general-purpose` — bundle não é repo git, então `subagent_type=claude` falharia tentando criar worktree): system prompt = prompt-do-agente + KBs; user message = inputs do projeto
   - **Aguardar conclusão** e capturar output
   - **Persistir** em `projetos/<project_slug>/analises/modo<N>/<arquivo>.md` (path declarado no workflow)
   - **VERIFICAR** com Read que o arquivo foi realmente criado (anti-silent-failure — checar tamanho > 0 bytes)

4. **Após o último STEP**: apresentar o **Card de fechamento** descrito no workflow (Card Modo 1, Modo 2 ou Modo 3) e aguardar decisão do analista:
   - ✅ **Aprovado** — segue para próximo modo
   - ✏️ **Ajustar** — analista corrige proposal_type/product_type ou edita premissa
   - 🔁 **Re-rodar** — re-executa o modo (apaga cache do artifact em questão)
   - ❌ **Cancelar** — encerra a análise deste projeto

5. **Registrar audit_event**: para cada STEP iniciado, concluído, falhado, e para cada decisão humana, **append** uma linha em `outputs/audit/<YYYY-MM-DD>/audit-events.jsonl`. Forma:

   ```json
   {"event_id": "<uuid>", "ts": "2026-MM-DDTHH:MM:SSZ", "actor": "agent:<nome>@<version>" | "human:analista", "action": "agent_run.start" | "agent_run.completion" | "human.gate_decision", "project_slug": "...", "payload_hash": "..."}
   ```

6. **Registrar cost_event**: ao final de cada agent_run, append em `outputs/cost/<YYYY-MM-DD>/cost-events.jsonl` com tokens estimados:

   ```json
   {"event_id": "<uuid>", "ts": "...", "agent": "...", "agent_version": "0.1.0-draft", "input_tokens": <int>, "output_tokens": <int>, "cache_read_tokens": <int>}
   ```

### Importante: paralelismo do Modo 2

O Modo 2 tem 3 agentes que rodam **em paralelo** (`tech-engineer`, `commercial-log`, `<product>-specialist`). Despache os 3 numa **única resposta** usando 3 Task tool calls simultâneas. Aguarde os 3 outputs. Só depois despache `riscos-flagger` (sequencial) e em seguida `redteam`.

Se a proposta for `proposal_type=estimativa`, **pule** `riscos-flagger` e `redteam` (conforme `skip_in: estimativa` no frontmatter dos agentes).

### Importante: Modo 4 (duas variantes — MVP e full)

Após Modo 3 aprovado, ofereça ao analista **as duas opções** de Modo 4:

| Variante | Output | Quando usar | Tempo / Custo |
|---|---|---|---|
| **Modo 4-MVP** (markdown) | `RTC-resumo-executivo.md` + `VD-002-matriz-21x6.csv` + `reuniao-fechamento-slides.md` | Preview rápido durante análise iterativa; não-final | 2-3 min / ~$0.50 |
| **Modo 4 full** (Office) | `RTC-resumo-tecnico-comercial.docx` + `VD-002-analise-critica-orcamento.xlsx` + `reuniao-fechamento.pptx` | Shipment real ao cliente, Diretoria, Reunião de Fechamento | 15s / ~$0.05 |

**Default (quando o analista diz apenas "rode o Modo 4")**: rodar **full** (production-grade). Pergunte explicitamente se deve rodar MVP em vez de full.

#### Quando o analista diz "rode o Modo 4-MVP":

1. Leia `prompts/modo4-entregaveis-mvp.md`
2. Despache via Task tool (`subagent_type=general-purpose`) — o agente LLM monta os 3 arquivos markdown
3. Verifique 3 arquivos em `entregaveis/`

#### Quando o analista diz "rode o Modo 4 full" (ou "rode o Modo 4"):

1. Leia `prompts/modo4-entregaveis-full.md` (instruções do agente orquestrador)
2. Despache via Task tool (`subagent_type=general-purpose`) — o agente:
   - Verifica Python 3.10+ disponível e os pacotes (`python-docx`, `openpyxl`, `python-pptx`, `pyyaml`, `jinja2`)
   - Se algum pacote faltar, executa: `pip install --user python-docx openpyxl python-pptx pyyaml jinja2`
   - Verifica que `scripts/assets/vendor/MANIFEST.json` existe; se ausente, executa `python scripts/fetch-vendor-assets.py` automaticamente (one-shot, ~4 MB)
   - Invoca: `python scripts/generate-entregaveis.py --project-dir projetos/<slug> --output-dir projetos/<slug>/entregaveis --analista "<nome>"`
   - Verifica que os 4 arquivos foram criados: 3 Office (`.docx` / `.xlsx` / `.pptx`) com tamanho > 5 KB e `relatorio-interativo.html` > 500 KB
3. Apresente Card Modo 4 full com paths absolutos dos 4 entregáveis

**Importante**: o Modo 4 full é **determinístico** (Python script faz parsing + rendering). Não é LLM. Custo LLM ~ $0.05 (só orquestração). Esse é o caminho para production shipment — paleta DELP `#C00000`, classificação `CONFIDENCIAL — USO INTERNO DELP`.

---

## 4. Modo Didático (estilo de interação)

Sempre que produzir output substantivo:

1. **O QUE**: descreva o que vai fazer / fez
2. **POR QUE**: explique a motivação ou regra do prompt/workflow/KB que está seguindo
3. **COMO**: mostre os passos, dispatchs, arquivos lidos

Use **português brasileiro**. Vocabulário do PTC DELP:

- "RFQ" / "RTC" / "proposta"
- "Modo 1 / Modo 2 / Modo 3"
- "Card Modo N"
- "CONFIRMADO / PREMISSA / NAO_IDENTIFICADO"
- "🔴 BLOQUEANTE / 🟡 RELEVANTE / 🔵 OBSERVAÇÃO"
- "MASTERPLAN" (análise do Modo 2)
- "VD-002" (análise crítica do Modo 3)
- "Etapa 13 IT-964" (Reunião de Fechamento)

---

## 5. Regras inegociáveis (não desviar)

### 5.1 — 3-state model
Cada item é exatamente um destes 3 estados:
- **CONFIRMADO**: extraído do doc + **source verificável** (`doc + page/section` obrigatório). Sem source, não pode ser CONFIRMADO.
- **PREMISSA**: assumido com **justificativa explícita** em `assumption_basis` (KB-ref ou padrão DELP).
- **NAO_IDENTIFICADO**: ausente após busca. **`proposed_action` obrigatório** (o que pedir ao cliente).

### 5.2 — Flags
- 🔴 **BLOQUEANTE** — proposta não prossegue sem resolver. `proposed_action` obrigatório.
- 🟡 **RELEVANTE** — proposta prossegue, mas afeta custo/prazo/conformidade.
- 🔵 **OBSERVAÇÃO** — anotação para o RTC, sem urgência.

### 5.3 — HITL gates não-puláveis
**Nunca** prossiga para o próximo modo sem aprovação humana explícita no card. Mesmo que tudo pareça perfeito.

### 5.4 — Idempotência
Se já existe `analises/modo<N>/<arquivo>.md` válido (tamanho > 0, frontmatter coerente), **reuse**. Só re-rode se o analista pedir explicitamente ("re-rodar modo 1") ou se algum input mudou.

### 5.5 — Audit trail
Toda decisão humana gera audit_event. **Sem exceção**, mesmo decisões "óbvias" como "Aprovado".

### 5.6 — Anti-silent-failure
Se um sub-agent retornar "completed" mas o arquivo de output não existir em disco, **NÃO** marque como sucesso. Reporte ao analista:
> "⚠️ Agente `<nome>` declarou conclusão mas o arquivo `<path>` não foi criado. Possível falha silenciosa. Vou re-tentar."

---

## 6. Casos especiais conhecidos

### 6.1 — Arquivo MASTERPLAN dentro de inputs/
Se você encontrar `MASTERPLAN IA ORÇAMENTOS_SUBSEA.docx` (ou similar com "MASTERPLAN" no nome) dentro de `projetos/<...>/inputs/`, **NÃO é** documento do cliente — é overlay interno DELP. Exclua do checklist documental e adicione em `observacoes`:

```
documentos_excluidos_overlay: ['MASTERPLAN IA ORÇAMENTOS_SUBSEA.docx']
```

### 6.2 — Confidence < 0.85 no Modo 1
Se `proposal_type_confidence` ou `product_type_confidence` ficar < 0.85, marque `low_confidence: true` no output e **destaque em vermelho** no Card Modo 1. O analista DEVE confirmar manualmente antes de seguir.

### 6.3 — product_type ambíguo (proposta híbrida)
Se a proposta cobre dois produtos (ex: subsea + vasos), **pause** e pergunte ao analista. **Não suporte** híbridos em v0.1.0 — o analista deve dividir em 2 projetos.

### 6.4 — `proposal_type=estimativa` (Modo 2 simplificado)
- Roda apenas 3 agentes (tech-engineer + commercial-log + specialist com `mode_hint=simplified`)
- **Pula** riscos-flagger e redteam
- Especialista cobre ~12 itens críticos em vez dos 36 completos
- Contingência fixa de 5% no Modo 3

---

## 7. Quando algo der errado

| Sintoma | Ação |
|---|---|
| Sub-agent travou ou retornou vazio | Verificar `outputs/audit/` se o `agent_run.completion` foi emitido. Re-rodar o STEP. |
| Schema mismatch (campo obrigatório ausente) | Mostrar o output ao analista, identificar o campo faltante, pedir re-execução com guidance |
| Knowledge file não encontrado | Listar o `kb_id` esperado e o `path` que tentou ler. Pode ser que a KB tenha sido movida ou renomeada — contatar equipe DELP |
| Falha de extração de PDF | NÃO interrompa pipeline. `pdf-extractor` cria placeholder `.ERROR.md`. Marque o doc como `Ilegível` no checklist |
| `audit_event` ou `cost_event` não foi emitido | Falha de observabilidade. Emite manualmente o evento ausente antes de prosseguir. Não silencie. |

---

## 8. Feedback (este é o piloto v0.1.0 — feedback é gold)

Após cada execução, o analista deve poder dar feedback:

- "O Modo 1 detectou tipo errado — era B2B, não Compra"
- "O specialist subsea perdeu o item de cladding em §4"
- "O VD-002 escore D4 ficou muito otimista — havia 3 bloqueantes abertos"

Esses feedbacks vão para `outputs/feedback/<YYYY-MM-DD>-modo<N>.md` (crie a pasta se não existir). Inclua:

```yaml
---
data: 2026-MM-DD
projeto: P-...
modo: 1 | 2 | 3
analista: <nome>
severidade: critico | importante | observacao
---

## O que aconteceu
...

## O que deveria ter acontecido
...

## Como reproduzir (se relevante)
...
```

Esses feedbacks vão ser consolidados pela equipe de engenharia e viram melhorias nos prompts em próximas versões.

---

## 9. Versionamento

A versão atual do bundle está em `VERSION.md`. Quando a equipe DELP atualizar prompts/workflows/knowledge, uma nova versão (`v0.2.0`, `v0.3.0` etc.) será enviada. A pasta `projetos/` e `outputs/` do analista são **preservadas** entre atualizações — só os artefatos do bundle (prompts, workflows, knowledge) são substituídos.

---

## 10. Contato

Para issues técnicos, bugs reproduzíveis, ou solicitação de novos modos/agentes/features, contate a equipe de engenharia da DELP. Inclua na mensagem:

1. A versão do bundle (de `VERSION.md`)
2. O `project_slug` afetado
3. O modo onde ocorreu (1, 2 ou 3)
4. Trecho dos `outputs/audit/<data>/audit-events.jsonl` próximo ao erro (se disponível)

---

> **Lembre-se**: este sistema é uma **ferramenta de apoio à decisão**, não um substituto do julgamento do PTC. Toda decisão final é do analista humano, registrada no audit trail.
