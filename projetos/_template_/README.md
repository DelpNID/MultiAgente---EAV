# Template de projeto novo

Copie esta pasta inteira para `projetos/P-<seu-projeto>/`, coloque os documentos do cliente em `inputs/`, e peça ao Claude Code para rodar o Modo 1.

## Como usar

### 1. Copiar o template

No PowerShell, dentro da pasta `eav-piloto/`:

```powershell
Copy-Item -Recurse projetos\_template_ projetos\P-<seu-projeto>
```

**Convenção de nome**: `P-` + descrição curta em minúsculas-com-hífens. Exemplos:
- `P-equinor-skid-ml001`
- `P-petrobras-vasos-replan`
- `P-saipem-lapa-sw-flets-ilt`

### 2. Adicionar inputs

Coloque os documentos do cliente em `projetos/P-<seu-projeto>/inputs/`.

Padrão DELP recomendado (sub-pastas):
- `01-proposta-anexos/` — CP, TP, anexos comerciais
- `02-anexos-tecnicos/` — quando houver anexos auxiliares
- `08-desenhos-documentos/` — drawings (DWG, PDFs de desenho), matrizes
- `09-especificacoes-tecnicas/` — ETs, normas, sub-anexos numerados

Formatos suportados:
- ✅ PDF, DOCX, XLSX (extraídos automaticamente pelo `pdf-extractor`)
- ⚠️ DWG (CAD) — não suportado em v0.1.0 (deferred Stage 3)
- ❌ Thumbs.db, .DS_Store, .tmp — ignorados silenciosamente

### 3. Rodar o pipeline

No Claude Code aberto na pasta `eav-piloto/`:

```
rode o Modo 1 no projeto P-<seu-projeto>
```

O Claude vai despachar agentes, criar arquivos em `analises/modo1/`, e apresentar o **Card Modo 1** para você aprovar.

Após aprovação:

```
rode o Modo 2
```

E depois:

```
rode o Modo 3
```

## Estrutura desta pasta

```
_template_/
├── README.md                       ← este arquivo
├── inputs/                         ← AQUI VOCÊ COLOCA OS DOCS DO CLIENTE
├── context/                        ← extrações auxiliares (pdf-extractor preenche)
├── analises/                       ← outputs dos modos (Claude preenche)
│   ├── modo1/                      ← checklist + tipo detectado
│   ├── modo2/                      ← MASTERPLAN (5 arquivos)
│   └── modo3/                      ← VD-002 + contingência
└── entregaveis/                    ← RTC final (Modo 4 — futuro)
```

## Dica

Quando você copiar este template para um novo projeto, **delete este arquivo `README.md`** dentro da nova pasta — ele só faz sentido no `_template_/`.
