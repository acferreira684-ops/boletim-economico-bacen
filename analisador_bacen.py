"""
Classificador e Laboratório de Prova Discursiva — Auditor do Banco Central
(Área 2 — Economia e Finanças).

Calibrado para a estrutura real da prova discursiva da Área 2:
- Estudos de Caso Técnicos (até 30 linhas, na condição de Auditor do BCB,
  articulando SFN, Regulação Prudencial, Cosif/Contabilidade Bancária e Riscos);
- Dissertações Técnicas e de Conjuntura/Política Econômica (30 a 45 linhas,
  partindo de relatórios oficiais como IFI/RAF, Notas/Atas do BCB, IPEA e FGV IBRE);
- Ficha de Banco de Repertório nos 4 pilares (Dado/Fato, Autoridade, Exemplo, Base Legal/Teórica);
- Glossário de rigor técnico com frase-modelo para discursiva.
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
        "ipca": 10,
        "inflacao": 8,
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
        "pib": 8,
        "ibc-br": 9,
        "atividade economica": 8,
        "consumo aparente": 9,
        "bens industriais": 7,
        "produtividade": 8,
        "mercado de trabalho": 7,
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
        "contas publicas": 10,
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
        "comef": 12,
        "risco sistemico": 13,
        "basileia": 13,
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
        "federal reserve": 11,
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
        "Regime de resolução decretado pelo BCB (Lei nº 6.024/1974) em caso de insolvência ou infrações graves às normas prudenciais. No âmbito contábil (Cosif), impõe ao liquidante o levantamento de demonstrações financeiras especiais de abertura com base em inventário geral de ativos e passivos.",
        "“A decretação de liquidação extrajudicial preserva a higidez do Sistema Financeiro Nacional (SFN) ao conter o risco de contágio e assegurar a apuração fidedigna do patrimônio por meio de demonstrações contábeis especiais.”",
    ),
    (
        "Dívida Líquida do Setor Público (DLSP) vs. DBGG",
        ["divida liquida", "dlsp", "divida bruta", "dbgg"],
        "A Dívida Bruta do Governo Geral (DBGG) soma todas as obrigações do governo sem abater ativos; já a Dívida Líquida do Setor Público (DLSP) desconta ativos financeiros (incluindo reservas internacionais), ficando sensível à taxa de câmbio.",
        "“Embora a DLSP incorpore ativos como reservas internacionais, a trajetória da DBGG em proporção do PIB permanece o termômetro central de solvência intertemporal observado pelo mercado.”",
    ),
    (
        "Dinâmica da Dívida Pública e Resultado Primário",
        ["deficit primario", "superavit primario", "resultado primario", "divida publica"],
        "Pela restrição orçamentária intertemporal, Δb = (r − g)·b − s: quando o juro real (r) supera o crescimento do produto (g), somente superávits primários (s) consistentes impedem a trajetória explosiva da relação dívida/PIB.",
        "“Em um cenário de juro real estruturalmente superior ao crescimento do PIB (r > g), déficits primários recorrentes ampliam o esforço fiscal requerido para estabilizar o endividamento público.”",
    ),
    (
        "Desvinculação de Receitas da União (DRU)",
        ["dru", "desvinculacao de receitas"],
        "Mecanismo constitucional que libera parcela de receitas vinculadas para livre alocação orçamentária, mitigando a rigidez fiscal sem alterar por si só a trajetória estrutural das despesas obrigatórias.",
        "“A ampliação da desvinculação de receitas atenua a rigidez alocativa do orçamento federal, mas não substitui medidas estruturais de contenção da expansão das despesas obrigatórias.”",
    ),
    (
        "Regime de Metas para a Inflação (Meta Contínua)",
        ["meta de inflacao", "teto da meta", "desancoragem", "expectativas de inflacao", "focus"],
        "Arcabouço regulamentado pelo Decreto nº 12.079/2024 no qual o Conselho Monetário Nacional (CMN) define o centro e o intervalo de tolerância do IPCA em base contínua, cabendo ao BCB calibrar a Selic no horizonte relevante.",
        "“A desancoragem persistente das expectativas coletadas no Relatório Focus eleva a taxa de sacrifício exigida para reconduzir a inflação ao centro da meta contínua.”",
    ),
    (
        "Taxa Selic, Copom e Balanço de Riscos",
        ["selic", "copom", "balanco de riscos"],
        "A taxa básica de juros é definida pelo Comitê de Política Monetária (Copom) a partir de modelos semiestruturais, hiato do produto, dinâmica dos núcleos de inflação e avaliação assimétrica ou simétrica dos riscos domésticos e externos.",
        "“Diante de um balanço de riscos assimétrico para cima — pressionado por choques externos e incerteza fiscal —, a manutenção de juros contracionistas preserva a credibilidade da autoridade monetária.”",
    ),
    (
        "Sistema de Pagamentos Brasileiro (SPB) e Infraestruturas",
        ["sistema de pagamentos", "spb", "pix", "open finance", "drex"],
        "Regido pela Lei nº 10.214/2001, abrange câmaras, prestadores de serviços de liquidação e arranjos de pagamento (Lei nº 12.865/2013), garantindo liquidação segura, redução do risco sistêmico e eficiência operacional.",
        "“O aperfeiçoamento normativo das infraestruturas do Sistema de Pagamentos Brasileiro (SPB) reduz o risco de liquidação e concilia inovação tecnológica com estabilidade financeira.”",
    ),
    (
        "Instituição de Pagamento (IP) e Sociedades de Crédito (SCD/SCMEPP)",
        ["instituicao de pagamento", "sociedade de credito", "scd", "scmepp"],
        "Entidades reguladas pelo BCB sob o princípio da proporcionalidade prudencial: IPs operam serviços de pagamento sem intermediação creditícia; SCDs concedem crédito exclusivamente com recursos próprios em plataforma eletrônica.",
        "“A supervisão baseada em risco aplicada a instituições de pagamento e sociedades de crédito direto assegura competitividade no SFN sem flexibilizar exigências de governança e escrituração no Cosif.”",
    ),
    (
        "Consumo Aparente e Hiato do Produto",
        ["consumo aparente", "bens industriais", "atividade economica", "ibc-br"],
        "O consumo aparente (Produção Nacional + Importações − Exportações) mede a absorção interna de bens industriais e serve como proxy de alta frequência para avaliar o grau de aquecimento da demanda agregada e o hiato do produto.",
        "“A moderação do consumo aparente de bens industriais fornece evidência de transmissão da política monetária sobre setores sensíveis ao crédito, contribuindo para o fechamento gradual do hiato do produto.”",
    ),
    (
        "Dominância Fiscal e Interação Monetário-Fiscal",
        ["dominancia fiscal", "ajuste fiscal", "arcabouco fiscal", "politica fiscal", "tensao fiscal"],
        "Situação em que a deterioração fiscal severa compromete a eficácia da política monetária: altas de juros elevam o risco soberano, depreciam o câmbio e realimentam expectativas inflacionárias (Sargent & Wallace).",
        "“A credibilidade do Regime Fiscal Sustentável é condição necessária para conter prêmios na estrutura a termo da taxa de juros (ETTJ) e evitar qualquer aproximação de um quadro de dominância fiscal.”",
    ),
    (
        "Balança Comercial, Câmbio e Choques Geopolíticos",
        ["saldo comercial", "balanca comercial", "dolar", "cambio", "balanco de pagamentos", "oriente medio", "conflitos", "estados unidos"],
        "Superávits comerciais fortalecem a conta de Transações Correntes, mas choques geopolíticos e prêmios de risco doméstico impactam fluxos financeiros, a taxa de câmbio e o repasse cambial (pass-through) ao IPCA.",
        "“Embora superávits comerciais robustos amorteçam vulnerabilidades externas, choques geopolíticos e prêmios de risco doméstico ampliam a volatilidade cambial e pressionam preços comercializáveis.”",
    ),
    (
        "Estabilidade Financeira, Comef e Basileia III",
        ["comef", "basileia", "macroprudencial", "estabilidade financeira", "risco sistemico", "solvencia", "liquidez", "ref"],
        "O Comitê de Estabilidade Financeira (Comef) define a política macroprudencial (como o Adicional Contracíclico de Capital Principal — ACPContracíclico) e monitora solvência, liquidez (LCR/NSFR) e testes de estresse do SFN.",
        "“A calibração de instrumentos macroprudenciais pelo Comef e a manutenção de colchões de capital aderentes a Basileia III ampliam a capacidade do sistema bancário de absorver choques adversos.”",
    ),
    (
        "Receitas Cíclicas do Setor Extrativo",
        ["setor extrativo", "petroleo", "royalties"],
        "Arrecadação governamental vinculada a commodities (royalties e participações especiais), caracterizada por elevada volatilidade e dependência de preços internacionais e taxa de câmbio.",
        "“A dependência de receitas extraordinárias do setor extrativo exige leitura cautelosa do resultado primário efetivo frente ao resultado estrutural em horizontes plurianuais.”",
    ),
    (
        "Relatório de Acompanhamento Fiscal (RAF / IFI)",
        ["raf", "ifi", "acompanhamento fiscal", "governo central"],
        "Análise mensal independente produzida pela Instituição Fiscal Independente (Senado Federal) sobre execução orçamentária, cumprimento das metas fiscais e projeções de médio prazo da dívida pública.",
        "“Os diagnósticos do Relatório de Acompanhamento Fiscal (RAF) evidenciam o estreitamento do espaço fiscal diante da rigidez das despesas obrigatórias e do custo de rolagem da dívida.”",
    ),
]


CENARIOS_DISCURSIVOS = [
    {
        "nome": "Finanças Públicas, Dinâmica da Dívida e Interação Monetário-Fiscal",
        "formato_prova": "Dissertação Técnica / Análise de Relatório Fiscal (30 a 45 linhas)",
        "faixa_linhas": (30, 45),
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
        ],
        "foco_banca": "Tema recorrente na Área 2 (Economia e Finanças): a banca frequentemente parte de dados do IFI/RAF ou de estudos fiscais para exigir análise rigorosa da trajetória da dívida pública e seus reflexos na política monetária do BCB.",
        "base_normativa": "Constituição Federal (arts. 165–169), Lei de Responsabilidade Fiscal (LC nº 101/2000), Regime Fiscal Sustentável (LC nº 200/2023) e Equação da Dinâmica da Dívida Δb = (r − g)·b − s.",
        "arcabouco": [
            "Equação da dinâmica da dívida: Δb = (r − g)·b − s (diferencial juro real vs. PIB e esforço primário)",
            "Distinção técnica entre DLSP (abate ativos como reservas) e DBGG (dívida bruta do governo geral)",
            "Regime Fiscal Sustentável (LC nº 200/2023) e LRF (LC nº 101/2000) vs. receitas cíclicas/extraordinárias",
            "Transbordamento fiscal sobre a ETTJ, taxa neutra de juros e risco de dominância fiscal (Sargent & Wallace)",
        ],
        "questao_enunciado": "Considerando os indicadores fiscais recentes e o debate sobre sustentabilidade do endividamento público brasileiro, redija um texto dissertativo (30 a 45 linhas) abordando necessariamente:",
        "quesitos": [
            "a) A diferença técnica entre DLSP e DBGG e os determinantes da variação da relação dívida/PIB segundo a restrição orçamentária intertemporal do governo;",
            "b) Os limites de se apoiar o ajuste fiscal em receitas cíclicas, desvinculações pontuais ou medidas não recorrentes diante da rigidez das despesas obrigatórias;",
            "c) Como a percepção de risco fiscal afeta a estrutura a termo da taxa de juros (ETTJ), a taxa neutra e a condução da política monetária pelo Banco Central.",
        ],
        "esqueleto": [
            "Parágrafo 1 (Introdução + Conceito): Contextualize o desafio fiscal atual, defina a restrição orçamentária intertemporal e diferencie DLSP de DBGG explicitando Δb = (r − g)·b − s.",
            "Parágrafo 2 (Diagnóstico Fiscal): Analise o papel do resultado primário estrutural frente a receitas extraordinárias/cíclicas e a rigidez do orçamento à luz da LRF e da LC nº 200/2023.",
            "Parágrafo 3 (Elo com o BCB + Fechamento): Demonstre o impacto sobre prêmios na ETTJ, câmbio, taxa neutra e ancoragem de expectativas, concluindo sobre a necessidade de coordenação fiscal-monetária.",
        ],
    },
    {
        "nome": "Política Monetária, Copom e Mecanismos de Transmissão",
        "formato_prova": "Dissertação Técnica a partir de Comunicado/Ata do BCB (30 a 45 linhas)",
        "faixa_linhas": (30, 45),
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
        ],
        "foco_banca": "Núcleo duro de Economia Monetária na Área 2: exige domínio preciso dos mecanismos de transmissão da política monetária, da função de reação do Copom e da comunicação institucional do BCB.",
        "base_normativa": "LC nº 179/2021 (autonomia operacional do BCB), Decreto nº 3.088/1999 e Decreto nº 12.079/2024 (Regime de Metas Contínuas para a Inflação), Regra de Taylor e Curva de Phillips.",
        "arcabouco": [
            "Autonomia do BCB (LC nº 179/2021) e Regime de Metas Contínuas (Decreto nº 12.079/2024)",
            "Função de reação (Regra de Taylor), Curva de Phillips expectacional e Hiato do Produto",
            "Cinco canais de transmissão: juros, crédito, câmbio, preços de ativos e expectativas",
            "Núcleos de inflação (serviços subjacentes), balanço de riscos e taxa de sacrifício",
        ],
        "questao_enunciado": "Tendo como referência a atuação do Banco Central do Brasil como executor da política monetária no regime de metas para a inflação, redija um texto dissertativo (30 a 45 linhas) abordando necessariamente:",
        "quesitos": [
            "a) O arranjo institucional do regime de metas contínuas no Brasil e o papel da autonomia operacional do BCB (LC nº 179/2021) na mitigação do viés inflacionário;",
            "b) Os mecanismos de transmissão pelos quais a taxa Selic contracionista atua sobre demanda agregada, crédito, câmbio e expectativas;",
            "c) Como choques externos (geopolítica/juros globais) e a composição da cesta/núcleos do IPCA condicionam o balanço de riscos do Copom.",
        ],
        "esqueleto": [
            "Parágrafo 1 (Arranjo Institucional): Apresente a função do BCB como executor da política monetária sob a LC nº 179/2021 e o regime de metas contínuas (CMN/Copom).",
            "Parágrafo 2 (Transmissão e Modelos): Articule taxa real vs. taxa neutra, hiato do produto e os canais de crédito, câmbio e expectativas na convergência da inflação.",
            "Parágrafo 3 (Balanço de Riscos e Credibilidade): Explique como choques externos e desancoragem no Focus elevam o custo desinflacionário e reforçam a importância da transparência nas Atas do Copom.",
        ],
    },
    {
        "nome": "Regulação Prudencial, Resolução Bancária, SPB e Cosif",
        "formato_prova": "Estudo de Caso Técnico — Na condição de Auditor do BCB (até 30 linhas)",
        "faixa_linhas": (25, 30),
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
            "estabilidade financeira",
            "conglomerado prudencial",
            "comef",
            "ref",
            "cosif",
            "auditoria",
        ],
        "foco_banca": "Formato clássico de Estudo de Caso da Área 2: coloca o candidato 'na condição de Auditor do Banco Central do Brasil' para avaliar governança, supervisão prudencial, regimes de resolução, SPB e conformidade contábil no Cosif.",
        "base_normativa": "Lei nº 4.595/1964 (SFN), Lei nº 6.024/1974 (Liquidação/Intervenção), DL nº 2.321/1987 (RAET), Lei nº 10.214/2001 (SPB), Lei nº 12.865/2013 (IPs), Res. CMN nº 4.858/2020 e Res. BCB nº 92/2021 (Cosif), Res. CMN nº 4.966/2021 (IFRS 9).",
        "arcabouco": [
            "Supervisão baseada em risco e segmentação prudencial proporcional (S1 a S5 — Res. CMN nº 4.553/2017)",
            "Regimes especiais de resolução (Intervenção, RAET e Liquidação Extrajudicial — Lei nº 6.024/1974)",
            "Obrigatoriedade do Cosif (Res. CMN nº 4.858/2020 e Res. BCB nº 92/2021) e demonstrações especiais na liquidação",
            "Basileia III (PR/RWA, LCR, NSFR), Comef e segurança jurídica/operacional do SPB (Lei nº 10.214/2001)",
        ],
        "questao_enunciado": "Na condição de Auditor do Banco Central do Brasil encarregado de avaliar riscos em instituições reguladas e infraestruturas do SFN, redija texto dissertativo (até 30 linhas) abordando necessariamente:",
        "quesitos": [
            "a) O fundamento econômico da regulação prudencial e da atuação tempestiva do BCB para mitigar risco sistêmico e contágio;",
            "b) Os instrumentos de resolução bancária (intervenção, RAET e liquidação extrajudicial) e os deveres contábeis correlatos no âmbito do Cosif;",
            "c) Como a atualização das regras do SPB e do Open Finance equilibra inovação e competição com governança, liquidez e proteção aos usuários.",
        ],
        "esqueleto": [
            "Parágrafo 1 (Fundamento Prudencial): Explique brevemente assimetria de informação, risco moral e externalidade sistêmica no SFN, situando o papel supervisor do BCB (Lei 4.595/64 e Basileia III).",
            "Parágrafo 2 (Resolução e Cosif): Detalhe a saída ordenada via regimes especiais (Lei 6.024/74 / DL 2.321/87) e a exigência de escrituração fidedigna, conciliação e demonstrações especiais no Cosif.",
            "Parágrafo 3 (SPB e Inovação Segura): Mostre como regras robustas para SPB, IPs e Open Finance (Lei 10.214/01 e Lei 12.865/13) elevam a eficiência do mercado financeiro sem fragilizar a estabilidade.",
        ],
    },
    {
        "nome": "Economia Internacional, Câmbio e Geopolítica Econômica",
        "formato_prova": "Dissertação Técnica / Conjuntura Internacional (30 a 45 linhas)",
        "faixa_linhas": (30, 45),
        "gatilhos": [
            "balanca comercial",
            "saldo comercial",
            "cambio",
            "dolar",
            "balanco de pagamentos",
            "reservas internacionais",
            "federal reserve",
            "fed",
            "tarifas",
            "fluxo de capitais",
            "estados unidos",
            "china",
            "oriente medio",
            "geopolitica",
        ],
        "foco_banca": "Combina Economia Internacional (Mundell-Fleming, Balanço de Pagamentos, Paridade de Juros) com atualidades geopolíticas e comerciais (tarifas, EUA–China, choques energéticos), muito cobradas em textos de 35 a 45 linhas.",
        "base_normativa": "Lei nº 14.286/2021 (Marco Legal do Câmbio), Regime de Câmbio Flutuante (tripé macroeconômico), Modelo Mundell-Fleming e Condição de Paridade Descoberta de Juros.",
        "arcabouco": [
            "Balanço de Pagamentos (Transações Correntes vs. Conta Financeira) e papel das Reservas Internacionais",
            "Modelo Mundell-Fleming com mobilidade de capitais e Trilema Macroeconômico",
            "Paridade Descoberta de Juros (diferencial Selic–Fed Funds + prêmio de risco país)",
            "Repasse cambial (pass-through) e impactos de tarifas/choques geopolíticos nas cadeias globais",
        ],
        "questao_enunciado": "Considerando a inserção comercial e financeira do Brasil diante de choques externos e tensões geopolíticas recentes, redija um texto dissertativo (30 a 45 linhas) abordando necessariamente:",
        "quesitos": [
            "a) A articulação entre saldo comercial, transações correntes e fluxos de capitais na determinação da taxa de câmbio;",
            "b) Como o aperto financeiro global (Fed/Treasuries) e tarifas ou conflitos geopolíticos se transmitem à economia brasileira;",
            "c) O papel das reservas internacionais e os limites da intervenção do BCB no regime de câmbio flutuante sob a Lei nº 14.286/2021.",
        ],
        "esqueleto": [
            "Parágrafo 1 (Balanço de Pagamentos): Situe o saldo comercial e as transações correntes no financiamento externo brasileiro e no tripé macroeconômico.",
            "Parágrafo 2 (Choques Externos e Câmbio): Aplique a paridade descoberta de juros e Mundell-Fleming para explicar o impacto de juros globais, tarifas e tensões geopolíticas sobre câmbio e termos de troca.",
            "Parágrafo 3 (Atuação do BCB): Detalhe o repasse cambial ao IPCA e o uso técnico de swaps/leilões de linha e reservas como amortecedores de liquidez sem fixar a taxa de câmbio.",
        ],
    },
]

CENARIO_PADRAO = {
    "nome": "Atividade Econômica, Hiato do Produto e Produtividade",
    "formato_prova": "Dissertação Técnica de Conjuntura Macro (30 a 45 linhas)",
    "faixa_linhas": (30, 45),
    "foco_banca": "A interpretação técnica de indicadores reais (PIB, IBC-Br, consumo aparente, mercado de trabalho) sustenta a avaliação do hiato do produto e das defasagens da política monetária nas discursivas da Área 2.",
    "base_normativa": "Contabilidade Nacional (PIB pela ótica da produção, demanda e renda), Conceito de Hiato do Produto, Curva de Phillips e Produtividade Total dos Fatores (PTF).",
    "arcabouco": [
        "Decomposição da demanda agregada (C + I + G + X − M) e indicador de Consumo Aparente (IPEA)",
        "Hiato do Produto (PIB efetivo vs. PIB potencial) e capacidade ociosa",
        "Assimetria da transmissão monetária entre bens industriais (sensíveis ao crédito) e serviços",
        "Produtividade Total dos Fatores (PTF) e formação bruta de capital fixo no crescimento não inflacionário",
    ],
    "questao_enunciado": "Com base nos indicadores recentes de atividade econômica e demanda interna no Brasil, redija um texto dissertativo (30 a 45 linhas) analisando necessariamente:",
    "quesitos": [
        "a) Como indicadores setoriais (consumo aparente industrial, IBC-Br e mercado de trabalho) auxiliam na estimação do hiato do produto;",
        "b) Por que os efeitos defasados da taxa Selic atingem de forma heterogênea a indústria, o comércio e o setor de serviços;",
        "c) O papel do investimento e dos ganhos de produtividade na expansão do PIB potencial sem gerar pressões inflacionárias.",
    ],
    "esqueleto": [
        "Parágrafo 1 (Conceito e Indicadores): Defina hiato do produto e explique como o consumo aparente e o IBC-Br sinalizam o ritmo da demanda agregada.",
        "Parágrafo 2 (Transmissão Setorial): Contraste a sensibilidade da indústria/bens de capital ao custo do crédito com a persistência do setor de serviços ligado à massa salarial.",
        "Parágrafo 3 (Oferta Agregada): Conclua ressaltando que reformas de produtividade e investimento ampliam o produto potencial e reduzem o trade-off entre crescimento e inflação.",
    ],
}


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
    if len(item.get("resumo", "")) >= 180:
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
    """
    Constrói a Ficha de Banco de Repertório nos 4 pilares de prova discursiva:
    (1) Dado/Fato atualizado, (2) Autoridade/Fonte citável,
    (3) Exemplo prático do caso do dia, (4) Dispositivo legal/teórico aplicável.
    """
    if not item:
        return {
            "dado": "Sem dado coletado nesta execução.",
            "autoridade": "Banco Central do Brasil / FGV IBRE / IPEA / IFI",
            "exemplo": "Aguardando leitura principal.",
            "base_legal": enquadramento.get("base_normativa", ""),
            "texto_copiar": "",
        }

    # Extrai frase com número/percentual (se houver) para o pilar de Dado Estatístico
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
        f"FICHA DE REPERTÓRIO — {item.get('eixo_bacen', '').upper()}\n"
        f"Tema: {item.get('titulo', '')}\n"
        f"1) Dado/Fato atualizado: {dado_estatistico}\n"
        f"2) Autoridade/Fonte: {autoridade}\n"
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
