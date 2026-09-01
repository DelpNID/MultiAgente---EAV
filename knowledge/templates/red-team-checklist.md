# Template — Red-Team Checklist (consumido por `modo2-redteam`)

> **Uso**: lista de padrões adversariais que o `modo2-redteam` auditor verifica nos outputs dos 4 agents do Modo 2 (tech-engineer, commercial-log, specialist, riscos-flagger).
>
> **Objetivo**: catchar 4 tipos de falha que IA cometé com frequência:
> 1. **Alucinação** — citar norma ou fato não presente nos inputs
> 2. **Premissa frouxa** — assumir sem `assumption_basis` justificável
> 3. **Contradição interna** — 2 items dizem coisas opostas
> 4. **NAO_IDENTIFICADO órfão** — sem `proposed_action` quando crítico

---

## 1. Padrões a auditar

### 1.1 Anti-alucinação (norma/cita)

Para cada `norm_cited` em qualquer item:

- [ ] A norma está declarada em `external_norms_consulted` no frontmatter do agent?
- [ ] A norma aparece em pelo menos 1 dos `input_refs` ou `knowledge_bindings_used`?
- [ ] O `value` do item não inventa números de uma seção que não foi citada (ex: "ASME IX §QW-451" — verificar se §QW-451 está nos inputs)?

**Violação** → rebaixar item para `state=PREMISSA` com `redteam_downgraded_from=CONFIRMADO` e `flag_reason='alucinação detectada — norma citada sem source verificável'`.

### 1.2 Anti-premissa frouxa

Para cada item com `state=PREMISSA`:

- [ ] Campo `assumption_basis` existe e tem ≥ 10 caracteres?
- [ ] `assumption_basis` cita KB-ID OU padrão DELP histórico OU norma específica?
- [ ] A premissa não contradiz nenhum item `CONFIRMADO` de outro agent paralelo?

**Violação** (premissa frouxa) → manter `state=PREMISSA`, adicionar `flag=relevante` + `flag_reason='premissa sem base verificável — humano deve validar'`.

### 1.3 Anti-contradição (cross-agent)

Comparar todos os 4 outputs do Modo 2:

| Item em A diz... | Item em B diz... | Conflito? |
|---|---|---|
| §4.2 Material = "X65 PSL2" CONFIRMADO | §5.1 Processo = "SMAW para X70" CONFIRMADO | ✅ contradição material |
| §3.2 Norma = "N-133 Rev.G" CONFIRMADO | §5.3 PWHT = "obrigatório por N-133 Rev.H" CONFIRMADO | ✅ contradição rev |
| §9.1 INCOTERM = "DDP" CONFIRMADO | §10.1 Pagamento = "FOB liberado" CONFIRMADO | ✅ contradição commercial |

**Violação** → registrar em `redteam.contradicoes_encontradas[]` com:
```yaml
- agente_a: modo2-tech-engineer
  item_a: m2.tech.3.2
  agente_b: modo2-subsea-specialist
  item_b: m2.subsea.5.3
  conflito: 'Revisão de N-133 incompatível (Rev.G vs Rev.H)'
  recomendacao: 'Buscar nos inputs qual rev está declarada na ET cliente; rebaixar a outra para NAO_IDENTIFICADO'
```

### 1.4 Anti-NAO_IDENTIFICADO órfão

Para cada item com `state=NAO_IDENTIFICADO`:

- [ ] Campo `proposed_action` existe e tem ≥ 10 caracteres?
- [ ] Se `criticality=critico`, há `flag=bloqueante` OU `flag=relevante`?
- [ ] `proposed_action` é específico (cita arquivo, cliente, ou pessoa DELP) e não genérico ("verificar com cliente")?

**Violação** → adicionar `flag=relevante` (se crítico, `bloqueante`) + `flag_reason='NAO_IDENTIFICADO órfão — sem ação proposta clara'`. Anti-silent-failure (P14).

---

## 2. Output do `modo2-redteam` (estrutura)

```yaml
---
agent: modo2-redteam
agent_version: <semver>
produced_at: <ISO-8601>
project_slug: <project_slug>
input_refs:
  - {path: 'analises/modo2/tech-engineer.md', hash: ...}
  - {path: 'analises/modo2/commercial-log.md', hash: ...}
  - {path: 'analises/modo2/${product}-specialist.md', hash: ...}
  - {path: 'analises/modo2/riscos-flagger.md', hash: ...}
---

# Red-team audit — ${project_slug}

## Sumário
items_auditados: <int>
alucinacoes_detectadas: <int>
premissas_frouxas: <int>
contradicoes_encontradas: <int>
nao_identificados_orfaos: <int>
items_rebaixados: <int>
flags_adicionadas: <int>

## Detalhes

### Alucinações
${list}

### Premissas frouxas
${list}

### Contradições cross-agent
${list}

### NAO_IDENTIFICADO órfãos
${list}

## Patches aplicados (override aos outputs paralelos)
${list_of_state_or_flag_changes}
```

---

## 3. Modo de operação

O `modo2-redteam` lê os 4 outputs anteriores e:

1. Aplica esta checklist em ordem (1.1 → 1.4).
2. Cada violação detectada vira uma entrada em `contradicoes_encontradas[]` ou `premissas_frouxas[]`.
3. Para cada violação, propõe um patch (rebaixar state OU adicionar flag).
4. Os patches são aplicados **ao output consolidado pelo orchestrator**, não aos arquivos originais dos agents paralelos (preserva audit trail).
5. Toda mudança gera `audit_event` tipo `redteam.patch_applied`.

## 4. Quando NÃO rodar o red-team

- `proposal_type=estimativa` → red-team é skipped (ADR-003 §2.2). Estimativa tolera ruído maior.

## 5. Conformidade

| # | Como |
|---|---|
| P7 audit | toda alteração de state/flag gera audit_event linkado |
| P14 anti-silent-failure | é literalmente a função primária do red-team |
