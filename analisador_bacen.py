"""
Classificador e Laboratório Completo de Prova Discursiva — Auditor do Banco Central
(Área 2 — Economia e Finanças • Banca FGV).

Construído a partir da metodologia integral de produção textual aplicada à Área 2:
1. Pirâmide Semântica (Assunto -> Tema -> Tese ou Pressuposto Orientador / Ideia-Guia);
2. Escolha técnica da Estrutura Formal (Estudo de Caso, Estrutura Simplificada para
   questões fechadas com tópicos, ou Estrutura Clássica para temas abertos), com as
   duas aberturas técnicas (Introdução Conceitual vs. Introdução Parafraseada);
3. Engenharia interna do parágrafo em 4 movimentos (Tópico frasal -> Fundamentação
   normativa/teórica -> Aplicação/Dado -> Fechamento reconectado à ideia-guia),
   respeitando a proibição de numerar/letrar parágrafos e a progressão por conectivos;
4. Proposta de Solução Modelo (oculta em <details>) para comparação cláusula por
   cláusula após a prática manuscrita/cronometrada;
5. Cobertura integral dos 6 grandes blocos temáticos da Área 2 (Cosif/Contabilidade
   Bancária; Política Monetária/LC 179/Mercado Aberto; Finanças Públicas/NFSP/IS-LM;
   Regulação Prudencial/SFN/VaR-ES; Economia Internacional/Mundell-Fleming; e
   Microeconomia/Falhas de Mercado/Bens Públicos);
6. Banco de Repertório nos 4 pilares + Glossário com frase-modelo.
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
        "quantitative easing": 12,
        "curva de phillips": 11,
        "lei de okun": 11,
        "regra de taylor": 11,
        "neutralidade da moeda": 11,
        "mercado aberto": 11,
        "compromissadas": 11,
        "redesconto": 11,
        "compulsorio": 11,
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
        "regime fiscal sustentavel": 12,
        "divida publica": 12,
        "divida liquida": 13,
        "divida bruta": 13,
        "dlsp": 13,
        "dbgg": 13,
        "nfsp": 13,
        "necessidade de financiamento": 12,
        "acima da linha": 12,
        "abaixo da linha": 12,
        "deficit primario": 13,
        "superavit primario": 13,
        "resultado primario": 12,
        "resultado nominal": 11,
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
        "crowding-out": 12,
        "multiplicador": 10,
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
        "cooperativas de credito": 10,
        "pix": 9,
        "drex": 11,
        "open finance": 11,
        "cmn": 11,
        "conselho monetario nacional": 12,
        "spb": 12,
        "sistema de pagamentos": 12,
        "inadimplencia": 8,
        "liquidez": 9,
        "solvencia": 11,
        "cosif": 14,
        "elenco de contas": 13,
        "escrituracao": 12,
        "conciliacao": 11,
        "ativo intangivel": 12,
        "ativo fiscal diferido": 13,
        "credito tributario": 11,
        "valor recuperavel": 11,
        "balancete": 11,
        "comite de auditoria": 12,
        "auditoria independente": 11,
        "provisao": 9,
        "perda esperada": 12,
        "ativo problematico": 12,
        "pld": 10,
        "lavagem de dinheiro": 10,
        "supervisao": 9,
        "banking supervision": 12,
    },
    "Mercado Financeiro, Riscos (VaR/ES) e Microeconomia": {
        "curva de juros": 11,
        "ettj": 12,
        "titulos publicos": 11,
        "marcacao a mercado": 12,
        "valor justo": 11,
        "custo amortizado": 11,
        "duration": 11,
        "valor em risco": 13,
        "expected shortfall": 13,
        "var": 10,
        "monte carlo": 10,
        "renda fixa": 9,
        "mercado de capitais": 10,
        "cvm": 9,
        "derivativos": 10,
        "credito": 7,
        "credito direcionado": 11,
        "spread bancario": 11,
        "concentracao bancaria": 11,
        "custo de capital": 10,
        "risco de credito": 12,
        "risco de mercado": 12,
        "risco de liquidez": 12,
        "risco operacional": 11,
        "falhas de mercado": 11,
        "bem publico": 11,
        "bens publicos": 11,
        "externalidades": 10,
        "assimetria de informacao": 11,
        "monopolio": 10,
        "concorrencia": 8,
        "markup": 11,
    },
    "Economia Internacional, Câmbio e Geopolítica": {
        "cambio": 10,
        "taxa de cambio": 11,
        "moeda funcional": 12,
        "dolar": 7,
        "balanco de pagamentos": 12,
        "balanca comercial": 10,
        "saldo comercial": 10,
        "conta corrente": 11,
        "transacoes correntes": 11,
        "reservas internacionais": 12,
        "mundell-fleming": 12,
        "ancora cambial": 11,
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

CONECTIVOS_GUIA = [
    ("1º Tópico / Abertura", "Em primeiro lugar, no que tange a... • Inicialmente, esclareça-se que... • Em relação a..."),
    ("2º Tópico / Continuidade", "Quanto a... • Ademais, no tocante a... • Acrescente-se que... • Paralelamente..."),
    ("3º Tópico / Contraste", "No que concerne a... • Por sua vez... • Contudo, não obstante... • Entretanto..."),
    ("Último Tópico / Fechamento", "Por fim, relativamente a... • Em face do exposto, conclui-se que... • Dessarte..."),
]

GLOSSARIO_TECNICO = [
    (
        "Liquidação Extrajudicial e Demonstrações Especiais (Cosif)",
        ["liquidacao extrajudicial", "raet", "conglomerado prudencial"],
        "Regime de resolução decretado pelo BCB (Lei nº 6.024/1974) diante de insolvência ou graves infrações prudenciais. No Cosif, obriga o liquidante a elaborar demonstrações financeiras especiais de abertura com base em inventário geral de bens, direitos e obrigações.",
        "“A decretação de liquidação extrajudicial preserva a higidez do Sistema Financeiro Nacional (SFN) ao estancar o risco de contágio e exigir demonstrações contábeis especiais apoiadas em inventário geral.”",
    ),
    (
        "NFSP, Resultado Primário/Nominal e Critérios Acima vs. Abaixo da Linha",
        ["deficit primario", "superavit primario", "resultado primario", "resultado nominal", "nfsp", "necessidade de financiamento"],
        "O resultado nominal equivale à Necessidade de Financiamento do Setor Público (NFSP); excluídos os juros nominais sobre a dívida líquida, obtém-se o resultado primário. O Tesouro (STN) apura 'acima da linha' (fluxos de receitas menos despesas) e o BCB apura 'abaixo da linha' (variação do estoque da dívida líquida — resultado oficial).",
        "“Enquanto o critério acima da linha evidencia a execução orçamentária de receitas e despesas primárias, a apuração abaixo da linha pelo Banco Central do Brasil mensura oficialmente a variação patrimonial da dívida líquida.”",
    ),
    (
        "Dívida Líquida do Setor Público (DLSP) vs. DBGG",
        ["divida liquida", "dlsp", "divida bruta", "dbgg", "divida publica"],
        "A Dívida Bruta do Governo Geral (DBGG) abrange as obrigações do governo federal, INSS, estados e municípios sem deduzir ativos; já a Dívida Líquida do Setor Público (DLSP) consolida setor público não financeiro e BCB deduzindo ativos financeiros (como reservas internacionais), sendo sensível ao câmbio.",
        "“Em razão da elevada indexação do estoque mobiliário à taxa Selic, aumentos na taxa básica impactam diretamente os juros nominais apropriados e pressionam tanto a DBGG quanto a DLSP em proporção do PIB.”",
    ),
    (
        "Regime Fiscal Sustentável (LC nº 200/2023) e DRU",
        ["arcabouco fiscal", "ajuste fiscal", "dru", "receitas fiscais", "setor extrativo"],
        "Na LC nº 200/2023, o crescimento real da despesa primária limita-se a 70% da variação real da receita primária líquida (50% em caso de descumprimento da meta), respeitados o piso de 0,6% a.a. e o teto de 2,5% a.a., conferindo caráter anticíclico à regra.",
        "“Embora a combinação de limites reais de despesa (0,6% a 2,5% ao ano) confira anticiclicidade ao Regime Fiscal Sustentável, o apoio em receitas cíclicas não mitiga a expansão estrutural dos gastos obrigatórios.”",
    ),
    (
        "Comitê de Basileia (BIS), G-SIBs e Criptoativos",
        ["basel committee", "bis", "cryptoasset", "systemically important", "ativos virtuais", "cbdc"],
        "O Comitê de Basileia (BIS) edita os referenciais prudenciais globais recepcionados pelo CMN/BCB, incluindo colchões de capital para bancos sistemicamente importantes (G-SIBs/D-SIBs) e ponderadores conservadores para exposições a criptoativos.",
        "“Em consonância com os padrões do Comitê de Basileia, o tratamento prudencial das exposições a ativos virtuais exige requerimentos rigorosos de capital para resguardar a solvência bancária.”",
    ),
    (
        "Indicadores do IBGE (PIB, Indústria e PNAD) e Lei de Okun",
        ["producao industrial", "pnad", "desocupacao", "subutilizacao", "ipp", "consumo aparente"],
        "As divulgações do IBGE e do IPEA medem a absorção interna e o mercado de trabalho. Pela Lei de Okun e pela Curva de Phillips, o desaquecimento do PIB acima ou abaixo do potencial altera o desemprego e condiciona a inflação de serviços.",
        "“À luz da Lei de Okun e da Curva de Phillips, a persistência de baixa taxa de desocupação na PNAD Contínua sustenta a massa salarial real e retarda a desinflação dos serviços subjacentes.”",
    ),
    (
        "Regime de Metas Contínuas, Autonomia (LC 179) e Regra de Taylor",
        ["meta de inflacao", "teto da meta", "desancoragem", "expectativas de inflacao", "focus", "rpm", "copom", "selic"],
        "Sob a LC nº 179/2021 (mandatos fixos não coincidentes) e o Decreto nº 12.079/2024 (meta contínua em janelas móveis de 12 meses), o Copom calibra a Selic segundo desvios das expectativas de inflação frente à meta e do hiato do produto (Regra de Taylor).",
        "“A autonomia operacional conferida pela Lei Complementar nº 179/2021 reduz o viés inflacionário e reforça a ancoragem das expectativas, permitindo menor taxa de juros estrutural no longo prazo.”",
    ),
    (
        "Operações de Mercado Aberto, Compulsório e Redesconto (LRF art. 34)",
        ["mercado aberto", "compromissadas", "compulsorio", "redesconto"],
        "A LRF (LC nº 101/2000, art. 34) vedou ao BCB emitir títulos próprios; por isso, o BCB conduz operações compromissadas no mercado secundário usando títulos do Tesouro Nacional em carteira para alinhar a Selic efetiva à Selic meta.",
        "“Vedada a emissão de títulos próprios pela Lei de Responsabilidade Fiscal, o Banco Central executa operações compromissadas no mercado secundário com títulos do Tesouro para calibrar a liquidez bancária.”",
    ),
    (
        "Valor em Risco (VaR de 252 dias úteis) e Expected Shortfall (ES)",
        ["valor em risco", "expected shortfall", "var", "risco de mercado"],
        "No padrão brasileiro de 252 dias úteis, o VaR histórico a 99% de confiança corresponde à 2ª pior perda da janela (1 − 2/252 = 0,99). Já o Expected Shortfall (ES) mede a perda média além do VaR, atendendo à propriedade de subaditividade.",
        "“Por satisfazer a propriedade de subaditividade e capturar o risco de cauda pesada, o Expected Shortfall complementa o Valor em Risco (VaR) na mensuração prudencial do risco de mercado.”",
    ),
    (
        "Política Monetária Global (Fed), Mundell-Fleming e Câmbio",
        ["federal reserve", "fomc", "federal funds", "saldo comercial", "balanca comercial", "dolar", "cambio", "balanco de pagamentos"],
        "No modelo Mundell-Fleming com mobilidade de capitais e câmbio flutuante, choques nos juros externos (Fed) ou no prêmio de risco deslocam fluxos na Conta Financeira pela paridade descoberta de juros, alterando o câmbio e o repasse (pass-through) ao IPCA.",
        "“Sob câmbio flutuante e livre mobilidade de capitais, o diferencial de juros ajustado pelo risco governa os fluxos financeiros de curto prazo, podendo depreciar a moeda mesmo na presença de superávit comercial.”",
    ),
    (
        "SPB, Instituições de Pagamento, Open Finance e Cosif",
        ["sistema de pagamentos", "spb", "pix", "open finance", "drex", "instituicao de pagamento", "sociedade de credito", "cosif"],
        "O SPB (Lei nº 10.214/2001) e os arranjos/IPs (Lei nº 12.865/2013) operam sob supervisão proporcional e observância obrigatória do Cosif (Res. CMN nº 4.858/2020 e Res. BCB nº 92/2021 e nº 120/2021), assegurando verificabilidade contábil e mitigação de risco operacional.",
        "“A observância uniforme do elenco de contas do Cosif e das regras de liquidação do Sistema de Pagamentos Brasileiro (SPB) constitui requisito indispensável à supervisão baseada em risco.”",
    ),
]


CENARIOS_DISCURSIVOS = [
    # 1) FINANÇAS PÚBLICAS, NFSP, DLSP/DBGG E MULTIPLICADOR IS-LM
    {
        "nome": "Finanças Públicas, NFSP (Acima/Abaixo da Linha), Dívida e Interação com o BCB",
        "formato_prova": "Questão Discursiva Fechada — Estrutura Formal Simplificada (25 a 30 linhas)",
        "estrutura_recomendada": "Estrutura Formal Simplificada (Questão Fechada com Tópicos): dispense introdução e conclusão autônomas; responda diretamente a um quesito por parágrafo, na ordem exata dada pela banca, sem numerar/letrar os parágrafos, e inicie o último parágrafo com conectivo conclusivo ('Por fim, ...').",
        "faixa_linhas": (25, 30),
        "gatilhos": [
            "divida liquida",
            "dlsp",
            "divida bruta",
            "dbgg",
            "nfsp",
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
        "piramide": {
            "assunto": "Finanças Públicas e Sustentabilidade do Endividamento",
            "tema": "Determinantes da relação dívida/PIB, critérios de apuração fiscal e reflexos sobre a política monetária",
            "ideia_guia": "Pressuposto orientador: Em contexto de juro real superior ao crescimento do produto (r > g) e alta indexação à Selic, a estabilização da razão dívida/PIB depende de resultados primários estruturais recorrentes, cuja ausência pressiona a curva de juros e restringe os graus de liberdade do Banco Central.",
        },
        "aberturas": {
            "conceitual": "A sustentabilidade intertemporal das contas públicas brasileiras é aferida pela trajetória da Dívida Bruta do Governo Geral (DBGG) e da Dívida Líquida do Setor Público (DLSP), indicadores calculados pelo Banco Central do Brasil que refletem tanto o esforço primário quanto o custo de carregamento do passivo soberano.",
            "parafraseada": "Trata-se de análise acerca dos condicionantes recentes do endividamento público no Brasil, em cenário marcado por déficits primários, dependência de receitas extraordinárias e debate sobre a suficiência das regras do Regime Fiscal Sustentável para estabilizar a relação dívida/PIB.",
        },
        "foco_banca": "Combina exatamente o padrão cobrado nos temas fiscais da Área 2 (RAF/IFI e IS-LM) com o estilo FGV/STN: exige diferenciar resultado nominal e primário (acima e abaixo da linha), distinguir DLSP de DBGG e explicitar o efeito crowding-out / prêmio de risco sobre a Selic.",
        "base_normativa": "CF/1988 (arts. 165–169), Lei de Responsabilidade Fiscal (LC nº 101/2000), Regime Fiscal Sustentável (LC nº 200/2023), Lei nº 14.185/2021 (depósitos voluntários no BCB) e Equação Δb = (r − g)·b − s.",
        "arcabouco": [
            "NFSP (Resultado Nominal vs. Primário) e apuração Acima da Linha (fluxos — STN) vs. Abaixo da Linha (variação da dívida líquida — BCB, oficial)",
            "DBGG (bruta; governo federal, INSS e subnacionais) vs. DLSP (líquida de ativos/reservas internacionais; inclui BCB e estatais) e equação Δb = (r − g)·b − s",
            "Regime Fiscal Sustentável (LC nº 200/2023: despesa primária cresce até 70% da variação real da receita primária líquida, ou 50% se a meta for descumprida, dentro da banda real de 0,6% a 2,5% a.a.) frente a receitas cíclicas/DRU",
            "Interação fiscal-monetária: deslocamento da IS, efeito crowding-out, prêmio na ETTJ, elevação do juro neutro e risco de dominância fiscal",
        ],
        "questao_enunciado": "Considerando a evolução recente do endividamento público brasileiro e os mecanismos institucionais de apuração e controle fiscal, redija um texto dissertativo contínuo (25 a 30 linhas, sem numerar parágrafos) abordando, necessariamente:",
        "quesitos": [
            "a) a distinção técnica entre resultado nominal e primário (pelos critérios acima e abaixo da linha), bem como entre DLSP e DBGG e os determinantes da razão dívida/PIB;",
            "b) o funcionamento dos limites de despesa do Regime Fiscal Sustentável (LC nº 200/2023) e as limitações de apoiar o ajuste em receitas cíclicas ou desvinculações orçamentárias;",
            "c) os canais pelos quais a expansão fiscal persistente pressiona a curva de juros, gera efeito 'crowding-out' e condiciona a política monetária do Banco Central.",
        ],
        "esqueleto": [
            "1º Parágrafo (7–9 linhas • Tópico A): Sem escrever 'a)', inicie com 'Em relação à apuração das contas públicas, ...'. Diferencie resultado nominal (NFSP) de primário, contraste acima da linha (STN) com abaixo da linha (BCB), distinga DBGG de DLSP e explicite Δb = (r − g)·b − s.",
            "2º Parágrafo (8–10 linhas • Tópico B): Conecte com 'Quanto às regras de contenção fiscal, ...'. Explique a regra da LC nº 200/2023 (70% da variação da receita, piso 0,6% e teto 2,5%) e mostre que receitas extrativas/cíclicas ou DRU não freiam despesas obrigatórias.",
            "3º Parágrafo (8–10 linhas • Tópico C + Fechamento): Abra obrigatoriamente com 'Por fim, no que concerne à interação com a política monetária, ...'. Mostre a expansão da demanda (IS), o efeito crowding-out, a inclinação da ETTJ, a alta da taxa neutra e a necessidade de Selic contracionista.",
        ],
        "proposta_solucao": [
            "Em relação à mensuração do desempenho fiscal, a Lei Complementar nº 101/2000 (Lei de Responsabilidade Fiscal – LRF) exige a apuração dos resultados nominal e primário. O resultado nominal corresponde à Necessidade de Financiamento do Setor Público (NFSP), ao passo que o resultado primário exclui os encargos de juros líquidos para evidenciar o esforço fiscal corrente, podendo ambos ser medidos acima da linha, pelo confronto de receitas e despesas na Secretaria do Tesouro Nacional (STN), ou abaixo da linha, pela variação oficial da dívida líquida apurada pelo Banco Central do Brasil (BCB). No plano dos estoques, enquanto a Dívida Bruta do Governo Geral (DBGG) soma os passivos sem abater ativos, a Dívida Líquida do Setor Público (DLSP) deduz haveres financeiros como as reservas internacionais; em ambos os indicadores, quando o juro real supera o crescimento do produto, a estabilização da razão dívida/PIB exige superávits primários consistentes.",
            "Quanto aos instrumentos de ajuste, o Regime Fiscal Sustentável, instituído pela Lei Complementar nº 200/2023, vinculou o crescimento real da despesa primária a 70% da variação real da receita primária líquida, dentro de uma banda anticíclica entre 0,6% e 2,5% ao ano, reduzindo-se a proporção para 50% caso a meta primária seja descumprida. Contudo, a dependência de receitas cíclicas, como royalties do setor extrativo, ou de mecanismos de flexibilização alocativa, como a Desvinculação de Receitas da União (DRU), apresenta eficácia limitada no médio prazo. Isso ocorre porque ingressos voláteis ou extraordinários não contêm a expansão estrutural das despesas obrigatórias, mantendo vulnerável o resultado primário estrutural em fases de desaceleração econômica.",
            "Por fim, no que concerne aos reflexos sobre a atuação da autoridade monetária, déficits primários recorrentes expandem a demanda agregada — deslocando a curva IS — e elevam a percepção de risco soberano, o que inclina positivamente a estrutura a termo da taxa de juros e provoca efeito deslocamento ('crowding-out') sobre o investimento privado. Paralelamente, a incerteza fiscal eleva a taxa de juros neutra, pressiona a taxa de câmbio e contamina as expectativas de inflação monitoradas pelo BCB. Dessarte, na ausência de consolidação fiscal crível, impõe-se ao Comitê de Política Monetária (Copom) manter a taxa Selic em patamar contracionista por período mais prolongado, o que retroalimenta o custo de carregamento da própria dívida pública.",
        ],
    },
    # 2) POLÍTICA MONETÁRIA, COPOM, LC 179 E OPERAÇÕES DE MERCADO ABERTO
    {
        "nome": "Política Monetária, Regime de Metas Contínuas, LC nº 179/2021 e Mercado Aberto",
        "formato_prova": "Questão Discursiva Técnica — Estrutura Formal Simplificada (25 a 30 linhas)",
        "estrutura_recomendada": "Estrutura Formal Simplificada (ou Clássica enxuta): dedique um parágrafo autônomo a cada aspecto exigido pelo comando, empregando os 4 movimentos internos do parágrafo (tópico frasal -> fundamentação legal/econômica -> aplicação -> síntese parcial) e iniciando o último parágrafo com conectivo conclusivo.",
        "faixa_linhas": (25, 30),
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
            "mercado aberto",
            "compromissadas",
            "compulsorio",
            "redesconto",
            "producao industrial",
            "pnad",
            "desocupacao",
            "consumo aparente",
        ],
        "piramide": {
            "assunto": "Condução e Execução da Política Monetária no Brasil",
            "tema": "Autonomia operacional do BCB, canais de transmissão da Selic e instrumentos de gestão da liquidez no regime de metas contínuas",
            "ideia_guia": "Pressuposto orientador: A convergência da inflação à meta contínua com menor custo em termos de produto e emprego depende da credibilidade assegurada pela autonomia operacional do BCB, da atuação coordenada dos canais de transmissão da Selic e da calibragem diária da liquidez via operações compromissadas.",
        },
        "aberturas": {
            "conceitual": "No regime brasileiro de metas para a inflação, disciplinado pelo Decreto nº 3.088/1999 e atualizado para a sistemática de meta contínua pelo Decreto nº 12.079/2024, compete ao Banco Central do Brasil (BCB), dotado de autonomia operacional pela Lei Complementar nº 179/2021, assegurar a estabilidade do poder de compra da moeda como objetivo fundamental.",
            "parafraseada": "O cenário macroeconômico recente evidencia o desafio da autoridade monetária brasileira em calibrar a taxa básica de juros diante de choques externos, dinamismo heterogêneo entre indústria e mercado de trabalho e necessidade de manter ancoradas as expectativas de inflação.",
        },
        "foco_banca": "Reúne os temas centrais de Economia Monetária da Área 2: autonomia e prestação de contas na LC 179/2021 (Lei de Okun + Curva de Phillips), Regra de Taylor, os 5 canais de transmissão da Selic e a operacionalização da Selic efetiva via mercado aberto (vedação do art. 34 da LRF).",
        "base_normativa": "LC nº 179/2021 (autonomia e mandatos do BCB), Lei nº 4.595/1964 (art. 10 — compulsório, redesconto e mercado aberto), LRF (LC nº 101/2000, art. 34 — vedação de emissão de títulos pelo BCB) e Decreto nº 12.079/2024 (meta contínua).",
        "arcabouco": [
            "LC nº 179/2021: mandatos fixos não coincidentes, prestação de contas semestral no Senado (RPM e REF) e trade-off de curto prazo (Curva de Phillips e Lei de Okun)",
            "Regra de Taylor e os 5 canais de transmissão: juros de mercado, crédito (efeito do crédito direcionado), câmbio, preços de ativos (riqueza) e expectativas (Focus)",
            "Instrumentos clássicos: recolhimentos compulsórios, redesconto/assistência de liquidez (intradia e overnight) e operações de mercado aberto (compromissadas)",
            "Restrição da LRF (art. 34): proibição de o BCB emitir títulos próprios, operando no mercado secundário com títulos emitidos pelo Tesouro Nacional",
        ],
        "questao_enunciado": "Tendo como referência o arcabouço institucional e operacional da política monetária brasileira, redija texto dissertativo contínuo (25 a 30 linhas, sem numerar parágrafos) abordando, necessariamente:",
        "quesitos": [
            "a) os efeitos econômicos da autonomia operacional do Banco Central (LC nº 179/2021) sobre a credibilidade, as expectativas e o eventual conflito de curto prazo entre estabilidade de preços e pleno emprego;",
            "b) os canais de transmissão pelos quais a meta da taxa Selic fixada pelo Copom afeta a demanda agregada e os preços, explicando por que a desancoragem de expectativas eleva o custo desinflacionário;",
            "c) a diferença operacional entre recolhimento compulsório, redesconto e operações de mercado aberto, esclarecendo por que o BCB utiliza títulos do Tesouro Nacional nas operações compromissadas.",
        ],
        "esqueleto": [
            "1º Parágrafo (8–9 linhas • Tópico A): Inicie tratando da LC nº 179/2021 (mandatos escalonados e arguição no Senado com RPM e REF). Mostre o ganho de credibilidade e explique, via Lei de Okun e Curva de Phillips, o conflito de curto prazo entre desinflação e emprego.",
            "2º Parágrafo (8–10 linhas • Tópico B): Conecte com 'No que tange à transmissão das decisões do Copom, ...'. Apresente os cinco canais (juros, crédito, câmbio, riqueza e expectativas) e aplique a Regra de Taylor para mostrar como expectativas desancoradas exigem juros maiores.",
            "3º Parágrafo (8–10 linhas • Tópico C + Fechamento): Inicie com 'Por fim, na execução diária da política monetária, ...'. Distinga compulsório, redesconto e mercado aberto, explicando que o art. 34 da LRF veda títulos próprios do BCB, razão pela qual ele negocia títulos do Tesouro no mercado secundário para alinhar a Selic efetiva à meta.",
        ],
        "proposta_solucao": [
            "A Lei Complementar nº 179/2021 consolidou a autonomia operacional do Banco Central do Brasil (BCB) ao instituir mandatos fixos para seu Presidente e seus Diretores, não coincidentes com o ciclo eleitoral, aliada à prestação de contas semestral perante o Senado Federal mediante apresentação dos relatórios de política monetária e de estabilidade financeira. Sob a ótica econômica, o insulamento técnico reduz o viés inflacionário, fortalece a credibilidade da meta contínua e comprime o juro estrutural. Embora a norma também preveja o fomento ao pleno emprego, há conflito de curto prazo frente a choques inflacionários: conforme a Lei de Okun e a Curva de Phillips, a elevação dos juros retrai o produto e pressiona temporariamente a desocupação para assegurar o objetivo primordial de estabilidade de preços.",
            "No que tange à transmissão das decisões do Comitê de Política Monetária (Copom), a alteração da meta para a taxa Selic propaga-se à economia real e ao Índice Nacional de Preços ao Consumidor Amplo (IPCA) por cinco canais principais: taxas de juros de mercado, crédito, câmbio, preços de ativos e expectativas. Em consonância com a Regra de Taylor, quando as projeções captadas na pesquisa Focus afastam-se da meta oficial, instala-se um processo de inércia secundária em preços e salários, especialmente no setor de serviços. Essa desancoragem amplia a taxa de sacrifício e obriga a autoridade monetária a manter a Selic acima da taxa neutra por período mais extenso.",
            "Por fim, na execução operacional da política monetária, o BCB dispõe dos recolhimentos compulsórios (parcelas de depósitos esterilizadas nas reservas bancárias), do redesconto (assistência de liquidez, inclusive intradia para fluidez de pagamentos) e das operações de mercado aberto, seu instrumento cotidiano mais ágil. Como o art. 34 da Lei Complementar nº 101/2000 (Lei de Responsabilidade Fiscal) vedou ao BCB emitir títulos próprios da dívida pública, a autarquia atua exclusivamente no mercado secundário comprando e vendendo, sobretudo via operações compromissadas, títulos de emissão do Tesouro Nacional mantidos em carteira. Dessarte, o gerenciamento diário da liquidez bancária mantém a taxa Selic efetiva alinhada à meta fixada pelo Copom.",
        ],
    },
    # 3) REGULAÇÃO PRUDENCIAL, COSIF, RESOLUÇÃO BANCÁRIA, RISCO DE MERCADO (VaR/ES) E BASILEIA/BIS
    {
        "nome": "Supervisão Prudencial, Regimes de Resolução, Conformidade no Cosif e Gestão de Riscos",
        "formato_prova": "Estudo de Caso Técnico — Na condição de Auditor do BCB (25 a 30 linhas)",
        "estrutura_recomendada": "Estrutura Formal do Estudo de Caso: abra com 1 parágrafo curto de Introdução Conceitual (ou Parafraseada) enunciando a ideia-guia de verificabilidade e estabilidade sistêmica; desenvolva 1 parágrafo para cada quesito na ordem estrita do comando (sem numerar alíneas) e encerre retomando a ideia-guia.",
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
            "basel committee",
            "cryptoasset",
            "ativos virtuais",
            "estabilidade financeira",
            "conglomerado prudencial",
            "comef",
            "ref",
            "cosif",
            "auditoria",
            "valor em risco",
            "expected shortfall",
        ],
        "piramide": {
            "assunto": "Supervisão do Sistema Financeiro Nacional, Contabilidade Regulatória (Cosif) e Riscos",
            "tema": "Atuação prudencial, fidedignidade da escrituração no Cosif e saída ordenada de instituições supervisionadas",
            "ideia_guia": "Ideia-guia: A contabilidade padronizada pelo Cosif e as métricas prudenciais de capital e risco constituem insumos diretos da supervisão do Banco Central; quando a solvência ou a verificabilidade dos registros se rompe, impõe-se a atuação tempestiva do supervisor para preservar a estabilidade do SFN.",
        },
        "aberturas": {
            "conceitual": "A regulação e a supervisão exercidas pelo Banco Central do Brasil (BCB), amparadas na Lei nº 4.595/1964 e nas diretrizes do Conselho Monetário Nacional (CMN), visam assegurar a solidez, a liquidez e a higidez das instituições autorizadas. Nesse sistema, a observância do Padrão Contábil das Instituições Reguladas (Cosif) é condição essencial de verificabilidade prudencial.",
            "parafraseada": "Trata-se de situação submetida à supervisão do Banco Central do Brasil envolvendo instituição integrante de conglomerado prudencial que apresenta fragilidades patrimoniais, falhas de escrituração e conciliação contábil e exposição inadequada a riscos financeiros e operacionais.",
        },
        "foco_banca": "Espelha fielmente os Estudos de Caso da Aula 5 (Cosif + Regulação + VaR/Basileia): cobra a ponte entre supervisão proporcional (S1–S5), regras objetivas do Cosif (elenco, conciliação, diretor no Unicad e demonstrações especiais na liquidação), métricas de risco (Basileia III / VaR / ES) e regimes da Lei 6.024/1974.",
        "base_normativa": "Lei nº 4.595/1964, Lei nº 6.024/1974 (Intervenção e Liquidação Extrajudicial), DL nº 2.321/1987 (RAET), Lei nº 10.214/2001 (SPB), Lei nº 12.865/2013 (IPs), Res. CMN nº 4.858/2020 e nº 4.924/2021 e Res. BCB nº 92/2021 e nº 120/2021 (Cosif), Res. CMN nº 4.966/2021 e Basileia III (BIS).",
        "arcabouco": [
            "Cosif: obrigatoriedade e uniformidade do elenco (vedação de criar/alterar rubricas vs. subtítulos internos conversíveis), escrituração até o dia 10, conciliação arquivada por >= 1 ano e diretor registrado no Unicad em até 10 dias",
            "Supervisão proporcional (S1 a S5 — Res. CMN nº 4.553/2017), Basileia III / Comef (capital, LCR, NSFR, criptoativos) e métricas de risco (VaR de 252 dias úteis e Expected Shortfall)",
            "Regimes de resolução: RAET (DL nº 2.321/1987), Intervenção e Liquidação Extrajudicial (Lei nº 6.024/1974), com levantamento de demonstrações financeiras especiais de abertura baseadas em inventário geral",
            "Segurança operacional nas infraestruturas do SPB (Lei nº 10.214/2001), Instituições de Pagamento e Open Finance",
        ],
        "questao_enunciado": "Na condição de Auditor do Banco Central do Brasil diante de inspeção em entidade supervisionada que revelou inconsistências de escrituração e conciliação no Cosif, insuficiência de controles de risco e comprometimento patrimonial, redija texto dissertativo contínuo (25 a 30 linhas, sem numerar parágrafos) abordando, necessariamente:",
        "quesitos": [
            "a) a função supervisora do Cosif, as regras de uniformidade do elenco de contas, conciliação e tempestividade da escrituração, bem como a responsabilidade do diretor designado;",
            "b) o papel preventivo das exigências prudenciais de Basileia III e das métricas quantitativas de risco (Valor em Risco — VaR e 'Expected Shortfall') na preservação da solvência e da liquidez;",
            "c) os pressupostos da decretação de liquidação extrajudicial pelo BCB (Lei nº 6.024/1974) e seus reflexos imediatos sobre a elaboração de demonstrações contábeis especiais e a proteção do SFN.",
        ],
        "esqueleto": [
            "1º Parágrafo (4–5 linhas • Introdução Conceitual + Ideia-guia): Apresente a informação contábil e o controle de riscos como insumos da supervisão do BCB, enunciando que a perda de verificabilidade e de solvência exige resposta regulatória tempestiva.",
            "2º Parágrafo (7–8 linhas • Tópico A): Inicie com 'Em primeiro lugar, o Cosif...'. Destaque a vedação de criar rubricas (admitidos apenas desdobramentos internos conversíveis), o prazo de escrituração até o dia 10 (atraso >15 dias sujeito a penalidades), o dever de conciliar e a responsabilidade indelegável do diretor registrado no Unicad.",
            "3º Parágrafo (7–8 linhas • Tópico B): Conecte com 'Paralelamente, no plano preventivo, ...'. Articule colchões de capital/liquidez de Basileia III (monitorados pelo Comef) e a mensuração de riscos via VaR (252 dias úteis) complementado pelo Expected Shortfall para capturar perdas de cauda.",
            "4º Parágrafo (7–8 linhas • Tópico C + Fechamento): Feche com 'Por fim, configurado o comprometimento econômico-financeiro ou graves violações normativas, ...'. Explique a liquidação extrajudicial (Lei nº 6.024/1974), o dever do liquidante de erguer demonstrações especiais de abertura por inventário geral e a contenção do risco sistêmico.",
        ],
        "proposta_solucao": [
            "A informação contábil fidedigna e o gerenciamento tempestivo de riscos constituem insumos indispensáveis à supervisão exercida pelo Banco Central do Brasil (BCB). Por essa razão, a regulamentação articula deveres estritos de escrituração, colchões prudenciais e regimes especiais de resolução, de modo que a quebra da verificabilidade contábil ou da solvência acione salvaguardas em defesa da estabilidade do Sistema Financeiro Nacional (SFN).",
            "Em primeiro lugar, o Padrão Contábil das Instituições Reguladas (Cosif), disciplinado pelas Resoluções CMN nº 4.858/2020 e nº 4.924/2021 e pela Resolução BCB nº 92/2021, veda alterar elementos caracterizadores das rubricas oficiais, admitindo apenas desdobramentos internos conversíveis ao nível mais analítico do elenco. A escrituração deve apoiar-se em comprovantes hábeis e concluir-se até o dia 10 do mês subsequente, sujeitando-se a penalidades o atraso superior a quinze dias após o encerramento mensal, bem como a falta de conciliação atualizada com os controles analíticos. Tais deveres recaem sobre diretor tecnicamente qualificado e registrado no Unicad em até dez dias da nomeação, cuja responsabilidade não é afastada pela eventual terceirização operacional.",
            "Paralelamente, no âmbito preventivo, as diretrizes de Basileia III e a atuação do Comitê de Estabilidade Financeira (Comef) exigem capital e liquidez proporcionais ao porte e à relevância sistêmica da instituição, inclusive diante de inovações no Sistema de Pagamentos Brasileiro (SPB) e exposições a ativos virtuais. Na mensuração quantitativa do risco de mercado, o Valor em Risco (VaR) histórico — apurado no Brasil em janela de 252 dias úteis — deve ser complementado pelo 'Expected Shortfall', métrica subaditiva que estima a perda média nos eventos extremos além do VaR.",
            "Por fim, quando as barreiras preventivas não impedem a insolvência ou graves violações legais, a Lei nº 6.024/1974 autoriza ao BCB decretar a liquidação extrajudicial para promover a retirada ordenada da entidade e estancar o contágio. Nessa hipótese, cessa a continuidade operacional normal e incumbe ao liquidante elaborar demonstrações financeiras especiais de abertura fundamentadas em inventário geral de bens, direitos e obrigações, preservando a paridade entre credores e a confiança pública no SFN.",
        ],
    },
    # 4) ECONOMIA INTERNACIONAL, MUNDELL-FLEMING, FED E CÂMBIO
    {
        "nome": "Economia Internacional, Modelo Mundell-Fleming, Política do Fed e Câmbio",
        "formato_prova": "Questão Discursiva Técnica — Estrutura Formal Clássica/Simplificada (25 a 30 linhas)",
        "estrutura_recomendada": "Estrutura Formal Simplificada (ou Clássica com Introdução Conceitual breve): responda em parágrafos encadeados a cada quesito, explicitando a condição de paridade descoberta de juros e os deslocamentos das curvas IS e LM na economia aberta.",
        "faixa_linhas": (25, 30),
        "gatilhos": [
            "balanca comercial",
            "saldo comercial",
            "cambio",
            "dolar",
            "balanco de pagamentos",
            "reservas internacionais",
            "mundell-fleming",
            "ancora cambial",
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
        "piramide": {
            "assunto": "Macroeconomia Aberta, Regime Cambial e Choques Externos",
            "tema": "Relação entre fluxos comerciais e financeiros, paridade de juros e eficácia da política monetária sob câmbio flutuante",
            "ideia_guia": "Pressuposto orientador: No modelo Mundell-Fleming com livre mobilidade de capitais, a adoção do câmbio flutuante preserva a autonomia e a eficácia da política monetária, mas expõe a taxa de câmbio a choques de juros externos e de prêmio de risco soberano, exigindo ancoragem doméstica.",
        },
        "aberturas": {
            "conceitual": "A inserção externa de uma economia emergente sob livre mobilidade de capitais e regime de câmbio flutuante — pilar do tripé macroeconômico brasileiro atualizado pela Lei nº 14.286/2021 — é compreendida teoricamente pelo modelo Mundell-Fleming e pela condição de paridade descoberta da taxa de juros.",
            "parafraseada": "Observa-se na conjuntura recente a coexistência de saldos comerciais superavitários com episódios de acentuada depreciação da moeda nacional, impulsionados por reprecificação dos juros norte-americanos, tensões geopolíticas e elevação do prêmio de risco doméstico.",
        },
        "foco_banca": "Alinha o Tema AD3Y da Aula 5 (IS-LM aberto / Mundell-Fleming / âncora cambial vs. câmbio flutuante e equação da paridade de juros) com os comunicados atuais do Federal Reserve (FOMC) e da balança comercial.",
        "base_normativa": "Lei nº 14.286/2021 (Marco Legal do Câmbio), Manual de Balanço de Pagamentos (BPM6), Modelo Mundell-Fleming e Paridade Descoberta de Juros: i = i* + (Eᵉ − E)/E + prêmio de risco.",
        "arcabouco": [
            "Paridade Descoberta de Juros: i = i* + (Eᵉ − E)/E + risco-país e predominância da Conta Financeira no curto prazo sobre o saldo comercial",
            "Trilema Macroeconômico (Impossibilidade de combinar câmbio fixo/âncora cambial, livre mobilidade de capitais e política monetária autônoma)",
            "Modelo Mundell-Fleming sob câmbio flutuante: como o canal cambial potencializa a transmissão da política monetária sobre IS e preços",
            "Repasse cambial (pass-through) ao IPCA e atuação do BCB em disfuncionalidades de liquidez (swaps cambiais e reservas internacionais)",
        ],
        "questao_enunciado": "Com base no modelo IS-LM para uma pequena economia aberta com mobilidade de capitais (Mundell-Fleming) e na estrutura do Balanço de Pagamentos, redija texto dissertativo contínuo (25 a 30 linhas, sem numerar parágrafos) abordando, necessariamente:",
        "quesitos": [
            "a) por que um país pode registrar forte superávit na balança comercial e, simultaneamente, sofrer depreciação cambial diante de aperto monetário pelo Federal Reserve ou aumento do risco doméstico;",
            "b) a inconsistência teórica de perseguir simultaneamente âncora cambial e política monetária autônoma, contrastando-a com o papel do câmbio na transmissão monetária sob câmbio flutuante;",
            "c) os efeitos do repasse cambial ('pass-through') sobre a inflação e os limites da atuação cambial do Banco Central no regime flutuante.",
        ],
        "esqueleto": [
            "1º Parágrafo (8–9 linhas • Tópico A): Inicie explicando a estrutura do Balanço de Pagamentos (Transações Correntes vs. Conta Financeira) e aplique a paridade descoberta de juros i = i* + (Eᵉ − E)/E + risco, mostrando que saídas financeiras superam o fluxo comercial no curto prazo.",
            "2º Parágrafo (8–10 linhas • Tópico B): Conecte com 'À luz do modelo Mundell-Fleming, ...'. Demonstre que sob câmbio fixo a política monetária é passiva (perda de reservas retrai a LM), ao passo que sob câmbio flutuante a política monetária é plenamente eficaz via canal cambial.",
            "3º Parágrafo (8–9 linhas • Tópico C + Fechamento): Conclua com 'Por fim, quanto aos reflexos domésticos, ...'. Explique o pass-through sobre comercializáveis e expectativas e delimite o uso de swaps/leilões de linha pelo BCB apenas para prover liquidez e suavizar disfuncionalidades.",
        ],
        "proposta_solucao": [
            "Em relação à formação da taxa de câmbio no curto prazo, o equilíbrio do Balanço de Pagamentos resulta da interação entre a conta de Transações Correntes — na qual se insere a balança comercial — e a Conta Financeira, regida pela condição de paridade descoberta de juros acrescida do prêmio de risco soberano. Quando o Federal Reserve mantém juros elevados nos Estados Unidos ou quando incertezas fiscais ampliam o risco-país, reduz-se a atratividade líquida dos ativos domésticos, induzindo saídas expressivas de capitais. Como o volume diário dos fluxos financeiros supera largamente o das transações comerciais, a moeda nacional deprecia-se mesmo na vigência de superávits comerciais robustos.",
            "À luz do modelo Mundell-Fleming sob livre mobilidade de capitais, verifica-se o trilema macroeconômico: sob câmbio fixo (âncora cambial), uma expansão monetária que desloque a curva LM e reduza os juros provoca fuga de capitais e perda de reservas internacionais, forçando a retração endógena da base monetária e tornando inoperante a política monetária. Em contrapartida, no regime de câmbio flutuante, a autoridade monetária preserva autonomia plena, e a taxa de câmbio atua como potente canal de transmissão: elevações da Selic atraem capitais e apreciam a moeda, contendo exportações líquidas (curva IS) e barateando bens comercializáveis.",
            "Por fim, quanto aos reflexos domésticos de choques externos e geopolíticos, depreciações cambiais persistentes elevam o preço em reais de insumos importados e commodities, gerando repasse cambial ('pass-through') ao Índice Nacional de Preços ao Consumidor Amplo (IPCA) e risco de efeitos secundários nas expectativas. Nesse contexto, sob o marco da Lei nº 14.286/2021, o Banco Central do Brasil não persegue meta para a cotação cambial, utilizando as reservas internacionais e instrumentos como swaps cambiais estritamente para prover liquidez e corrigir disfuncionalidades de mercado, cabendo à taxa Selic neutralizar eventuais contaminações inflacionárias.",
        ],
    },
    # 5) MICROECONOMIA, FALHAS DE MERCADO, BENS PÚBLICOS E CONCORRÊNCIA BANCÁRIA
    {
        "nome": "Microeconomia Aplicada: Falhas de Mercado, Bens Públicos e Poder de Mercado",
        "formato_prova": "Questão Discursiva Conceitual — Estrutura Formal Simplificada (25 a 30 linhas)",
        "estrutura_recomendada": "Estrutura Formal Simplificada: apresente conceitos precisos logo no tópico frasal de cada parágrafo, distinguindo rigorosamente os pares conceituais (não rivalidade vs. não exclusividade; concorrência perfeita vs. markup de monopólio) e exemplificando no setor público/financeiro.",
        "faixa_linhas": (25, 30),
        "gatilhos": [
            "falhas de mercado",
            "bem publico",
            "bens publicos",
            "externalidades",
            "assimetria de informacao",
            "monopolio",
            "markup",
            "concentracao bancaria",
            "spread bancario",
        ],
        "piramide": {
            "assunto": "Teoria Microeconômica e Economia da Regulação",
            "tema": "Quebra das hipóteses competitivas, provisão de bens públicos e poder de mercado",
            "ideia_guia": "Pressuposto orientador: A violação das hipóteses de concorrência perfeita — seja por não exclusividade e não rivalidade, assimetria informacional ou concentração — impede a alocação eficiente de Pareto pelo mercado e fundamenta a intervenção regulatória e estatal.",
        },
        "aberturas": {
            "conceitual": "O equilíbrio em concorrência perfeita pressupõe atomicidade de agentes, homogeneidade de produtos, livre entrada e saída e informação simétrica, igualando o preço ao custo marginal. Na realidade econômica e financeira, a quebra dessas premissas origina falhas de mercado que justificam a regulação estatal.",
            "parafraseada": "O debate acerca da eficiência alocativa em mercados concentrados e na provisão de infraestruturas coletivas remete diretamente à teoria das falhas de mercado, exigindo distinguir bens públicos puros, bens semipúblicos e o exercício de poder de mercado via 'markup'.",
        },
        "foco_banca": "Reflete diretamente os Temas AD4G, AD3Z e AD37 da Aula 5 (Bens Públicos/Carona, Barganha de Stackelberg e Concorrência vs. Monopólio/Markup), conectando a microeconomia à competição bancária (spread, Open Finance e Pix).",
        "base_normativa": "Teoria Microeconômica (Equilíbrio Competitivo P = CMg vs. Regra de Lerner/Markup de Monopólio; Bens Públicos de Samuelson; Assimetria de Informação de Akerlof/Stiglitz) e agenda competitiva do BCB.",
        "arcabouco": [
            "Concorrência perfeita (atomicidade, homogeneidade, livre entrada/saída, transparência; P = CMg) vs. Monopólio (RMg = CMg e markup inverso à elasticidade-preço)",
            "Bens públicos puros: não rivalidade (custo marginal nulo para usuário adicional) e não exclusividade (origem do problema do carona / 'free rider')",
            "Bens semipúblicos/meritórios (não rivais, mas excludentes) e bens comuns (rivais e não excludentes)",
            "Assimetria de informação (seleção adversa e risco moral) no mercado de crédito e medidas pró-competição do BCB (Open Finance, Cadastro Positivo e Pix)",
        ],
        "questao_enunciado": "À luz da teoria microeconômica das estruturas e falhas de mercado e de suas aplicações à atuação estatal e regulatória, redija texto dissertativo contínuo (25 a 30 linhas, sem numerar parágrafos) abordando, necessariamente:",
        "quesitos": [
            "a) as hipóteses do mercado perfeitamente competitivo e como a violação da atomicidade no monopólio altera a fixação ótima de preços em termos de 'markup' sobre o custo marginal e elasticidade da demanda;",
            "b) a caracterização econômica dos bens públicos puros (não rivalidade e não exclusividade), diferenciando-os dos bens semipúblicos e comuns e explicando o problema do carona ('free rider');",
            "c) como o poder de mercado e a assimetria de informação manifestam-se no setor bancário e de que modo inovações regulatórias como o Open Finance reduzem essas falhas.",
        ],
        "esqueleto": [
            "1º Parágrafo (8–9 linhas • Tópico A): Defina as quatro hipóteses competitivas (P = CMg) e contraste com o monopólio (RMg = CMg), explicitando que o markup é tanto maior quanto mais inelástica for a demanda.",
            "2º Parágrafo (8–10 linhas • Tópico B): Conceitue não rivalidade (CMg = 0) e não exclusividade, associe a não exclusividade ao problema do carona (inviabilizando oferta privada voluntária) e diferencie bens meritórios e bens comuns.",
            "3º Parágrafo (8–9 linhas • Tópico C + Fechamento): Inicie com 'Por fim, no âmbito do Sistema Financeiro Nacional, ...'. Relacione concentração e assimetria informacional a spreads elevados e mostre como o Open Finance reduz custos de troca e seleção adversa.",
        ],
        "proposta_solucao": [
            "Em um mercado em concorrência perfeita, verificam-se quatro hipóteses fundamentais: atomicidade de compradores e vendedores, homogeneidade dos produtos, livre entrada e saída de firmas e transparência informacional, condições sob as quais cada firma é tomadora de preços e iguala o preço ao custo marginal. No monopólio, a violação da atomicidade confere ao ofertante único poder para maximizar o lucro no ponto em que a receita marginal iguala o custo marginal, fixando preço superior ao custo marginal. Esse 'markup' guarda relação inversa com a elasticidade-preço da demanda: quanto mais inelástica for a procura dos consumidores, maior a margem apropriada pelo monopolista.",
            "Outra falha clássica decorre da existência de bens públicos puros, definidos simultaneamente pela não rivalidade — o consumo por um indivíduo não reduz a disponibilidade aos demais, implicando custo marginal nulo para um usuário adicional, como na estabilidade monetária ou na defesa nacional — e pela não exclusividade, isto é, a impossibilidade de excluir não pagantes mediante preço. Da não exclusividade emerge o problema do carona ('free rider'), que inviabiliza o financiamento privado voluntário e exige provisão estatal custeada por tributos, distinguindo-se tanto dos bens semipúblicos (não rivais, porém excludentes) quanto dos bens comuns (rivais e não excludentes).",
            "Por fim, no âmbito do Sistema Financeiro Nacional, a combinação de elevada concentração bancária com assimetria de informação entre mutuários e credores — geradora de seleção adversa e risco moral — historicamente sustentou margens elevadas nos 'spreads' de crédito. Nesse cenário, iniciativas regulatórias do Banco Central do Brasil, como o compartilhamento padronizado de dados no Open Finance e o fortalecimento de infraestruturas públicas como o Pix, reduzem barreiras à entrada e custos de mudança, atenuando falhas informacionais e promovendo maior eficiência alocativa no mercado de crédito.",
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
        "Mercado Financeiro, Riscos (VaR/ES) e Microeconomia": CENARIOS_DISCURSIVOS[4],
    }
    return mapa_eixo.get(eixo, CENARIO_PADRAO)


RE_DADO_NUMERICO = re.compile(
    r"(R\$|US\$)\s?\d"
    r"|\d[\d.,]*\s?(%|p\.p\.|pontos? percentua(l|is)|bilh(ão|ões)|milh(ão|ões)|trilh(ão|ões)|a\.a\.)",
    re.IGNORECASE,
)


def _sentencas(texto: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", texto or "") if len(s.strip()) > 35]


def _encurtar_sem_cortar(frase: str, limite: int = 320) -> str:
    """Encurta sem cortar palavra no meio; prefere terminar em ';' ou ','."""
    if len(frase) <= limite:
        return frase
    corte = frase[:limite]
    for sep in ("; ", ", "):
        pos = corte.rfind(sep)
        if pos > limite * 0.6:
            return corte[:pos].rstrip() + "."
    pos = corte.rfind(" ")
    return corte[: pos if pos > 0 else limite].rstrip(" ,;:-") + "…"


def _primeiro_dado(item: dict) -> str:
    texto = f"{item.get('texto_apoio', '')} {item.get('previa', '')} {item.get('resumo', '')}"
    return next((s for s in _sentencas(texto) if RE_DADO_NUMERICO.search(s)), "")


def _fonte_e_data(item: dict) -> str:
    if item.get("tem_data", True) and item.get("data_legivel"):
        return f"{item.get('fonte_sigla', '')}, {item['data_legivel']}"
    return item.get("fonte_sigla", "")


def construir_ficha_repertorio(
    item: dict | None, enquadramento: dict, itens_apoio: list | None = None
) -> dict:
    if not item:
        return {
            "rotulo_dado": "1. Dado / Fato Atualizado",
            "dado": "Sem dado coletado nesta execução.",
            "autoridade": "Banco Central do Brasil / FGV IBRE / IBGE / IPEA / BIS",
            "exemplo": "Aguardando leitura principal.",
            "base_legal": enquadramento.get("base_normativa", ""),
            "texto_copiar": "",
        }

    # 1) Dado: frase com número e unidade (%, R$, bilhões, p.p.) da própria leitura principal
    dado = _primeiro_dado(item)
    if dado:
        rotulo_dado = "1. Dado / Fato Atualizado"
        dado_fmt = _encurtar_sem_cortar(dado)
    else:
        sentencas = _sentencas(f"{item.get('previa', '')} {item.get('resumo', '')}")
        rotulo_dado = "1. Ideia Central do Texto"
        dado_fmt = _encurtar_sem_cortar(sentencas[0] if sentencas else item.get("titulo", ""))

    # 2) Autoridade: sem sufixo artificial quando a fonte não informa data de publicação
    autoridade = item.get("fonte_nome", "Fonte oficial")
    if item.get("tem_data", True) and item.get("data_legivel"):
        autoridade += f" ({item['data_legivel']})"

    # 3) Exemplo prático: número de OUTRO texto da edição, do mesmo eixo, o mais recente
    apoio = [
        it for it in (itens_apoio or [])
        if it.get("link") != item.get("link") and it.get("eixo_bacen") == item.get("eixo_bacen")
    ]
    apoio.sort(key=lambda it: (1 if it.get("tem_data", True) else 0, it.get("data_ts", 0.0)), reverse=True)
    exemplo = ""
    for it in apoio:
        frase = _primeiro_dado(it)
        if frase:
            exemplo = f"{_encurtar_sem_cortar(frase, 260)} ({_fonte_e_data(it)})"
            break
    if not exemplo:
        exemplo = f"Caso concreto: “{item.get('titulo', '')}”, aplicável ao eixo {item.get('eixo_bacen', '')}."

    base_legal = enquadramento.get("base_normativa", "")
    piramide = enquadramento.get("piramide", {})
    rotulo_sem_numero = rotulo_dado.split(". ", 1)[-1]

    texto_copiar = (
        f"FICHA DE REPERTÓRIO & CONDUÇÃO — {item.get('eixo_bacen', '').upper()}\n"
        f"Leitura: {item.get('titulo', '')}\n"
        f"1) {rotulo_sem_numero}: {dado_fmt}\n"
        f"2) Autoridade/Fonte primária: {autoridade}\n"
        f"3) Exemplo prático: {exemplo}\n"
        f"4) Base normativa/teórica: {base_legal}\n"
        f"5) Ideia-guia p/ Discursiva: {piramide.get('ideia_guia', '')}\n"
        f"Link oficial: {item.get('link', '')}"
    )
    return {
        "rotulo_dado": rotulo_dado,
        "dado": dado_fmt,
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
