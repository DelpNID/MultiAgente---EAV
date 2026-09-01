# Template — VD-002 preenchido (output do Modo 3)

> **Uso**: esqueleto preenchido pelo `modo3-vd002-evaluator`. **Não preencher manualmente.**
>
> **Base**: `DELP-KB-03_VD-002_Analise-Critica-Orcamentos_Rev28.md` (21 categorias × 6 dimensões).

---

```yaml
---
agent: modo3-vd002-evaluator
agent_version: <semver>
produced_at: <ISO-8601>
project_slug: <project_slug>
tenant_id: <tenant_id>
vertical_id: eav
proposal_type: <estimativa|b2b|compra>
product_type: <subsea|vasos|estruturas>

# Contingência
contingencia_metodo: <5_fixo|banda_3_8|soma_impactos_mais_3>
contingencia_percentual: <float|null>      # null se método = soma_impactos
contingencia_valor_brl: <int|null>          # null se método = % apenas
contingencia_justificativa: <texto>

# Métricas VD-002
categorias_total: 21
dimensoes_total: 6
scores_total: 126                           # 21 × 6
scores_validos: <int>                       # se < 126, há gap → falha self-check

# Médias por dimensão
media_d1_clareza: <0-10>
media_d2_completude: <0-10>
media_d3_consistencia: <0-10>
media_d4_risco: <0-10>                      # invertido — menor é melhor
media_d5_premissa: <0-10>                   # invertido — menor é melhor
media_d6_impacto: <baixo|medio|alto>        # qualitativo agregado

# Alertas Reunião de Fechamento
alertas_count: <int>                        # esperado ≥ 3 (ou explícito "nenhum")
audit_event_id: <uuid>
cost_event_id: <uuid>
---
```

# VD-002 — ${project_slug}

## 🎯 Recomendação geral

(baseado em médias VD-002 e contingência calculada)

> ${if avg_scores >= 7}: **✅ Proposta apta** para Reunião de Fechamento
> ${if avg_scores 5-7}: **⚠️ Atenção** — revisar pontos com score baixo antes da Reunião
> ${if avg_scores < 5}: **🔴 Riscos materiais** — recomenda revisão antes de comprometer

## 💰 Contingência calculada

| Campo | Valor |
|-------|-------|
| Método | `${contingencia_metodo}` |
| Justificativa | ${contingencia_justificativa} |
| Resultado | `${pct}%` ou `R$ ${valor}` |

(detalhar conforme `proposal_type`:)

- **Estimativa**: 5% fixo (ADR-003 §2.3) — sem cálculo, premissa banda DELP.
- **B2B**: banda 3-8% com ajuste por D4 Risco (vide tabela §Cálculo abaixo).
- **Compra**: Σ(impacto_categoria_BRL) arredondado múltiplo R$ 10k + 3%.

## 📊 Tabela 21 × 6

| # | Categoria | D1 Clareza | D2 Completude | D3 Consistência | D4 Risco | D5 Premissa | D6 Impacto | Comentário |
|---|-----------|:----------:|:-------------:|:---------------:|:--------:|:-----------:|:----------:|------------|
| 1 | Projeto | 0-10 | 0-10 | 0-10 | 0-10 | 0-10 | baixo/medio/alto | ... |
| 2 | Cliente | | | | | | | |
| 3 | ETs | | | | | | | |
| 4 | Materiais | | | | | | | |
| 5 | Soldagem | | | | | | | |
| 6 | END | | | | | | | |
| 7 | Pintura | | | | | | | |
| 8 | Documentação | | | | | | | |
| 9 | Logística | | | | | | | |
| 10 | INCOTERM | | | | | | | |
| 11 | Pagamento | | | | | | | |
| 12 | Garantia | | | | | | | |
| 13 | Multa | | | | | | | |
| 14 | Performance Bond | | | | | | | |
| 15 | Schedule | | | | | | | |
| 16 | Recursos | | | | | | | |
| 17 | Subcontratação | | | | | | | |
| 18 | Terceirização | | | | | | | |
| 19 | Importação/Câmbio | | | | | | | |
| 20 | Riscos Externos | | | | | | | |
| 21 | Riscos Internos | | | | | | | |

## 🧮 Cálculo de contingência detalhado

### Se `proposal_type == b2b`

```
contingencia% = clamp(
  Σ(score_d4_risco[i] × peso_categoria[i]) / Σ(peso_categoria),
  min=3.0,
  max=8.0
)

# Pesos sugeridos (calibrar com humano DELP — pendência ADR-003 §4):
pesos = {
  1: 0.5,  2: 0.5,  3: 1.0,  4: 1.5,  5: 1.5,  6: 1.2,  7: 0.8,
  8: 0.5,  9: 0.8,  10: 0.8, 11: 1.0, 12: 1.2, 13: 1.5, 14: 0.8,
  15: 1.2, 16: 1.0, 17: 1.0, 18: 0.8, 19: 0.8, 20: 1.5, 21: 1.5
}

# Justificativa textual
justificativa: |
  Σ pondersada de D4_risco = X / Y = Z%, clamped na banda [3, 8] = W%.
  Categorias mais críticas: ${list_top_3_by_risk}.
```

### Se `proposal_type == compra`

```
contingencia_R$ = Σ(impacto_categoria_BRL[i])           # cada item tem impacto monetário estimado
contingencia_R$ = ceil_to_multiple_of(contingencia_R$, 10000)
contingencia_R$ += 0.03 × custo_direto_estimado

# Justificativa textual
justificativa: |
  Soma de impactos por categoria = R$ X; arredondado p/ R$ Y (múltiplo 10k);
  buffer adicional 3% (R$ Z) = R$ TOTAL.
```

## 🔔 Alertas para Reunião de Fechamento (Etapa 13 IT-964)

(lista de alertas — esperado ≥ 3)

1. **[BLOQUEANTE não respondido]** ${item.label} — ${item.proposed_action}
2. **[Score D4 Risco ≥ 7]** Categoria ${cat.name} — ${cat.comentario_d4}
3. **[NAO_IDENTIFICADO crítico]** ${item.label} — ${item.proposed_action}

(se zero alertas, declarar explicitamente: "Nenhum alerta — proposta limpa.")

## 📐 Médias por dimensão (gráfico-texto)

```
D1 Clareza        ████████░░ 8.2/10
D2 Completude     ███████░░░ 7.4/10
D3 Consistência   █████████░ 9.0/10
D4 Risco (inv.)   ███░░░░░░░ 3.1/10  ← invertido (baixo = bom)
D5 Premissa (inv.)██░░░░░░░░ 2.3/10  ← invertido (baixo = bom)
D6 Impacto         qualitativo: médio
```

## Self-check (executado antes de emitir)

- [ ] 21 categorias preenchidas (sem skip)
- [ ] 126 scores válidos (21 × 6)
- [ ] Contingência calculada e justificada conforme `proposal_type` (ADR-003 §2.3)
- [ ] Pelo menos 3 alertas para Reunião de Fechamento (ou justificar "nenhum")
- [ ] `contingencia_metodo` ∈ {5_fixo, banda_3_8, soma_impactos_mais_3}
- [ ] Médias por dimensão = média aritmética simples dos 21 scores correspondentes
