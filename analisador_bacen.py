"""
Classificador e Laboratório de Prova Discursiva — Auditor do Banco Central
(Área 2 — Economia e Finanças • Calibrado para a Banca FGV).

Alinhado ao perfil real de provas discursivas da FGV (espelhos STN 2024 e CVM 2024):
- Questões Discursivas Técnicas e Estudos de Caso fatiados (15 a 30 linhas por questão);
- Pontuação autônoma por subitem (a, b, c) no espelho de correção;
- Regra de ouro FGV: resposta direta logo na 1ª frase + rigor conceitual estrito
  (usando a terminologia exata do BCB, FGV IBRE, IBGE e Basileia/BIS);
- Banco de Repertório nos 4 pilares + Glossário com frase-modelo para discursiva.
"""

import re
import unicodedata


def normalizar(texto: str) -> str:
    if not texto:
        return ""
    decomposed = unicodedata.normalize("NFD", texto.lower())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


EIXOS_BACEN = {
    "Macroeconomia e Política Monetária": {
        "copom": 13,
        "selic": 13,
        "politica monetaria": 13,
        "meta de inflacao": 12,
        "teto da meta": 11,
        "ipca": 11,
        "inpc": 8,
        "ipp": 8,
        "inflacao": 9,
        "taxa de juros": 9,
        "taxa basica": 9,
        "juros reais": 10,
        "taxa neutra": 12,
        "hiato do produto": 12,
        "nucleo de inflacao": 11,
        "servicos subjacentes": 11,
        "expectativas de inflacao": 11,
        "desancoragem": 12,
        "focus": 9,
        "balanco de riscos": 11,
        "transmissao monetaria": 11,
        "armadilha da liquidez": 12,
        "curva de phillips": 11,
        "regra de taylor": 11,
        "pib": 10,
        "ibc-br": 9,
        "atividade economica": 9,
        "consumo aparente": 9,
        "bens industriais": 8,
        "producao industrial": 9,
        "produtividade": 8,
        "mercado de trabalho": 8,
        "pnad": 9,
        "desocupacao": 9,
        "subutilizacao": 9,
        "demanda agregada": 10,
        "deflacao": 7,
    },
    "Finanças Públicas e Dinâmica da Dívida": {
        "politica fiscal": 13,
        "ajuste fiscal": 12,
        "arcabouco fiscal": 12,
        "divida publica": 12,
        "divida liquida": 13,
        "divida bruta": 13,
        "dlsp": 13,
        "dbgg": 13,
        "deficit primario": 13,
        "superavit primario": 13,
        "resultado primario": 12,
        "resultado nominal": 11,
        "necessidade de financiamento": 12,
        "contas publicas": 10,
        "financas publicas": 11,
        "tesouro nacional": 10,
        "receitas fiscais": 11,
        "despesa primaria": 11,
        "dru": 10,
        "reforma tributaria": 9,
        "arrecadacao": 7,
        "carga tributaria": 10,
        "dominancia fiscal": 13,
        "raf": 9,
        "ifi": 9,
        "orcamento": 7,
        "setor extrativo": 9,
        "royalties": 8,
        "governo central": 10,
        "siafi": 9,
    },
    "Regulação Prudencial, SFN e Cosif": {
        "banco central": 9,
        "sistema financeiro": 12,
        "sfn": 12,
        "liquidacao extrajudicial": 14,
        "intervencao": 8,
        "raet": 12,
        "estabilidade financeira": 13,
        "financial stability": 12,
        "comef": 12,
        "risco sistemico": 13,
        "systemically important": 13,
        "basileia": 13,
        "basel committee": 14,
        "prudential": 12,
        "cryptoasset": 12,
        "ativos virtuais": 12,
        "cbdc": 12,
        "macroprudencial": 13,
        "prudencial": 12,
        "conglomerado prudencial": 13,
        "instituicao de pagamento": 11,
        "instituicoes financeiras": 10,
        "sociedade de credito": 11,
        "pix": 9,
        "drex": 11,
        "open finance": 11,
        "cmn": 11,
        "conselho monetario nacional": 12,
        "spb": 12,
        "sistema de pagamentos": 12,
        "inadimplencia": 8,
        "compulsorio": 11,
        "liquidez": 9,
        "solvencia": 11,
        "cosif": 13,
        "contabilidade": 9,
        "balancete": 10,
        "auditoria": 9,
        "provisao": 9,
        "ativo problematico": 12,
        "pld": 10,
        "lavagem de dinheiro": 10,
        "supervisao": 9,
        "banking supervision": 12,
    },
    "Mercado Financeiro, Finanças e Gestão de Riscos": {
        "curva de juros": 11,
        "ettj": 12,
        "titulos publicos": 11,
        "marcacao a mercado": 12,
        "duration": 11,
        "valor em risco": 12,
        "var": 9,
        "renda fixa": 9,
        "mercado de capitais": 10,
        "cvm": 9,
        "derivativos": 10,
        "credito": 7,
        "spread bancario": 11,
        "concentracao bancaria": 11,
        "custo de capital": 10,
        "risco de credito": 12,
        "risco de mercado": 12,
        "risco de liquidez": 12,
        "risco operacional": 11,
        "debentures": 8,
        "fundos de investimento": 8,
        "securitizacao": 10,
        "taxa di": 9,
        "leilao do tesouro": 10,
    },
    "Economia Internacional, Câmbio e Geopolítica": {
        "cambio": 10,
        "taxa de cambio": 11,
        "dolar": 7,
        "balanco de pagamentos": 12,
        "balanca comercial": 10,
        "saldo comercial": 10,
        "conta corrente": 11,
        "transacoes correntes": 11,
        "reservas internacionais": 12,
        "federal reserve": 12,
        "fomc": 13,
        "federal funds": 12,
        "monetary policy": 10,
        "discount rate": 10,
        "fed": 9,
        "bce": 9,
        "fmi": 10,
        "bis": 10,
        "tarifas": 9,
        "comercio exterior": 9,
        "exportacoes": 6,
        "importacoes": 6,
        "treasuries": 10,
        "fluxo de capitais": 11,
        "termos de troca": 11,
        "paridade de juros": 12,
        "oriente medio": 9,
        "conflitos": 6,
        "geopolitica": 10,
        "estados unidos": 7,
        "china": 7,
    },
}

TERMOS_RUIDO = [
    "lotofacil",
    "mega-sena",
    "megasena",
    "lotomania",
    "quina",
    "dia de sorte",
    "timemania",
    "bbb",
    "novela",
    "futebol",
    "flamengo",
    "palmeiras",
    "corinthians",
    "horoscopo",
    "famosos",
    "celebridade",
    "influencer",
    "show de",
    "concurso 1",
    "concurso 2",
    "concurso 3",
]

GLOSSARIO_TECNICO = [
    (
        "Liquidação Extrajudicial e Demonstrações Especiais (Cosif)",
        ["liquidacao extrajudicial", "raet", "conglomerado prudencial"],
        "Regime de resolução decretado pelo BCB (Lei nº 6.024/1974) em caso de insolvência ou graves violações prudenciais. Pelo Cosif, impõe ao liquidante o levantamento de demonstrações financeiras especiais de abertura baseadas em inventário geral.",
        "“A decretação de liquidação extrajudicial preserva a higidez do Sistema Financeiro Nacional (SFN) ao estancar o risco de contágio e assegurar a apuração patrimonial mediante demonstrações contábeis especiais.”",
    ),
    (
        "Dívida Líquida do Setor Público (DLSP) vs. DBGG",
        ["divida liquida", "dlsp", "divida bruta", "dbgg"],
        "A Dívida Bruta do Governo Geral (DBGG) soma as obrigações financeiras do governo sem abater ativos; já a Dívida Líquida do Setor Público (DLSP) deduz ativos financeiros (como reservas internacionais), sendo sensível ao câmbio.",
        "“Distintamente da DLSP — que deduz ativos como as reservas internacionais —, a relação DBGG/PIB constitui a métrica primária de solvência soberana acompanhada nas avaliações de risco fiscal.”",
    ),
    (
        "Dinâmica da Dívida Pública e Resultado Primário",
        ["deficit primario", "superavit primario", "resultado primario", "divida publica", "necessidade de financiamento"],
        "Pela restrição orçamentária intertemporal, Δb = (r − g)·b − s: quando o juro real (r) supera o crescimento do PIB (g), requerem-se superávits primários (s) recorrentes para estabilizar a razão dívida/PIB.",
        "“Sob a condição r > g, déficits primários persistentes acionam o componente endógeno da equação da dívida pública, elevando o superávit estabilizador requerido nos exercícios subsequentes.”",
    ),
    (
        "Comitê de Basileia (BIS), G-SIBs e Criptoativos",
        ["basel committee", "bis", "cryptoasset", "systemically important", "ativos virtuais", "cbdc"],
        "O Comitê de Supervisão Bancária de Basileia (sediado no BIS) define padrões globais de capital, liquidez e tratamento prudencial (incluindo ponderadores de risco para exposições a criptoativos e adicionais para bancos sistemicamente importantes — G-SIBs/D-SIBs).",
        "“Alinhada às diretrizes do Comitê de Basileia (BIS), a regulação prudencial impõe requerimentos conservadores de capital às exposições bancárias a ativos virtuais, prevenindo a migração de riscos para o balanço tradicional.”",
    ),
    (
        "Indicadores do IBGE: PIB, Produção Industrial e PNAD Contínua",
        ["producao industrial", "pnad", "desocupacao", "subutilizacao", "ipp"],
        "Os releases do IBGE mensuram o lado real da economia: Contas Nacionais Trimestrais (PIB), PIM-PF (indústria) e PNAD Contínua (desocupação e subutilização da força de trabalho), essenciais para o BCB estimar o hiato do produto e a NAIRU.",
        "“A combinação de baixa taxa de desocupação na PNAD Contínua com moderação na produção industrial evidencia a transmissão heterogênea da política monetária entre o mercado de trabalho e o setor manufatureiro.”",
    ),
    (
        "Desvinculação de Receitas da União (DRU)",
        ["dru", "desvinculacao de receitas"],
        "Mecanismo constitucional que desvincula parcela de receitas originalmente carimbadas para recompor a margem de alocação orçamentária, atenuando a rigidez fiscal de curto prazo.",
        "“A desvinculação parcial de receitas atenua a rigidez alocativa do orçamento federal, mas não altera a taxa estrutural de crescimento das despesas obrigatórias.”",
    ),
    (
        "Regime de Metas Contínuas e Ancoragem (RPM / Focus)",
        ["meta de inflacao", "teto da meta", "desancoragem", "expectativas de inflacao", "focus", "rpm"],
        "Sob o Decreto nº 12.079/2024, a meta de inflação medida pelo IPCA é apurada continuamente mês a mês, e o Relatório de Política Monetária (RPM, antigo Relatório de Inflação) explicita projeções e balanço de riscos do Copom.",
        "“No regime de meta contínua, a desancoragem das expectativas apuradas no Relatório Focus eleva a persistência inflacionária e exige postura monetária contracionista mais prolongada.”",
    ),
    (
        "Taxa Selic, Copom e Mecanismos de Transmissão",
        ["selic", "copom", "balanco de riscos", "transmissao monetaria"],
        "A meta Selic afeta a inflação com defasagens variáveis por cinco canais clássicos: taxa de juros de mercado (ETTJ), crédito, taxa de câmbio, preços de ativos (efeito riqueza) e expectativas.",
        "“A manutenção da taxa Selic acima do patamar neutro opera primordialmente pelos canais de crédito, câmbio e expectativas para conter o hiato do produto e os preços de serviços subjacentes.”",
    ),
    (
        "Política Monetária Internacional (FOMC / Federal Reserve)",
        ["federal reserve", "fomc", "federal funds", "discount rate", "treasuries"],
        "Decisões do FOMC sobre os juros dos EUA alteram o retorno livre de risco global (Treasuries), reprecificam moedas emergentes via paridade descoberta de juros e restringem os graus de liberdade dos bancos centrais periféricos.",
        "“O aperto das condições financeiras nos Estados Unidos pelo Federal Reserve reduz o diferencial de juros ajustado pelo risco, pressionando a taxa de câmbio doméstica e o balanço de riscos do Copom.”",
    ),
    (
        "Sistema de Pagamentos Brasileiro (SPB), Pix, Open Finance e Drex",
        ["sistema de pagamentos", "spb", "pix", "open finance", "drex", "instituicao de pagamento", "sociedade de credito"],
        "Infraestruturas reguladas pelas Leis nº 10.214/2001 e nº 12.865/2013 que asseguram liquidação final, interoperabilidade, competição bancária e mitigação de risco operacional e de liquidação.",
        "“A evolução regulatória do SPB e das instituições de pagamento concilia ganhos de eficiência competitiva com salvaguardas estritas de governança, segregação patrimonial e gestão de risco operacional.”",
    ),
    (
        "Estabilidade Financeira, Comef e Basileia III",
        ["comef", "basileia", "macroprudencial", "estabilidade financeira", "risco sistemico", "solvencia", "liquidez", "ref"],
        "O Comitê de Estabilidade Financeira (Comef) calibra instrumentos macroprudenciais (como o Adicional Contracíclico de Capital Principal) e avalia solvência (PR/RWA) e liquidez (LCR e NSFR) no REF.",
        "“Os colchões prudenciais de capital e os índices de liquidez de curto e longo prazo (LCR e NSFR) de Basileia III fortalecem a resiliência do SFN frente a choques adversos.”",
    ),
    (
        "Dominância Fiscal e Estrutura a Termo de Juros (ETTJ)",
        ["dominancia fiscal", "ajuste fiscal", "arcabouco fiscal", "politica fiscal", "tensao fiscal", "setor extrativo"],
        "A deterioração da percepção de solvência fiscal inclina positivamente os vértices longos da ETTJ, eleva a taxa neutra e, no limite teórico (dominância fiscal), inverte o efeito desinflacionário da alta de juros.",
        "“A incerteza quanto ao cumprimento do Regime Fiscal Sustentável adiciona prêmio de risco aos vértices longos da ETTJ, encarecendo o crédito e reduzindo a potência da política monetária.”",
    ),
    (
        "Balança Comercial, Câmbio e Pass-Through",
        ["saldo comercial", "balanca comercial", "dolar", "cambio", "balanco de pagamentos", "oriente medio", "conflitos"],
        "Superávits comerciais sustentam as Transações Correntes, mas choques na Conta Financeira ou tensões geopolíticas depreciam o câmbio nominal e geram repasse cambial (pass-through) aos bens comercializáveis.",
        "“Superávits comerciais expressivos atenuam a restrição externa, porém não impedem depreciações cambiais decorrentes de saídas líquidas na conta financeira e seu subsequente pass-through ao IPCA.”",
    ),
]


# Cenários calibrados para o formato FGV (padrão STN 2024 / CVM 2024: 15 a 30 linhas, resposta direta por quesito)
CENARIOS_DISCURSIVOS = [
    {
        "nome": "Finanças Públicas, Dinâmica da Dívida e Política Monetária",
        "formato_prova": "Questão Discursiva Técnica — Padrão FGV / STN (20 a 30 linhas)",
        "faixa_linhas": (20, 30),
        "gatilhos": [
            "divida liquida",
            "dlsp",
            "divida bruta",
            "dbgg",
            "deficit primario",
            "ajuste fiscal",
            "arcabouco fiscal",
            "dru",
            "resultado primario",
            "receitas fiscais",
            "setor extrativo",
            "ifi",
            "raf",
            "governo central",
            "necessidade de financiamento",
        ],
        "foco_banca": "No padrão FGV (como na STN 2024), a banca apresenta um cenário fiscal concreto e fatia a cobrança em subitens objetivos: exige a relação algébrica da dívida, a distinção rigorosa de conceitos e o canal exato de transmissão para a curva de juros e a Selic.",
        "base_normativa": "CF/1988 (arts. 165–169), LRF (LC nº 101/2000), Regime Fiscal Sustentável (LC nº 200/2023) e Equação da Dinâmica da Dívida Δb = (r − g)·b − s.",
        "arcabouco": [
            "Equação da dinâmica da dívida pública: Δb = (r − g)·b − s (diferencial juro real vs. crescimento do PIB e saldo primário)",
            "Distinção estrita entre DLSP (deduz ativos como reservas internacionais; sensível ao câmbio) e DBGG (dívida bruta)",
            "Resultado primário efetivo vs. estrutural (risco de apoiar metas da LC nº 200/2023 em receitas cíclicas/extrativas ou DRU)",
            "Canal de transmissão fiscal-monetário: prêmio de risco soberano na ETTJ, elevação da taxa neutra e risco de dominância fiscal",
        ],
        "questao_enunciado": "Diante de um cenário em que o endividamento público cresce impulsionado por déficits primários recorrentes e receitas extraordinárias voláteis, responda de forma direta e fundamentada (20 a 30 linhas):",
        "quesitos": [
            "a) Diferencie tecnicamente DLSP e DBGG e explicite, pela equação da dinâmica da dívida, a condição necessária para estabilizar a razão dívida/PIB quando a taxa real de juros supera o crescimento do produto (r > g);",
            "b) Explique por que receitas cíclicas (como royalties extrativos) ou desvinculações orçamentárias não asseguram, por si sós, a sustentabilidade intertemporal prevista no Regime Fiscal Sustentável (LC nº 200/2023);",
            "c) Analise os mecanismos pelos quais a deterioração da percepção fiscal afeta a estrutura a termo da taxa de juros (ETTJ), a taxa neutra e a função de reação do Copom.",
        ],
        "esqueleto": [
            "Item (a) [6–9 linhas]: Abra já na 1ª frase diferenciando DBGG de DLSP (tratamento dos ativos/reservas) e escreva Δb = (r − g)·b − s, mostrando que r > g exige s > (r − g)·b.",
            "Item (b) [6–9 linhas]: Responda diretamente que receitas voláteis/desvinculações não contêm o crescimento real das despesas obrigatórias, fragilizando o resultado primário estrutural.",
            "Item (c) [7–10 linhas]: Mostre a cadeia causal: maior risco fiscal → inclinação dos juros longos (ETTJ) + depreciação cambial → maior juro neutro e expectativas mais altas → Selic mais restritiva por mais tempo.",
        ],
    },
    {
        "nome": "Política Monetária, Copom, RPM e Indicadores de Atividade/Inflação",
        "formato_prova": "Estudo de Caso Macroeconômico — Padrão FGV (20 a 30 linhas)",
        "faixa_linhas": (20, 30),
        "gatilhos": [
            "copom",
            "selic",
            "meta de inflacao",
            "teto da meta",
            "ipca",
            "focus",
            "desancoragem",
            "taxa neutra",
            "hiato do produto",
            "rpm",
            "politica monetaria",
            "producao industrial",
            "pnad",
            "desocupacao",
            "consumo aparente",
        ],
        "foco_banca": "A FGV cruza a leitura do Relatório de Política Monetária (RPM), Atas do Copom e ensaios do FGV IBRE com divulgações do IBGE (IPCA, PIB, PNAD) para cobrar diagnóstico de hiato do produto e canais de transmissão sem aceitar respostas genéricas.",
        "base_normativa": "LC nº 179/2021 (autonomia operacional do BCB), Decreto nº 12.079/2024 (Regime de Metas Contínuas), Regra de Taylor e Curva de Phillips Novo-Keynesiana.",
        "arcabouco": [
            "Regime de Metas Contínuas (Decreto nº 12.079/2024) e autonomia operacional do BCB (LC nº 179/2021)",
            "Regra de Taylor, hiato do produto (mercado de trabalho/PNAD vs. indústria/consumo aparente) e taxa neutra",
            "Canais de transmissão da Selic: estrutura a termo (juros), crédito, câmbio, ativos e expectativas (Focus)",
            "Diferença entre choques de oferta em itens voláteis e inflação subjacente de serviços (inércia e indexação)",
        ],
        "questao_enunciado": "Considere uma economia sob regime de metas contínuas na qual o mercado de trabalho permanece aquecido, enquanto setores industriais sensíveis ao crédito já desaceleram e as expectativas de inflação situam-se acima da meta. Responda tecnicamente (20 a 30 linhas):",
        "quesitos": [
            "a) Explique como o Copom utiliza indicadores de atividade e mercado de trabalho (PIB, indústria e PNAD Contínua) em conjunto com os núcleos do IPCA para estimar o hiato do produto;",
            "b) Por que a transmissão da política monetária contracionista ocorre de forma heterogênea entre a produção industrial e a inflação de serviços?",
            "c) Avalie o impacto da desancoragem das expectativas sobre o custo desinflacionário (taxa de sacrifício) e a postura requerida da autoridade monetária.",
        ],
        "esqueleto": [
            "Item (a) [6–9 linhas]: Defina hiato do produto na 1ª linha e explique que desocupação baixa + núcleos de serviços pressionados sinalizam hiato positivo, mesmo com moderação industrial.",
            "Item (b) [6–9 linhas]: Contraste bens industriais/duráveis (alta elasticidade ao custo e prazo do crédito) com serviços (dependentes da massa salarial real e maior rigidez/inércia).",
            "Item (c) [7–10 linhas]: Pela Curva de Phillips expectacional, mostre que expectativas desancoradas deslocam a inflação corrente para cima, elevando a taxa de sacrifício e exigindo juros contracionistas firmes.",
        ],
    },
    {
        "nome": "Regulação Prudencial, SFN, Resolução Bancária, Basileia/BIS e Cosif",
        "formato_prova": "Estudo de Caso Regulatório — Padrão FGV / CVM-BCB (20 a 30 linhas)",
        "faixa_linhas": (20, 30),
        "gatilhos": [
            "liquidacao extrajudicial",
            "sfn",
            "spb",
            "sistema de pagamentos",
            "open finance",
            "pix",
            "drex",
            "instituicao de pagamento",
            "sociedade de credito",
            "basileia",
            "basel committee",
            "cryptoasset",
            "ativos virtuais",
            "estabilidade financeira",
            "conglomerado prudencial",
            "comef",
            "ref",
            "cosif",
            "auditoria",
        ],
        "foco_banca": "Espelhando a CVM 2024 e o cargo de Auditor do BCB, a FGV monta uma situação-problema envolvendo instituição supervisionada (banco, IP ou SCD) e cobra falhas de mercado, enquadramento prudencial (Basileia/BIS), regime de resolução e reflexo contábil no Cosif.",
        "base_normativa": "Lei nº 4.595/1964, Lei nº 6.024/1974 (Liquidação/Intervenção), Lei nº 10.214/2001 (SPB), Lei nº 12.865/2013 (IPs), Res. CMN nº 4.553/2017 (S1–S5), Res. CMN nº 4.858/2020 e Res. BCB nº 92/2021 (Cosif), Res. CMN nº 4.966/2021 e Padrões de Basileia III (BIS).",
        "arcabouco": [
            "Economia da regulação financeira: assimetria de informação, risco moral, seleção adversa e externalidade de risco sistêmico",
            "Segmentação proporcional (S1 a S5), conglomerado prudencial e diretrizes de Basileia III / BIS (PR/RWA, LCR, NSFR e criptoativos)",
            "Regimes de resolução (Intervenção, RAET e Liquidação Extrajudicial — Lei nº 6.024/1974) e saída ordenada",
            "Conformidade contábil no Cosif (conciliação, perdas esperadas pela Res. CMN 4.966/21 e demonstrações especiais na liquidação)",
        ],
        "questao_enunciado": "Na condição de Auditor do Banco Central do Brasil diante da identificação de graves inconsistências contábeis, operacionais ou de solvência em entidade supervisionada integrante de conglomerado prudencial, responda objetivamente (20 a 30 linhas):",
        "quesitos": [
            "a) Apresente as falhas de mercado que fundamentam a regulação prudencial e explique como o princípio da proporcionalidade (segmentação S1–S5) compatibiliza competição e estabilidade no SFN;",
            "b) Diferencie o objetivo prudencial preventivo (colchões de Basileia III / supervisão do Comef) da decretação de liquidação extrajudicial (Lei nº 6.024/1974), indicando os deveres contábeis imediatos no Cosif;",
            "c) Explique como a regulação do SPB, do Open Finance e de novas exposições (como ativos virtuais/IPs) mitiga riscos operacionais e de contágio.",
        ],
        "esqueleto": [
            "Item (a) [6–9 linhas]: Cite de imediato assimetria informacional e externalidade de contágio, explicando que a regulação proporcional calibra exigências conforme porte e relevância sistêmica.",
            "Item (b) [7–10 linhas]: Distinga os requerimentos ex-ante de capital/liquidez (Basileia III) do regime ex-post de resolução (Lei 6.024/74) e aponte a exigência de inventário e demonstrações especiais de abertura no Cosif.",
            "Item (c) [6–9 linhas]: Demonstre que exigências de governança, segregação de recursos em IPs e ponderadores prudenciais conservadores (padrão BIS) impedem a contaminação do SFN.",
        ],
    },
    {
        "nome": "Economia Internacional, Política do Fed, Câmbio e Balanço de Pagamentos",
        "formato_prova": "Questão Discursiva de Economia Internacional — Padrão FGV (20 a 30 linhas)",
        "faixa_linhas": (20, 30),
        "gatilhos": [
            "balanca comercial",
            "saldo comercial",
            "cambio",
            "dolar",
            "balanco de pagamentos",
            "reservas internacionais",
            "federal reserve",
            "fomc",
            "federal funds",
            "fed",
            "tarifas",
            "fluxo de capitais",
            "estados unidos",
            "china",
            "oriente medio",
            "geopolitica",
        ],
        "foco_banca": "A FGV exige rigor analítico nos modelos abertos (Mundell-Fleming, Paridade Descoberta de Juros e identidade do Balanço de Pagamentos) para avaliar como decisões do Fed e choques externos afetam o câmbio e a inflação doméstica.",
        "base_normativa": "Lei nº 14.286/2021 (Marco Legal do Câmbio), Manual de Balanço de Pagamentos (BPM6/FMI), Modelo Mundell-Fleming e Paridade Descoberta de Juros (UIP).",
        "arcabouco": [
            "Identidade do Balanço de Pagamentos: Transações Correntes + Conta de Capital = Conta Financeira (incluindo Ativos de Reserva)",
            "Condição de Paridade Descoberta de Juros (diferencial Selic vs. Fed Funds deduzido do prêmio de risco soberano)",
            "Modelo Mundell-Fleming sob mobilidade de capitais e câmbio flutuante (Trilema Macroeconômico)",
            "Repasse cambial (pass-through) ao IPCA e atuação do BCB em disfuncionalidades de liquidez (swaps cambiais e reservas)",
        ],
        "questao_enunciado": "Mesmo diante de saldos comerciais superavitários, economias emergentes podem enfrentar forte depreciação cambial em momentos de aperto monetário nos EUA ou elevação de incertezas globais e fiscais. Responda tecnicamente (20 a 30 linhas):",
        "quesitos": [
            "a) Com base na estrutura do Balanço de Pagamentos e na paridade descoberta de juros, explique por que um superávit comercial robusto pode coexistir com depreciação nominal da moeda doméstica;",
            "b) Analise os canais pelos quais decisões do Federal Reserve (FOMC) e choques geopolíticos afetam a inflação brasileira (pass-through) e o balanço de riscos do Copom;",
            "c) Delimite o papel das reservas internacionais e dos instrumentos cambiais do BCB no regime de câmbio flutuante.",
        ],
        "esqueleto": [
            "Item (a) [7–9 linhas]: Responda na 1ª linha que o câmbio de curto prazo responde predominantemente aos fluxos da Conta Financeira e à UIP (juros externos maiores + prêmio de risco superam o efeito comercial).",
            "Item (b) [6–9 linhas]: Explicite o repasse cambial aos bens comercializáveis/insumos e o risco de contaminação secundária das expectativas de inflação.",
            "Item (c) [6–9 linhas]: Destaque que no câmbio flutuante o BCB não persegue meta cambial, atuando com swaps/leilões de linha apenas para corrigir disfuncionalidades de liquidez e volatilidade excessiva.",
        ],
    },
]

CENARIO_PADRAO = CENARIOS_DISCURSIVOS[1]


def eh_ruido(titulo: str, resumo: str) -> bool:
    texto = normalizar(f"{titulo} {resumo}")
    return any(termo in texto for termo in TERMOS_RUIDO)


def classificar_item(item: dict) -> dict:
    titulo_norm = normalizar(item.get("titulo", ""))
    resumo_norm = normalizar(item.get("resumo", ""))

    pontuacao_por_eixo = {}
    palavras_encontradas = []

    for eixo, mapa_termos in EIXOS_BACEN.items():
        pts = 0.0
        for termo, peso in mapa_termos.items():
            if len(termo) <= 4:
                padrao = rf"\b{re.escape(termo)}\b"
                no_titulo = bool(re.search(padrao, titulo_norm))
                no_resumo = bool(re.search(padrao, resumo_norm))
            else:
                no_titulo = termo in titulo_norm
                no_resumo = termo in resumo_norm

            if no_titulo:
                pts += peso * 1.45
                palavras_encontradas.append(termo)
            elif no_resumo:
                pts += peso
                palavras_encontradas.append(termo)
        pontuacao_por_eixo[eixo] = pts

    melhor_eixo = max(pontuacao_por_eixo, key=pontuacao_por_eixo.get)
    score_tematico = pontuacao_por_eixo[melhor_eixo]
    score_total_temas = sum(pontuacao_por_eixo.values())

    if score_tematico <= 0:
        melhor_eixo = item.get("eixo_padrao", "Macroeconomia e Política Monetária")

    bonus_densidade = 0
    if len(item.get("resumo", "")) >= 160:
        bonus_densidade += 5
    if item.get("camada") == 1:
        bonus_densidade += 12

    score_final = round(item.get("peso_fonte", 10) + min(score_total_temas, 60) + bonus_densidade, 1)

    item["eixo_bacen"] = melhor_eixo
    item["score_tematico"] = round(score_total_temas, 1)
    item["score_final"] = score_final
    item["palavras_chave"] = sorted(set(palavras_encontradas))[:6]
    item["ruido"] = eh_ruido(item.get("titulo", ""), item.get("resumo", ""))
    return item


def gerar_enquadramento_discursivo(item: dict | None) -> dict:
    if not item:
        return CENARIO_PADRAO

    texto = normalizar(f"{item.get('titulo', '')} {item.get('resumo', '')} {item.get('previa', '')}")
    melhor_cenario = None
    melhor_hits = 0

    for cenario in CENARIOS_DISCURSIVOS:
        hits = 0
        for g in cenario["gatilhos"]:
            if len(g) <= 4:
                if re.search(rf"\b{re.escape(g)}\b", texto):
                    hits += 1
            elif g in texto:
                hits += 1
        if hits > melhor_hits:
            melhor_hits = hits
            melhor_cenario = cenario

    if melhor_cenario:
        return melhor_cenario

    eixo = item.get("eixo_bacen", "")
    mapa_eixo = {
        "Finanças Públicas e Dinâmica da Dívida": CENARIOS_DISCURSIVOS[0],
        "Macroeconomia e Política Monetária": CENARIOS_DISCURSIVOS[1],
        "Regulação Prudencial, SFN e Cosif": CENARIOS_DISCURSIVOS[2],
        "Economia Internacional, Câmbio e Geopolítica": CENARIOS_DISCURSIVOS[3],
    }
    return mapa_eixo.get(eixo, CENARIO_PADRAO)


def construir_ficha_repertorio(item: dict | None, enquadramento: dict) -> dict:
    if not item:
        return {
            "dado": "Sem dado coletado nesta execução.",
            "autoridade": "Banco Central do Brasil / FGV IBRE / IBGE / IPEA / BIS",
            "exemplo": "Aguardando leitura principal.",
            "base_legal": enquadramento.get("base_normativa", ""),
            "texto_copiar": "",
        }

    texto_fonte = f"{item.get('previa', '')} {item.get('resumo', '')}".strip()
    sentencas = [s.strip() for s in re.split(r"(?<=[.!?])\s+", texto_fonte) if len(s.strip()) > 35]
    dado_estatistico = next((s for s in sentencas if re.search(r"\d", s)), "")
    if not dado_estatistico:
        dado_estatistico = sentencas[0] if sentencas else item.get("titulo", "")
    if len(dado_estatistico) > 240:
        dado_estatistico = dado_estatistico[:237].rstrip(" ,;:-") + "…"

    autoridade = f"{item.get('fonte_nome', 'Fonte oficial')} ({item.get('data_legivel', 'Recente')})"
    exemplo = f"Caso concreto: “{item.get('titulo', '')}” — aplicável ao eixo {item.get('eixo_bacen', '')}."
    base_legal = enquadramento.get("base_normativa", "")

    texto_copiar = (
        f"FICHA DE REPERTÓRIO (BANCA FGV) — {item.get('eixo_bacen', '').upper()}\n"
        f"Tema: {item.get('titulo', '')}\n"
        f"1) Dado/Fato atualizado: {dado_estatistico}\n"
        f"2) Autoridade/Fonte primária: {autoridade}\n"
        f"3) Exemplo prático: {exemplo}\n"
        f"4) Base normativa/teórica: {base_legal}\n"
        f"Link oficial: {item.get('link', '')}"
    )
    return {
        "dado": dado_estatistico,
        "autoridade": autoridade,
        "exemplo": exemplo,
        "base_legal": base_legal,
        "texto_copiar": texto_copiar,
    }


def extrair_glossario_da_edicao(itens: list, limite: int = 6) -> list:
    corpus = normalizar(
        " ".join(f"{it.get('titulo', '')} {it.get('resumo', '')} {it.get('previa', '')}" for it in itens)
    )
    encontrados = []
    for titulo_termo, gatilhos, definicao, frase_modelo in GLOSSARIO_TECNICO:
        hits = 0
        for g in gatilhos:
            if len(g) <= 4:
                if re.search(rf"\b{re.escape(g)}\b", corpus):
                    hits += 1
            elif g in corpus:
                hits += 1
        if hits > 0:
            encontrados.append(
                {
                    "termo": titulo_termo,
                    "definicao": definicao,
                    "frase_modelo": frase_modelo,
                    "hits": hits,
                }
            )

    encontrados.sort(key=lambda x: x["hits"], reverse=True)
    return encontrados[:limite]
