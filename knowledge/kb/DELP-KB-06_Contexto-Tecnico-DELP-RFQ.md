# CONTEXTO DELP — Base Técnica para Análise de Proposta

**Uso:** Knowledge Base do Project ANALISTA PTC-E.A.V  
**Escopo:** Engenharia de Aplicações e Vendas — DELP Engenharia Mecânica  
**Versão:** 1.0 | Abril 2026

---

## 1. A EMPRESA

**DELP Engenharia Mecânica S.A.**  
Fundada em 1964 · ~1.000 colaboradores  
Sede: Lagoa Santa/MG · Fábrica: Vespasiano/MG · Operações offshore: Porto do Açu/RJ  
Certificações: ISO 9001 · ISO 14001 · ISO 45001 · Qualificada Petrobras · Qualificada Equinor

---

## 2. UNIDADES DE NEGÓCIO

### Delp Subsea
Produtos para ancoragem e produção offshore/subsea:
- Estaca torpedo (ancoragem de plataformas em lâmina d'água profunda)
- Manifolds submarinos (distribuição de fluidos no fundo do mar)
- Jumpers submarinos (conexões flexíveis entre equipamentos subsea)
- Estruturas de ancoragem e suporte subsea

### Delp Indústria
Estruturas metálicas para plantas industriais:
- Pipe racks e suportes de tubulação
- Plataformas de manutenção e acesso
- Estruturas para refinarias e petroquímicas
- Equipamentos para setor ferroviário (Wabtec, Progress Rail)

### Delp Serviços
Execução em campo:
- Montagem eletromecânica
- Manutenção de paradas programadas (turnaround)
- Manutenção corretiva e preventiva
- Acompanhamento de instalação offshore

---

## 3. CLIENTES PRINCIPAIS E PARTICULARIDADES

### Petrobras
- Exige qualificação prévia do fornecedor por família de produto
- Normas obrigatórias: N-133, N-2301, N-115, N-293 e específicas por projeto
- Data Book conforme N-2301 é requisito inegociável
- FAT com inspetor residente é padrão para equipamentos subsea
- Processo de aprovação de WPS/PQR rigoroso — tempo de qualificação impacta cronograma
- Contratos com cláusulas de responsabilidade que frequentemente excedem a CGF DELP

### Equinor
- Padrões internacionais (DNV, NORSOK) além das normas Petrobras
- Documentação em inglês pode ser exigida
- Requisitos de rastreabilidade de materiais mais rigorosos
- Menor volume de contratos mas maior valor médio por projeto

### Indústria (Vale, Gerdau, Wabtec)
- Normas menos restritivas que O&G
- Prazos mais curtos e processos de aprovação mais ágeis
- Menor exigência de END e documentação técnica
- Contratos com condições mais próximas da CGF DELP

---

## 4. NORMAS TÉCNICAS — REFERÊNCIA PARA ANÁLISE

### Normas Petrobras (N-series)
| Norma | Revisão | Tema | Quando consultar |
|-------|---------|------|-----------------|
| N-133 | Rev. H | Soldagem — requisitos gerais | Qualquer proposta com soldagem estrutural ou de pressão |
| N-2301 | Rev. C | Documentação técnica de soldagem e Data Book | Sempre que houver entrega de Data Book |
| N-115 | Rev. K | Fabricação e montagem de tubulações | Propostas com tubulações de processo |
| N-293 | Rev. E | Inspeção de equipamentos e estruturas | Quando há requisitos de inspeção em serviço |
| N-1674 | Rev. F | Revestimentos orgânicos / pintura anticorrosiva | Propostas offshore ou ambientes agressivos |

### Normas Internacionais
| Norma | Tema | Quando consultar |
|-------|------|-----------------|
| ASME IX | Qualificação de procedimentos e soldadores | Sempre que N-133 for aplicável |
| ASME BPVC Sec. VIII | Projeto e fabricação de vasos de pressão | Propostas com vasos de pressão |
| AWS D1.1 | Estruturas soldadas de aço | Estruturas industriais sem norma Petrobras |
| DNV-ST-0126 | Sistemas de ancoragem subsea | Estacas torpedo e ancoragem offshore |
| DNV-OS-E301 | Sistemas de posicionamento dinâmico | Equipamentos de posicionamento |
| ISO 9001 | Sistema de gestão da qualidade | Base para todos os projetos |

### Alerta para análise de proposta
Se a RFQ referenciar norma sem indicar revisão, sempre registrar como NAO IDENTIFICADO e solicitar revisão aplicável ao cliente — revisões diferentes têm requisitos distintos que impactam custo e prazo.

---

## 5. PRODUTOS — DADOS TÉCNICOS E ALERTAS

### Estaca Torpedo
**Descrição:** estrutura tubular de ancoragem instalada por gravidade no fundo do mar  
**Material típico:** API 5L Gr. X65 PSL2 (corpo) · ASTM A36 (componentes secundários)  
**Faixa de peso:** 15–45 toneladas por unidade  
**Diâmetros típicos:** Ø508mm (20"), Ø610mm (24"), Ø762mm (30"), Ø914mm (36")  
**Comprimentos típicos:** 12–20 metros  
**Processos de soldagem:** SMAW, FCAW, SAW — GMAW requer aprovação Petrobras  
**END obrigatório:** VT 100% + MT 100% juntas estruturais + UT 20% juntas de topo  
**Inspeção especial:** usinagem da ponta cônica com tolerância dimensional rigorosa (perpendicularidade máx. 2mm)  
**PWHT:** normalmente dispensado para X65 esp. ≤38mm — confirmar com N-133  
**KPI referência:** 80–120 HH/ton  
**Alertas frequentes:**
- Desenhos com geometria da ponta ilegível impactam estimativa de usinagem
- Lead time do API 5L X65 em diâmetros grandes: 8–16 semanas
- Temperatura de projeto deve ser confirmada (impacto em tenacidade ao entalhe)

### Manifold Submarino
**Descrição:** equipamento para distribuição e controle de fluidos no fundo do mar  
**Material típico:** aço carbono + componentes em aço inoxidável duplex ou super duplex  
**Complexidade:** alta — múltiplas conexões, válvulas, instrumentação  
**Sour service:** frequentemente aplicável — verificar H2S nas condições de processo  
**END obrigatório:** RT 100% ou UT 100% + PMI de materiais especiais  
**KPI referência:** 150–250 HH/ton  
**Alertas frequentes:**
- Projeto geralmente fornecido pelo cliente (FEED ou detalhe) — verificar completude
- Prazo de aquisição de válvulas e atuadores: 16–24 semanas
- Testes FAT extensos — reservar 2–4 semanas no cronograma

### Jumper Submarino
**Descrição:** conexão rígida ou flexível entre equipamentos no fundo do mar  
**Material típico:** API 5L ou ASTM A106 com clad interno em aço inoxidável  
**Operação no Porto do Açu/RJ:** DELP fabrica jumpers preferencialmente na unidade do Açu  
**END obrigatório:** RT 100% juntas + testes de pressão hidrostática + leak test  
**KPI referência:** 200–350 HH/ton  
**Alertas frequentes:**
- Raio de curvamento crítico — equipamento de dobramento deve ser verificado
- Tolerâncias dimensionais de conectores são rigorosas
- Logística de transporte marítimo deve ser prevista no orçamento

### Vaso de Pressão
**Norma base:** ASME BPVC Seção VIII Divisão 1 ou 2  
**Inspeção:** inspetor de terceira parte (AI — Authorized Inspector) obrigatório  
**Documentação:** U-stamp ou UM-stamp — verificar qual o cliente exige  
**KPI referência:** 100–180 HH/ton  
**Alertas frequentes:**
- Tempo de obtenção do U-stamp pode impactar o prazo — verificar certificação vigente
- PWHT frequentemente obrigatório — impacto significativo em prazo e custo
- Análise de fadiga pode ser exigida para vasos cíclicos

### Estrutura Offshore / Industrial
**Material típico:** ASTM A36, A572 Gr.50, API 2H  
**Pintura:** sistema C5-M (offshore) ou C3 (industrial) — confirmar especificação do cliente  
**KPI referência:** 60–100 HH/ton (offshore) · 40–70 HH/ton (industrial)  
**Alertas frequentes:**
- Galvanização pode ser alternativa à pintura — verificar especificação
- Estruturas com geometria complexa aumentam HH/ton em 30–50%

---

## 6. ESTRUTURA DE PASTAS — Z:\ORCAMENTO

```
Z:\ORCAMENTO\
└── P-[número]\
    ├── 01-Proposta e Anexos\        ← RTC final + documentos enviados ao cliente
    ├── 02-Documentação Técnica\     ← documentação recebida do cliente
    ├── 03-Cotações\                 ← cotações de materiais e serviços
    ├── 04-Planilha de Custos\       ← VD-002 + planilha de formação de preço
    ├── 05-Correspondências\         ← cartas e documentos formais
    └── 06-Emails\                   ← e-mails enviados e recebidos
```

**Convenção de nomenclatura de arquivos:**
- RTC: `RTC-P-[número] - Resumo Tecnico-Comercial Rev.0X.docx`
- VD-002: `VD-002-P-[número] Rev.0X.xlsx`
- E-mail de solicitação: `EMAIL-P-[número]-Solicitacao-Documentacao-[data].msg`

---

## 7. TIPOS DE PROPOSTA E PROFUNDIDADE DE ANÁLISE

| Tipo | Prazo | Análise | Modos ANALISTA PTC |
|------|-------|---------|-------------------|
| Estimativa | 4–5 dias úteis | Superficial — sem MASTERPLAN completo | Modo 1 + Modo 3 simplificado |
| Bid-to-Bid (B2B) | 8–10 dias úteis | Parcial — MASTERPLAN seções críticas | Modos 1, 2 (parcial), 3 |
| Compra Firme | 11–16 dias úteis | Completa — todos os modos | Modos 1, 2, 3, 4 e 5 |

---

## 8. ALERTAS TÉCNICOS RECORRENTES POR TIPO DE PROPOSTA

### Alertas que aparecem com frequência em propostas Petrobras Subsea
1. INCOTERM não declarado — impacta custo logístico e responsabilidade sobre transporte
2. Temperatura de projeto não especificada — impacta requisito de tenacidade ao entalhe (CVN)
3. Revisão da norma não indicada — N-133 Rev.G e Rev.H têm requisitos diferentes
4. Desenhos ilegíveis ou sem escala — impossível estimar usinagem ou curvamento
5. PSL (Product Specification Level) não definido para tubulações API 5L
6. Garantia exigida pelo cliente superior a 12/18 meses — conflito com CGF DELP Cl. 11.1
7. Cláusula de responsabilidade acima de 20% — conflito com CGF DELP Cl. 10.4
8. Propriedade intelectual de WPS e procedimentos — cliente tenta reivindica-los
9. PWHT exigido para espessuras abaixo do limiar normativo — verificar antes de orçar
10. Carregamento fabril não verificado com PCP antes de comprometer prazo

---

## 9. GLOSSÁRIO RÁPIDO (termos mais usados na análise)

| Termo | Significado |
|-------|-------------|
| RFQ | Request for Quotation — solicitação de cotação |
| QQP | Questionário de Qualificação de Proposta (formato Petrobras) |
| ITB | Invitation to Bid — convite para licitação |
| VOR | Variation Order Request — solicitação de alteração de escopo |
| FAT | Factory Acceptance Test — teste de aceitação em fábrica |
| ITP | Inspection and Test Plan — plano de inspeção e testes |
| PWHT | Post Weld Heat Treatment — tratamento térmico pós-soldagem |
| WPS | Welding Procedure Specification — especificação de procedimento de soldagem |
| PQR | Procedure Qualification Record — registro de qualificação do procedimento |
| END | Ensaios Não Destrutivos (VT, RT, UT, MT, PT) |
| HH/ton | Homem-hora por tonelada — KPI de produtividade de fabricação |
| PSL | Product Specification Level — nível de especificação do produto (API 5L) |
| CVN | Charpy V-Notch — ensaio de tenacidade ao entalhe |
| DFT | Dry Film Thickness — espessura de filme seco (pintura) |
| Data Book | Dossiê de documentação técnica do equipamento fabricado |
| PFA | Proposta Firme de Fornecimento |
| TAP | Termo de Abertura do Projeto (transferência para execução) |
| PCP | Planejamento e Controle da Produção |
| MP | Matéria-prima |
| FEED | Front End Engineering Design — projeto conceitual/básico |
