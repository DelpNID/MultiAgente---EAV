# Manual visual checklist — relatorio-interativo.html v0.7.0

> Use depois de rodar `python scripts/generate-entregaveis.py ...` e abrir
> `entregaveis/relatorio-interativo.html` no navegador (Chrome / Edge / Firefox).

## Render basico (qualquer projeto)

- [ ] Sidebar fixa a esquerda lista 16 secoes (era 14 em v0.6.0)
- [ ] Click numa entrada da sidebar scroll-spy para a secao
- [ ] Scroll manual destaca a secao atual na sidebar (scroll-spy reverso)
- [ ] Ctrl+K abre busca textual; digitar termo filtra/highlight
- [ ] Toggle dark mode (canto superior direito) persiste no localStorage
- [ ] Print preview (Ctrl+P) mostra layout otimizado sem sidebar/UI

## §0 Resumo Executivo (NOVO v0.7.0)
- [ ] Renderiza ANTES do Hero (1ª seção visível ao abrir o relatório)
- [ ] Parágrafo descritivo cobre cliente direto, operador, items MASTERPLAN, docs
- [ ] Grade de até 7 fatos (cliente direto, cliente final, operador, proposta, produto, docs, análise)
- [ ] Se algum fato vazio (ex: pages_total=0), grid contrai (sem espaço fantasma)
- [ ] Cores DELP: borda esquerda vermelha em cada card de fato
- [ ] Em projeto novo sem dados de modo2: mostra placeholder amigável (não trava)
- [ ] Sidebar §0 está como 1ª entrada

## §1 Hero
- [ ] Recomendacao destacada (cor por valor: PROSSEGUIR=verde, PROSSEGUIR_COM_RESSALVAS=amarelo, NAO_PROSSEGUIR=vermelho)
- [ ] 6 KPIs numericos visiveis (docs, items, bloqueantes, relevantes, contingencia%, score VD-002)
- [ ] Timeline horizontal dos 4 Modos no rodape com timestamps reais

## §2 Tipo + confidence
- [ ] proposal_type (estimativa/b2b/compra) com confidence pct
- [ ] product_type com confidence pct
- [ ] Cores e badges coerentes com a paleta DELP (vermelho institucional)

## §3 Checklist documental
- [ ] Total de docs + recebidos + faltantes
- [ ] Matriz 3x3 com cores se schema v0.2 (warn benigno se v0.1)
- [ ] Lista de docs faltantes navegavel

## §3.5 Ficha Técnica do Equipamento (NOVO v0.7.0)
- [ ] Renderiza ENTRE §3 Checklist e §4 MASTERPLAN
- [ ] Mostra 12 cards (subsea) em grid 2 colunas
- [ ] Cada card tem badge de state color-coded:
  - verde CONFIRMADO
  - amarelo PREMISSA
  - vermelho NAO_IDENTIFICADO (com ⚠)
  - cinza NAO_APLICAVEL ou MISSING
- [ ] Click no summary expande detalhes (HTML <details> nativo)
- [ ] Detalhes mostram value completo + fonte (doc + section) quando disponível
- [ ] Item PREMISSA mostra "Premissa assumida: ..." no final do value
- [ ] Item NAO_IDENTIFICADO mostra "Acao proposta: ..." (vindo do proposed_action)
- [ ] Counter no topo mostra "X/12 specs curados"
- [ ] Sidebar §3.5 está entre Checklist e MASTERPLAN

## §4 MASTERPLAN overview + heatmap
- [ ] Heatmap SVG 11 secoes x 4 estados (44 celulas) com contagem por celula
- [ ] Click numa celula filtra o §4.1 items explorer abaixo
- [ ] Cores: verde CONFIRMADO, amarelo PREMISSA, vermelho NAO_IDENTIFICADO, cinza NAO_APLICAVEL
- [ ] Tooltips ao passar mouse mostrando secao + estado + count

## §4.1 Items explorer
- [ ] 76 items SAIPEM listados (ou N do projeto atual)
- [ ] Filtros por: secao (1-11), agente (tech/commercial/specialist), estado, flag
- [ ] Click no chip de filtro adiciona/remove
- [ ] URL hash reflete estado dos filtros (#items?secao=5&estado=NAO_IDENTIFICADO)
- [ ] "Clear all filters" reseta heatmap highlight tambem (cross-filter)
- [ ] Cada item mostra: id, secao, agente, estado, flag, evidencia (com source ou assumption_basis)

## §4.3 Riscos §11 consolidados
- [ ] 4 bloqueantes (vermelho), 13 relevantes (amarelo), 12 observacoes (azul)
- [ ] Cada flag tem proposed_action visivel

## §4.4 Sankey lacunas M1->M2
- [ ] Diagrama Sankey D3: nodes esquerda = lacunas M1, direita = status pos-M2
- [ ] Hover mostra fluxo numerico
- [ ] Animacao de transicao suave ao filtrar

## §4.5 Red-team panel
- [ ] Gauge SVG mostrando nivel de paranoia/severidade
- [ ] Lista de findings com severidade colorida

## §5 VD-002 radar (Chart.js)
- [ ] Radar chart com 21 categorias (eixos radiais)
- [ ] Escala 0-100 (scores VD-002)
- [ ] Hover por categoria mostra score + justificativa

## §6 Contingencia (waterfall)
- [ ] Waterfall chart mostrando breakdown da contingencia
- [ ] Valor final em BRL + percentual

## §7 Alertas P1/P2/P3
- [ ] Tres colunas com badges coloridos por prioridade
- [ ] Cada alerta com texto narrativo

## §8 Recomendacao narrativa
- [ ] Texto longo da recomendacao com next_steps em lista numerada

## §9 Diagrama 5 agentes (Mermaid)
- [ ] DAG Mermaid renderiza com 5 agentes Modo 2 (tech/commercial/specialist/flagger/redteam)
- [ ] Edges com labels de dependencias

## §10 Audit trail timeline
- [ ] Timeline vertical com ate 50 eventos mais recentes do projeto
- [ ] Cor por action: agent_run.start/completion/failure, human.gate_decision
- [ ] Hash truncado de payload visivel para auditoria

## Smoke para vasos/estruturas (futuro)
- [ ] product_type=vasos → §3.5 mostra placeholder amigável (curadoria pendente)
- [ ] Link "§4.1 Items Explorer" funciona e leva ao items filtrável

## Edge cases
- [ ] Abrir o HTML offline (modo aviao) — TUDO funciona (vendor inlined)
- [ ] Tamanho ~4.6-4.9 MB — abertura em <2s em maquina moderna
- [ ] Funciona em Chrome / Edge / Firefox / Safari

## Acessibilidade minima
- [ ] role="region" + aria-labelledby em cada <section>
- [ ] Contraste texto/background OK em light e dark mode
- [ ] Tab navigation funcional na sidebar
