# Sistema multiagente EAV — Piloto DELP

Bem-vindo. Esta pasta contém o **piloto v0.x** do sistema multiagente da DELP para análise de propostas EAV (Engenharia de Aplicações e Vendas).

---

## Primeira execucao

Antes do primeiro Modo 4 full, baixe os assets vendor (Chart.js, Mermaid, D3, Inter font - ~4 MB):

```bash
python scripts/fetch-vendor-assets.py
```

Esse comando e one-shot. Subsequentes execucoes do Modo 4 reusam os assets locais.

---

## 🚀 Quick start (5 minutos)

### 1. Pré-requisitos
- Claude Code instalado (https://claude.ai/code)
- Esta pasta (`eav-piloto/`) num lugar do seu disco onde você consegue rodar comandos

### 2. Abra Claude Code nesta pasta

Abra terminal/PowerShell, navegue até esta pasta e rode:

```powershell
claude .
```

Ou abra a pasta no Claude Code Desktop e clique "Open in Claude Code".

### 3. Rode a primeira análise (caso-zero SAIPEM)

Digite no Claude Code:

```
rode o Modo 1 no projeto P-saipem-lapa-sw-flets-ilt
```

O Claude vai:
1. Ler o workflow `workflows/workflow-modo1-checklist.md`
2. Listar documentos em `projetos/P-saipem-lapa-sw-flets-ilt/inputs/`
3. Despachar `pdf-extractor` (se houver PDFs sem extração)
4. Despachar `modo1-checklist-extractor`
5. Despachar `proposal-type-detector`
6. Apresentar **Card Modo 1** para você revisar e aprovar

Tempo esperado: **5-10 minutos**.

### 4. Aprove (ou ajuste) o Card

No Card Modo 1 você verá:
- Tabela de documentos (Recebido × Crítico/Importante/Referência)
- Tipo de proposta detectado (estimativa / b2b / compra)
- Tipo de produto detectado (subsea / vasos / estruturas)
- Lacunas críticas (documentos esperados mas ausentes)

Responda no chat:
- `aprovado` → segue para Modo 2
- `ajustar: proposal_type=b2b` → corrige antes de seguir
- `re-rodar modo 1` → re-executa com alterações
- `cancelar` → encerra a análise

### 5. Continue para Modos 2 e 3

Após Modo 1 aprovado:

```
rode o Modo 2
```

E depois:

```
rode o Modo 3
```

Cada um pausa para seu gate de aprovação.

---

## 📁 Estrutura da pasta

```
.
├── CLAUDE.md                       ← lei do orquestrador (NÃO EDITE)
├── README.md                       ← este arquivo
├── VERSION.md                      ← versão do bundle
│
├── prompts/                        ← 11 agentes (NÃO EDITE — vem da equipe DELP)
├── workflows/                      ← 3 workflows DAG (NÃO EDITE)
├── knowledge/                      ← KBs + templates (NÃO EDITE)
│
├── projetos/                       ← AQUI VOCÊ TRABALHA
│   ├── _template_/                 ← molde p/ novos projetos
│   └── P-saipem-lapa-sw-flets-ilt/ ← caso-zero (pré-populado)
│
└── outputs/                        ← trilha automática (deixe o Claude gerenciar)
    ├── audit/                      ← audit_events
    ├── cost/                       ← tokens consumidos
    └── feedback/                   ← seu feedback após cada run
```

**Regra principal**: você só edita coisas em `projetos/`. As pastas `prompts/`, `workflows/`, `knowledge/` são da equipe DELP e vêm em cada nova versão do bundle. Editar localmente = perde mudanças quando vier nova versão.

---

## 🆕 Adicionando um novo projeto

1. **Copie a pasta template**:
   ```powershell
   Copy-Item -Recurse projetos\_template_ projetos\P-<seu-projeto>
   ```
   Convenção do nome: `P-` + descrição curta em minúsculas, sem espaços. Ex: `P-equinor-skid-ml001`.

2. **Coloque os documentos do cliente** em `projetos\P-<seu-projeto>\inputs\`:
   - Sub-pastas: `01-proposta-anexos/`, `08-desenhos-documentos/`, `09-especificacoes-tecnicas/` (padrão DELP)
   - Formatos suportados: PDF, DOCX, XLSX
   - Formatos NÃO suportados: `.dwg` (CAD), `Thumbs.db` (são ignorados)

3. **Peça ao Claude Code**:
   ```
   rode o Modo 1 no projeto P-<seu-projeto>
   ```

---

## 📊 Outputs típicos

Após rodar os 3 modos, sua pasta de projeto vai ter:

```
projetos/P-<seu-projeto>/
├── inputs/                                    ← seus docs originais
├── context/                                   ← extrações de PDFs (pdf-extractor)
├── analises/
│   ├── modo1/
│   │   ├── checklist-documental.md            ← tabela 3×3
│   │   └── tipo-detectado.json                ← proposal_type + product_type
│   ├── modo2/
│   │   ├── tech-engineer.md                   ← §1-3 (Identificação, Escopo, Normas)
│   │   ├── commercial-log.md                  ← §9-10 (Logística, Comercial)
│   │   ├── <product>-specialist.md            ← §4-8 (Materiais, Soldagem, END, Pintura, Doc)
│   │   ├── riscos-flagger.md                  ← §11 + flags + VD-002 §1-9 draft
│   │   └── redteam.md                         ← audit adversarial
│   └── modo3/
│       └── vd002.md                           ← 21 cat × 6 dim + contingência + alertas
└── entregaveis/                               ← RTC final (Modo 4 — futuro)
```

---

## 💡 Feedback (este é o **piloto** — feedback é essencial)

Após cada execução, registre observações em `outputs/feedback/`:

```powershell
# Claude pode criar isso para você, ou você cria manualmente:
notepad outputs\feedback\2026-05-22-modo1-feedback.md
```

Coisas valiosas para reportar:
- ✅ **Acertos**: o que funcionou bem (não só falhas)
- ❌ **Erros de detecção**: tipo errado, item perdido, premissa frouxa
- 🐌 **Lentidão**: quanto tempo levou; se ficou inaceitável
- 💰 **Custo**: se algum modo parece ter gasto muitos tokens (veja `outputs/cost/`)
- 🤔 **Confuso**: cards mal formatados, mensagens difíceis de entender

A equipe DELP consolida e vira melhorias na próxima versão do bundle.

---

## ⚠️ Limitações conhecidas (v0.x)

- Suporta **apenas 1 produto** por proposta (subsea OU vasos OU estruturas — não híbrido). Para híbrido, divida em 2 projetos.
- **Modo 4** (RTC formatter — produzir `.docx` final) **não está disponível** ainda. Os outputs do Modo 3 são markdown — copie/cole para o RTC manualmente.
- **Modo 5** (Chat técnico persistente sobre projetos passados) também ainda não existe.
- Schemas YAML (validação técnica de outputs) não são expostos. Se houver erro de validação, a equipe DELP investiga.
- Sistema **single-tenant** (só DELP). Multi-tenant fica para a versão SaaS futura.

---

## 🆘 Quando algo der errado

| Problema | O que fazer |
|---|---|
| Claude Code não está orquestrando — só responde com texto | Verifique se está aberto **nesta pasta** (`eav-piloto/`) e não numa pasta-pai |
| "Não encontro o workflow" | Confirme que existe `workflows/workflow-modo1-checklist.md` na pasta |
| "Não encontro a KB X" | A KB sumiu? Re-baixe a versão do bundle da equipe DELP |
| Sub-agent travou | Cancele com Ctrl+C, peça "re-rodar modo X" |
| Modo 1 detectou tipo errado | Use `ajustar: proposal_type=X, product_type=Y` no Card Modo 1 |
| Quero parar tudo | `cancelar` no card atual, ou Ctrl+C |

---

## 📞 Contato

**Equipe de engenharia DELP** — para bugs, novas features, ou para receber novas versões do bundle.

Inclua na mensagem:
1. A versão (veja `VERSION.md`)
2. O `project_slug` afetado
3. O modo onde ocorreu o problema
4. Print do erro ou trecho do `outputs/audit/<data>/audit-events.jsonl`

---

## 📜 Histórico de versões

| Versão | Data | O que mudou |
|---|---|---|
| v0.x.0 | (veja VERSION.md) | Versão inicial do piloto — Modos 1+2+3 |

Versões futuras virão com changelog específico.

---

> 🤖 **Lembrete final**: este sistema é uma **ferramenta de apoio à decisão**, não um substituto. Toda decisão final é sua — o sistema só te dá um draft acelerado de algo que levaria dias para fazer manualmente.
