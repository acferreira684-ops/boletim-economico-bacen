"""
Boletim Econômico Diário — Auditor de Economia e Finanças (BCB)
Fontes 100% Abertas (Sem Paywall) + Preparação para Prova Discursiva.

Coleta feeds RSS/Atom oficiais e páginas públicas sem paywall
(Banco Central — Copom, Comef, REF, RPM, Notas Técnicas, Focus, Notas e Notícias;
FGV IBRE; IPEA; IFI/Senado; Agência Brasil e Poder360), classifica nos 5 eixos
do cargo de Auditor de Economia e Finanças do BCB e gera uma edição editorial
em HTML pronta para leitura local ou publicação automática no GitHub Pages.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import html
import json
from pathlib import Path
import re
import sys
import time
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET

from analisador_bacen import (
    CONECTIVOS_GUIA,
    classificar_item,
    construir_ficha_repertorio,
    extrair_glossario_da_edicao,
    gerar_enquadramento_discursivo,
)
from fontes import FONTE_BLOG_IBRE, FONTE_IBGE_API, FONTES_RSS, LINKS_REFERENCIA_ABERTA

BASE_DIR = Path(__file__).resolve().parent
EDICOES_DIR = BASE_DIR / "edicoes"
HISTORICO_PATH = BASE_DIR / "historico_edicoes.json"
BOLETIM_ATUAL_PATH = BASE_DIR / "boletim_atual.html"
INDEX_HTML_PATH = BASE_DIR / "index.html"

FUSO_BRT = timezone(timedelta(hours=-3))
USER_AGENT = "BoletimEconomicoAuditorBCB/2.0 (+uso-pessoal-estudo-rss)"

MESES_PT = [
    "",
    "janeiro",
    "fevereiro",
    "março",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]
DIAS_SEMANA_PT = [
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
]


def limpar_html(texto: str) -> str:
    if not texto:
        return ""
    texto = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", texto, flags=re.I | re.S)
    texto = re.sub(r"<br\s*/?>", " ", texto, flags=re.I)
    texto = re.sub(r"</p\s*>", " ", texto, flags=re.I)
    texto = re.sub(r"<[^>]+>", " ", texto)
    texto = html.unescape(texto)
    texto = texto.replace("\u200b", "").replace("\ufeff", "").replace("\xa0", " ")
    texto = re.sub(r"\s+", " ", texto).strip()
    return texto


def normalizar_url(url: str) -> str:
    if not url:
        return ""
    return re.sub(r"(?<!:)//+", "/", url.strip())


def resumir_texto(texto: str, limite: int = 340) -> str:
    texto = limpar_html(texto)
    if len(texto) <= limite:
        return texto
    corte = texto[:limite]
    ultimo_ponto = corte.rfind(". ")
    if ultimo_ponto > limite * 0.55:
        return corte[: ultimo_ponto + 1]
    ultimo_espaco = corte.rfind(" ")
    if ultimo_espaco > 0:
        corte = corte[:ultimo_espaco]
    return corte.rstrip(" ,;:-") + "…"


def _para_brt(dt: datetime) -> datetime:
    """Converte para Brasília sem mudar o dia de publicações que só informam a data."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=FUSO_BRT)
    if (dt.hour, dt.minute, dt.second) == (0, 0, 0):
        # Ex.: BIS "2026-12-03T00:00:00Z" deve continuar 03/12, não virar 02/12 21:00.
        return datetime(dt.year, dt.month, dt.day, 12, 0, tzinfo=FUSO_BRT)
    return dt.astimezone(FUSO_BRT)


def parse_data(texto: str) -> datetime | None:
    if not texto:
        return None
    bruto = texto.strip()
    try:
        return _para_brt(datetime.fromisoformat(bruto.replace("Z", "+00:00")))
    except Exception:
        pass
    try:
        return _para_brt(parsedate_to_datetime(bruto))
    except Exception:
        pass
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})", bruto)
    if m:
        try:
            d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            return datetime(y, mo, d, 12, 0, tzinfo=FUSO_BRT)
        except Exception:
            pass
    return None


def baixar_url(url: str, timeout: int = 14, tentativas: int = 2) -> bytes:
    ultimo_erro: Exception | None = None
    for tentativa in range(tentativas):
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": USER_AGENT,
                    "Accept": "application/rss+xml, application/atom+xml, application/xml, text/html;q=0.9, */*;q=0.8",
                    "Accept-Language": "pt-BR,pt;q=0.9",
                },
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:
            ultimo_erro = exc
            if tentativa + 1 < tentativas:
                time.sleep(1.4)
    raise ultimo_erro  # type: ignore[misc]


def _texto_filho(elem: ET.Element, nomes: list[str]) -> str:
    for nome in nomes:
        filho = elem.find(nome)
        if filho is not None and filho.text:
            return filho.text.strip()
    return ""


def _link_item(elem: ET.Element, url_base: str) -> str:
    rss1_ns = "{http://purl.org/rss/1.0/}"
    for tag_link in ("link", f"{rss1_ns}link"):
        link_el = elem.find(tag_link)
        if link_el is not None:
            href = link_el.attrib.get("href")
            if href:
                return normalizar_url(urllib.parse.urljoin(url_base, href.strip()))
            if link_el.text and link_el.text.strip():
                return normalizar_url(urllib.parse.urljoin(url_base, link_el.text.strip()))
    atom_ns = "{http://www.w3.org/2005/Atom}"
    for l_el in elem.findall(f"{atom_ns}link"):
        rel = l_el.attrib.get("rel", "alternate")
        href = l_el.attrib.get("href", "").strip()
        if href and rel in ("alternate", ""):
            return normalizar_url(urllib.parse.urljoin(url_base, href))
    for l_el in elem.findall(f"{atom_ns}link"):
        href = l_el.attrib.get("href", "").strip()
        if href:
            return normalizar_url(urllib.parse.urljoin(url_base, href))
    guid = _texto_filho(elem, ["guid", f"{atom_ns}id"])
    if guid.startswith("http://") or guid.startswith("https://"):
        return normalizar_url(guid)
    return normalizar_url(url_base)


def normalizar_titulo_curto(titulo: str, fonte_id: str) -> str:
    t = limpar_html(titulo)
    if fonte_id == "ifi_senado" and len(t) <= 24:
        return f"Relatório de Acompanhamento Fiscal (IFI) — {t}"
    if fonte_id == "bcb_atas_copom" and "copom" not in t.lower():
        return f"Ata do Copom — {t}"
    if fonte_id == "bcb_comunicados_copom" and "copom" not in t.lower():
        return f"Comunicado do Copom — {t}"
    if fonte_id == "bcb_focus" and "focus" not in t.lower():
        return f"Relatório Focus — {t}"
    return t


def coletar_rss(fonte: dict) -> tuple[list[dict], dict]:
    itens = []
    status = {"id": fonte["id"], "nome": fonte["nome"], "ok": False, "qtd": 0, "erro": ""}
    try:
        bruto = baixar_url(fonte["url"], timeout=14, tentativas=2)
        bruto = bruto.lstrip(b"\xef\xbb\xbf \t\r\n")
        root = ET.fromstring(bruto)
        atom_ns = "{http://www.w3.org/2005/Atom}"
        rss1_ns = "{http://purl.org/rss/1.0/}"
        content_ns = "{http://purl.org/rss/1.0/modules/content/}"
        dc_ns = "{http://purl.org/dc/elements/1.1/}"

        entradas = root.findall(".//item")
        if not entradas:
            entradas = root.findall(f".//{atom_ns}entry")
        if not entradas:
            entradas = root.findall(f".//{rss1_ns}item")

        for ent in entradas[: fonte.get("max_itens", 8)]:
            titulo_raw = _texto_filho(ent, ["title", f"{atom_ns}title", f"{rss1_ns}title", f"{dc_ns}title"])
            if not titulo_raw:
                continue
            link = _link_item(ent, fonte["url"])
            desc = _texto_filho(
                ent,
                [
                    "description",
                    f"{rss1_ns}description",
                    f"{atom_ns}summary",
                    f"{atom_ns}content",
                    f"{content_ns}encoded",
                ],
            )
            data_str = _texto_filho(
                ent,
                ["pubDate", f"{atom_ns}updated", f"{atom_ns}published", f"{dc_ns}date"],
            )
            dt = parse_data(data_str)
            titulo = normalizar_titulo_curto(titulo_raw, fonte["id"])
            resumo = resumir_texto(desc, limite=380)

            item = {
                "fonte_id": fonte["id"],
                "fonte_nome": fonte["nome"],
                "fonte_sigla": fonte["sigla"],
                "camada": fonte["camada"],
                "peso_fonte": fonte["peso_fonte"],
                "eixo_padrao": fonte["eixo_padrao"],
                "exigir_filtro_bacen": fonte.get("exigir_filtro_bacen", False),
                "max_na_edicao": fonte.get("max_na_edicao", 3),
                "formato_longo": fonte.get("formato_longo", False),
                "idioma": fonte.get("idioma", "pt"),
                "titulo": titulo,
                "link": link,
                "resumo": resumo,
                "previa": "",
                "tem_data": dt is not None,
                "data_iso": dt.isoformat() if dt else "",
                "data_ts": dt.timestamp() if dt else 0.0,
                "data_legivel": dt.strftime("%d/%m/%Y") if dt else "Sem data na fonte",
            }
            itens.append(item)

        status["ok"] = True
        status["qtd"] = len(itens)
    except Exception as exc:
        status["erro"] = str(exc)[:120]
    return itens, status


def coletar_blog_ibre(fonte: dict) -> tuple[list[dict], dict]:
    itens = []
    status = {"id": fonte["id"], "nome": fonte["nome"], "ok": False, "qtd": 0, "erro": ""}
    try:
        pagina = baixar_url(fonte["url"], timeout=14, tentativas=2).decode("utf-8", "ignore")
        encontrados = re.findall(r'<a[^>]+href="(/posts/[^"]+)"[^>]*>([^<]{18,})</a>', pagina)
        vistos = set()
        hoje = datetime.now(FUSO_BRT)

        for href, titulo_raw in encontrados:
            if href in vistos:
                continue
            vistos.add(href)
            titulo = limpar_html(titulo_raw)
            if len(titulo) < 18:
                continue
            url_completa = normalizar_url(urllib.parse.urljoin(fonte["url"], href))
            itens.append(
                {
                    "fonte_id": fonte["id"],
                    "fonte_nome": fonte["nome"],
                    "fonte_sigla": fonte["sigla"],
                    "camada": fonte["camada"],
                    "peso_fonte": fonte["peso_fonte"],
                    "eixo_padrao": fonte["eixo_padrao"],
                    "exigir_filtro_bacen": False,
                    "max_na_edicao": fonte.get("max_na_edicao", 3),
                    "formato_longo": fonte.get("formato_longo", True),
                    "idioma": fonte.get("idioma", "pt"),
                    "titulo": titulo,
                    "link": url_completa,
                    "resumo": "Análise econômica publicada por pesquisadores do FGV IBRE (acesso aberto).",
                    "previa": "",
                    "tem_data": False,
                    "data_iso": hoje.isoformat(),
                    "data_ts": hoje.timestamp() - len(itens) * 3600,
                    "data_legivel": "Sem data na fonte",
                }
            )
            if len(itens) >= fonte.get("max_itens", 6):
                break

        status["ok"] = True
        status["qtd"] = len(itens)
    except Exception as exc:
        status["erro"] = str(exc)[:120]
    return itens, status


def coletar_ibge_api(fonte: dict) -> tuple[list[dict], dict]:
    """Coleta releases técnicos oficiais da API pública do IBGE (IPCA, PIB, PNAD, Indústria, Serviços, Finanças Públicas)."""
    itens = []
    status = {"id": fonte["id"], "nome": fonte["nome"], "ok": False, "qtd": 0, "erro": ""}
    try:
        dados = json.loads(baixar_url(fonte["url"], timeout=14, tentativas=2).decode("utf-8", "ignore"))
        for reg in dados.get("items", []):
            editoria = (reg.get("editorias") or "").lower()
            titulo = limpar_html(reg.get("titulo") or "")
            intro = resumir_texto(reg.get("introducao") or "", limite=380)
            t_low = titulo.lower()
            eh_economico = ("economica" in editoria) or any(
                termo in t_low for termo in ("pnad", "desocup", "subutiliz", "renda", "emprego", "ipca", "inpc", "pib")
            )
            if not titulo or not eh_economico:
                continue
            link_raw = (reg.get("link") or "").strip()
            if link_raw.startswith("http://"):
                link_raw = "https://" + link_raw[len("http://") :]
            link = normalizar_url(link_raw)
            dt = parse_data(reg.get("data_publicacao") or "")
            itens.append(
                {
                    "fonte_id": fonte["id"],
                    "fonte_nome": fonte["nome"],
                    "fonte_sigla": fonte["sigla"],
                    "camada": fonte["camada"],
                    "peso_fonte": fonte["peso_fonte"],
                    "eixo_padrao": fonte["eixo_padrao"],
                    "exigir_filtro_bacen": False,
                    "max_na_edicao": fonte.get("max_na_edicao", 2),
                    "formato_longo": True,
                    "idioma": "pt",
                    "titulo": titulo,
                    "link": link,
                    "resumo": intro,
                    "previa": "",
                    "tem_data": dt is not None,
                    "data_iso": dt.isoformat() if dt else "",
                    "data_ts": dt.timestamp() if dt else 0.0,
                    "data_legivel": dt.strftime("%d/%m/%Y") if dt else "Sem data na fonte",
                }
            )
            if len(itens) >= fonte.get("max_itens", 6):
                break
        status["ok"] = True
        status["qtd"] = len(itens)
    except Exception as exc:
        status["erro"] = str(exc)[:120]
    return itens, status


def enriquecer_previa_aberta(item: dict) -> dict:
    url = item.get("link", "")
    if not url or url.lower().endswith(".pdf"):
        return item
    try:
        raw = baixar_url(url, timeout=10, tentativas=1).decode("utf-8", "ignore")
        m_desc = re.search(
            r'<meta[^>]+(?:name="description"|property="og:description")[^>]+content="([^"]{40,})"',
            raw,
            flags=re.I,
        )
        meta_desc = limpar_html(m_desc.group(1)) if m_desc else ""

        corpo = raw
        m_main = re.search(r"<(article|main)[^>]*>(.*?)</\1>", raw, flags=re.I | re.S)
        if m_main:
            corpo = m_main.group(2)

        paragrafos = []
        for p_raw in re.findall(r"<p[^>]*>(.*?)</p>", corpo, flags=re.I | re.S):
            p = limpar_html(p_raw)
            if len(p) < 85:
                continue
            p_low = p.lower()
            if any(
                ign in p_low
                for ign in (
                    "cookie",
                    "política de privacidade",
                    "todos os direitos reservados",
                    "compartilhe",
                    "assine nossa newsletter",
                    "clique aqui para",
                )
            ):
                continue
            if p not in paragrafos:
                paragrafos.append(p)
            if len(paragrafos) >= 8:
                break

        if paragrafos:
            item["previa"] = "\n\n".join(paragrafos[:3])
            item["texto_apoio"] = " ".join(paragrafos)
            if (not item.get("resumo")) or item["resumo"].startswith("Análise econômica publicada"):
                item["resumo"] = resumir_texto(paragrafos[0], limite=360)
        elif meta_desc and (not item.get("resumo") or item["resumo"].startswith("Análise econômica publicada")):
            item["resumo"] = resumir_texto(meta_desc, limite=360)
    except Exception:
        pass
    return item


def carregar_historico() -> dict:
    if HISTORICO_PATH.exists():
        try:
            return json.loads(HISTORICO_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"edicoes": [], "principais_usadas": [], "vistos_pela_primeira_vez": {}}


def salvar_historico(hist: dict) -> None:
    HISTORICO_PATH.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def selecionar_conteudo(
    todos_itens: list[dict], historico: dict, hoje_str: str
) -> tuple[dict | None, list[dict], list[dict]]:
    unicos = []
    links_vistos = set()
    titulos_vistos = set()
    agora_ts = datetime.now(FUSO_BRT).timestamp()

    for item in todos_itens:
        classificar_item(item)
        if item["ruido"]:
            continue
        if item["exigir_filtro_bacen"] and item["score_tematico"] < 14:
            continue

        chave_link = item["link"].rstrip("/").lower()
        chave_titulo = re.sub(r"\W+", "", item["titulo"].lower())[:60]
        if chave_link in links_vistos or chave_titulo in titulos_vistos:
            continue
        links_vistos.add(chave_link)
        titulos_vistos.add(chave_titulo)

        idade_dias = max(0.0, (agora_ts - item["data_ts"]) / 86400.0) if item["data_ts"] > 0 else 5.0
        if idade_dias <= 2:
            bonus_tempo = 18
        elif idade_dias <= 5:
            bonus_tempo = 13
        elif idade_dias <= 14:
            bonus_tempo = 8
        elif idade_dias <= 45:
            bonus_tempo = 3
        elif idade_dias <= 90:
            bonus_tempo = -4
        else:
            bonus_tempo = -18
        item["idade_dias"] = round(idade_dias, 1)
        item["score_edicao"] = round(item["score_final"] + bonus_tempo, 1)
        unicos.append(item)

    camada1 = [it for it in unicos if it["camada"] == 1]
    camada2 = [it for it in unicos if it["camada"] == 2]

    camada1.sort(key=lambda x: (x["score_edicao"], x["data_ts"]), reverse=True)
    camada2.sort(key=lambda x: (x["data_ts"], x["score_edicao"]), reverse=True)

    edicao_hoje = next((e for e in historico.get("edicoes", []) if e.get("data") == hoje_str), None)
    link_hoje = edicao_hoje.get("principal_link") if edicao_hoje else None

    usadas_anteriores = {
        u["link"] for u in historico.get("principais_usadas", []) if u.get("data") != hoje_str
    }

    principal = None
    if link_hoje:
        principal = next((it for it in camada1 if it["link"] == link_hoje), None)

    if principal is None and camada1:
        candidatos_pt = [it for it in camada1 if it.get("idioma", "pt") == "pt"]
        base_principal = candidatos_pt if candidatos_pt else camada1
        candidatos_novos = [it for it in base_principal if it["link"] not in usadas_anteriores]
        longos_novos = [it for it in candidatos_novos if it.get("formato_longo")]
        if longos_novos:
            principal = longos_novos[0]
        elif candidatos_novos:
            principal = candidatos_novos[0]
        else:
            principal = base_principal[0]
    elif principal is None and camada2:
        principal = camada2[0]

    analises_tecnicas = []
    contagem_fonte: dict[str, int] = {}
    for it in camada1:
        if principal and it["link"] == principal["link"]:
            continue
        fid = it["fonte_id"]
        limite_fonte = it.get("max_na_edicao", 3)
        if contagem_fonte.get(fid, 0) >= limite_fonte:
            continue
        contagem_fonte[fid] = contagem_fonte.get(fid, 0) + 1
        analises_tecnicas.append(it)
        if len(analises_tecnicas) >= 16:
            break

    notas_diarias = [it for it in camada2 if not principal or it["link"] != principal["link"]][:8]
    return principal, analises_tecnicas, notas_diarias


def _formatar_iso_curta(iso_curta: str) -> str:
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", (iso_curta or "").strip())
    if m:
        return f"{m.group(3)}/{m.group(2)}/{m.group(1)}"
    return ""


def dias_desde(it: dict, agora: datetime) -> int | None:
    if not it.get("tem_data", True) or not it.get("data_ts"):
        return None
    data_item = datetime.fromtimestamp(it["data_ts"], FUSO_BRT).date()
    return max(0, (agora.date() - data_item).days)


def rotulo_data(it: dict, agora: datetime) -> str:
    dias = dias_desde(it, agora)
    if dias is None:
        if it.get("visto_em"):
            return f"Visto no blog em {it['visto_em']}"
        return "Sem data na fonte"
    quando = "hoje" if dias == 0 else "ontem" if dias == 1 else f"há {dias} dias"
    return f"{it.get('data_legivel', '')} · {quando}"


def formatar_data_extenso(dt: datetime) -> str:
    dia_sem = DIAS_SEMANA_PT[dt.weekday()].capitalize()
    mes = MESES_PT[dt.month]
    return f"{dia_sem}, {dt.day} de {mes} de {dt.year}"


def e(texto: str) -> str:
    return html.escape(texto or "", quote=True)


def renderizar_html(
    agora: datetime,
    numero_edicao: int,
    hoje_str: str,
    principal: dict | None,
    enquadramento: dict,
    ficha_repertorio: dict,
    analises: list[dict],
    notas_diarias: list[dict],
    glossario: list[dict],
    edicoes_anteriores: list[dict],
    status_fontes: list[dict],
) -> str:
    data_extenso = formatar_data_extenso(agora)
    hora_geracao = agora.strftime("%H:%M")
    fontes_ok = sum(1 for s in status_fontes if s["ok"])
    total_fontes = len(status_fontes)
    total_textos = (1 if principal else 0) + len(analises) + len(notas_diarias)

    eixos_presentes = sorted({it["eixo_bacen"] for it in analises})

    falhas = total_fontes - fontes_ok
    txt_fontes = f"{fontes_ok} de {total_fontes} responderam"
    if falhas:
        txt_fontes += ' (<a href="#status-fontes">ver quais falharam</a>)'

    siglas_presentes: list[str] = []
    for it in analises:
        sigla = it["fonte_sigla"].replace(" [EN]", "")
        if sigla not in siglas_presentes:
            siglas_presentes.append(sigla)
    nota_fontes = " &bull; ".join(e(s) for s in siglas_presentes) or "Fontes oficiais"

    link_treino = '<a href="#discursiva">2. Treino de discursiva</a>' if principal else ""
    html_sumario = f"""
    <nav class="sumario" aria-label="Seções do boletim">
      <a href="#leitura">1. Leitura do dia</a>
      {link_treino}
      <a href="#noticias">3. Notícias e documentos</a>
      <a href="#vocabulario">4. Vocabulário</a>
      <a href="#referencias">5. Referências</a>
      <a href="#arquivo">Edições anteriores</a>
    </nav>
    <section class="como-usar" aria-label="Como usar este boletim">
      <strong>Como usar hoje (cerca de 20 minutos):</strong>
      <ol>
        <li><a href="#leitura">Leia o texto principal</a> (10 a 12 min) e clique em “Marcar como lida”.</li>
        <li><a href="#discursiva">Abra o treino de discursiva</a>, escreva seu esboço e só depois veja a resposta modelo.</li>
        <li><a href="#noticias">Passe pelas notícias</a> e marque as que leu.</li>
      </ol>
    </section>
    """

    # Bloco da Leitura Principal + Laboratório de Prova Discursiva
    if principal:
        if principal.get("previa"):
            blocos = [p.strip() for p in principal["previa"].split("\n\n") if p.strip()]
            paragrafos_previa = "".join(f"<p>{e(p)}</p>" for p in blocos)
        elif principal.get("resumo"):
            paragrafos_previa = f"<p>{e(principal['resumo'])}</p>"
        else:
            paragrafos_previa = "<p>Publicação técnica aberta disponível integralmente no portal oficial abaixo.</p>"

        tags_html = "".join(f'<span class="kw">{e(k)}</span>' for k in principal.get("palavras_chave", []))
        lista_arcabouco = "".join(f"<li>{e(a)}</li>" for a in enquadramento.get("arcabouco", []))
        lista_quesitos = "".join(f"<li>{e(q)}</li>" for q in enquadramento.get("quesitos", []))
        lista_esqueleto = "".join(f"<li>{e(p)}</li>" for p in enquadramento.get("esqueleto", []))
        min_l, max_l = enquadramento.get("faixa_linhas", (25, 30))
        formato_prova = enquadramento.get("formato_prova", "Texto Dissertativo (até 30 linhas)")
        estrutura_rec = enquadramento.get("estrutura_recomendada", "")
        piramide = enquadramento.get("piramide", {})
        aberturas = enquadramento.get("aberturas", {})
        proposta_solucao = enquadramento.get("proposta_solucao", [])
        html_conectivos = "".join(
            f'<div class="conec-card"><span class="conec-step">{e(etapa)}</span><p>{e(exemplos)}</p></div>'
            for etapa, exemplos in CONECTIVOS_GUIA
        )
        html_solucao = "".join(f'<p class="solucao-p">{e(par)}</p>' for par in proposta_solucao)
        repertorio_js = json.dumps(ficha_repertorio.get("texto_copiar", ""), ensure_ascii=False)

        bloco_principal = f"""
        <article class="hero-card" id="leitura" data-article-id="{e(principal['link'])}">
          <div class="hero-kicker">
            <span class="badge-editorial">LEITURA PRINCIPAL DO DIA</span>
            <span class="badge-axis">{e(principal['eixo_bacen'])}</span>
            <span class="hero-meta">{e(principal['fonte_nome'])} &bull; {e(rotulo_data(principal, agora))}</span>
          </div>
          <h2 class="hero-title">
            <a href="{e(principal['link'])}" target="_blank" rel="noopener noreferrer">{e(principal['titulo'])}</a>
          </h2>
          <div class="hero-body">
            {paragrafos_previa}
          </div>
          <div class="hero-footer">
            <div class="kw-list">{tags_html}</div>
            <div class="hero-actions">
              <button class="btn-read btn-marcar-lida" type="button" aria-pressed="false" onclick="toggleLida(this, '{e(principal['link'])}')">Marcar como lida</button>
              <a class="btn-primary" href="{e(principal['link'])}" target="_blank" rel="noopener noreferrer">
                Ler texto integral na fonte oficial &rarr;
              </a>
            </div>
          </div>

          <section class="repertorio-box">
            <div class="rep-top">
              <div>
                <span class="disc-tag">BANCO DE REPERTÓRIO DO DIA (4 PILARES + IDEIA-GUIA PARA PROVA DISCURSIVA)</span>
                <h3>Munição Pronta para Citar na Redação</h3>
              </div>
              <button class="ctrl-btn" type="button" id="btn-copiar-rep" onclick="copiarRepertorio()">
                Copiar Ficha de Repertório
              </button>
            </div>
            <div class="rep-grid">
              <div class="rep-item">
                <span class="rep-label">{e(ficha_repertorio.get('rotulo_dado', '1. Dado / Fato Atualizado'))}</span>
                <p>{e(ficha_repertorio['dado'])}</p>
              </div>
              <div class="rep-item">
                <span class="rep-label">2. Autoridade / Fonte Citável</span>
                <p>{e(ficha_repertorio['autoridade'])}</p>
              </div>
              <div class="rep-item">
                <span class="rep-label">3. Exemplo Prático (outro dado do mesmo tema)</span>
                <p>{e(ficha_repertorio['exemplo'])}</p>
              </div>
              <div class="rep-item">
                <span class="rep-label">4. Base Normativa &amp; Teórica</span>
                <p>{e(ficha_repertorio['base_legal'])}</p>
              </div>
            </div>
          </section>

          <section class="discursiva-box" id="discursiva">
            <div class="disc-header">
              <div class="disc-badges">
                <span class="disc-tag">LABORATÓRIO DE DISCURSIVA &bull; BANCA FGV (ÁREA 2)</span>
                <span class="format-pill">{e(formato_prova)}</span>
              </div>
              <h3>Enquadramento Técnico: {e(enquadramento['nome'])}</h3>
              <p class="disc-focus">{e(enquadramento['foco_banca'])}</p>
            </div>

            <details class="lab-details" id="lab-details">
              <summary class="lab-summary">
                <span class="quando-fechado">Abrir o treino de discursiva de hoje (passos 1 a 6, cerca de 25 min)</span>
                <span class="quando-aberto">Recolher o treino de discursiva</span>
              </summary>

            <div class="disc-step-box">
              <span class="step-kicker">PASSO 1 &bull; COMO CONDUZIR ANTES DE ESCREVER (PROTOCOLO DE 4 A 5 MINUTOS)</span>
              <p class="step-lead">
                <strong>Roteiro pré-escrita:</strong> (1) leia o comando <strong>3 vezes</strong> sublinhando verbos de ação e substantivos-chave;
                (2) monte a <strong>Pirâmide Semântica</strong> abaixo para fixar seu fio condutor antes da 1ª linha;
                (3) aplique a estrutura formal recomendada sem jamais numerar parágrafos (<code>1.</code>, <code>a)</code>, <code>b)</code>) nem pular linhas.
              </p>
              <div class="piramide-grid">
                <div class="pir-level pir-l1">
                  <span class="pir-tag">1. Assunto (amplo)</span>
                  <p>{e(piramide.get('assunto', ''))}</p>
                </div>
                <div class="pir-level pir-l2">
                  <span class="pir-tag">2. Tema (recorte específico do comando)</span>
                  <p>{e(piramide.get('tema', ''))}</p>
                </div>
                <div class="pir-level pir-l3">
                  <span class="pir-tag">3. Pressuposto Orientador / Ideia-Guia (núcleo do texto)</span>
                  <p>{e(piramide.get('ideia_guia', ''))}</p>
                </div>
              </div>
              <div class="estrutura-banner">
                <strong>Estrutura Formal Recomendada:</strong> {e(estrutura_rec)}
              </div>
            </div>

            <div class="disc-prompt">
              <h4>PASSO 2 &bull; COMANDO SIMULADO DE PROVA (ESTILO AUDITOR BCB — ÁREA 2 / FGV)</h4>
              <p>{e(enquadramento['questao_enunciado'])}</p>
              <ul class="disc-quesitos">{lista_quesitos}</ul>
            </div>

            <div class="disc-step-box">
              <span class="step-kicker">PASSO 3 &bull; COMO RESPONDER: ABERTURAS, 4 MOVIMENTOS DO PARÁGRAFO &amp; CONECTIVOS</span>
              <div class="aberturas-grid">
                <div class="abertura-card">
                  <span class="rep-label">Abertura Técnica A — Conceitual / Normativa (para Estudo de Caso ou Tema Aberto)</span>
                  <p>“{e(aberturas.get('conceitual', ''))}”</p>
                </div>
                <div class="abertura-card">
                  <span class="rep-label">Abertura Técnica B — Parafraseada (resume o contexto sem copiar o enunciado)</span>
                  <p>“{e(aberturas.get('parafraseada', ''))}”</p>
                </div>
              </div>
              <div class="movimentos-strip">
                <strong>Engenharia Interna de Cada Parágrafo (5 a 10 linhas, períodos curtos de 2 a 3 linhas):</strong>
                <span><em>1º Tópico frasal direto</em> (responde ao quesito já na 1ª frase) &rarr; <em>2º Fundamentação</em> (lei, modelo ou equação) &rarr; <em>3º Aplicação</em> (mecanismo causal / dado concreto) &rarr; <em>4º Fechamento curto</em> (reconecta à ideia-guia).</span>
              </div>
              <div class="conectivos-grid">
                {html_conectivos}
              </div>
            </div>

            <div class="disc-grid">
              <div class="disc-panel">
                <h4>Arcabouço Teórico, Equações &amp; Normas para Citar</h4>
                <ul class="disc-list">{lista_arcabouco}</ul>
              </div>

              <div class="disc-panel">
                <h4>Esqueleto Parágrafo a Parágrafo ({min_l} a {max_l} linhas • Sem Numerar)</h4>
                <ul class="disc-list">{lista_esqueleto}</ul>
              </div>
            </div>

            <div class="disc-scratch">
              <div class="scratch-top">
                <label for="rascunho-discursiva"><strong>PASSO 4 &bull; Treino Cronometrado:</strong> esboce abaixo ou redija à mão em folha de 30 linhas</label>
                <div class="timer-bar">
                  <span class="timer-display" id="timer-display">00:00</span>
                  <button class="btn-mini-read" type="button" onclick="toggleTimer()" id="btn-timer">Iniciar tempo</button>
                  <button class="btn-mini-read" type="button" onclick="resetTimer()">Zerar</button>
                  <span class="scratch-counter" id="contador-rascunho" data-min="{min_l}" data-max="{max_l}">0 palavras</span>
                </div>
              </div>
              <p class="manuscrito-note">
                <strong>Disciplina de folha definitiva:</strong> ao treinar no papel pautado (caneta preta transparente), meça o recuo de parágrafo de <strong>1,5 a 2,5 cm</strong> pela tampa da caneta, corrija erro eventual com <strong>1 traço simples</strong> (sem parênteses) e faça pausas de <strong>10 segundos nas linhas 15 e 25</strong> para manter a caligrafia legível até a linha 30.
              </p>
              <textarea id="rascunho-discursiva" rows="6" placeholder="Redija texto dissertativo contínuo: sem pular linhas, sem escrever a)/b)/1., abrindo cada parágrafo com conectivo + tópico frasal direto e iniciando o último parágrafo com conectivo conclusivo ('Por fim, ...')..."></textarea>
              <p class="aviso-local">
                Seu rascunho, o checklist e as marcações de leitura ficam guardados só neste navegador, neste aparelho.
                Em outro celular ou computador eles não aparecem. O rascunho vale para a edição deste dia.
              </p>

              <details class="solucao-box">
                <summary>PASSO 5 &bull; Ver Proposta de Solução Modelo (abra somente após redigir seu texto para comparar cláusula por cláusula)</summary>
                <div class="solucao-body">
                  <p class="solucao-instrucao">
                    <strong>Como usar na revisão ativa:</strong> compare cada período abaixo com o seu texto, identifique onde faltou rigor terminológico, concisão ou norma legal e <strong>reescreva</strong> os períodos com falha.
                  </p>
                  <div class="folha-simulada">
                    {html_solucao}
                  </div>
                </div>
              </details>

              <div class="checklist-box">
                <span class="check-title">PASSO 6 &bull; Duplo Checklist Oficial de Revisão Final (Apresentação + Microestrutura):</span>
                <div class="checklist-dual">
                  <div class="check-col">
                    <span class="check-subtitle">A. Apresentação &amp; Macroestrutura ("É Proibido Errar")</span>
                    <label><input type="checkbox" class="disc-check" data-chk="c1"><span>Texto contínuo: zero linhas puladas e zero numeração/alíneas (<code>1.</code>, <code>a)</code>, <code>b)</code>) nos parágrafos?</span></label>
                    <label><input type="checkbox" class="disc-check" data-chk="c2"><span>Períodos curtos (2–3 linhas; troquei vírgulas longas por ponto) e parágrafos de 5–10 linhas com recuo de 1,5–2,5 cm?</span></label>
                    <label><input type="checkbox" class="disc-check" data-chk="c3"><span>3ª pessoa impessoal (sem superlativos) e zero cópia literal do enunciado ou dos textos motivadores?</span></label>
                    <label><input type="checkbox" class="disc-check" data-chk="c4"><span>Siglas por extenso na 1ª menção, leis pela LC 95/1998 (<code>art. 9º</code>, <code>art. 10</code>) e rasura só com 1 traço simples?</span></label>
                    <label><input type="checkbox" class="disc-check" data-chk="c5"><span>Todos os quesitos respondidos na ordem dada, faixa de {min_l}–{max_l} linhas e conectivo conclusivo abrindo o último parágrafo?</span></label>
                  </div>
                  <div class="check-col">
                    <span class="check-subtitle">B. Microestrutura Gramatical ("Os Erros Campeões")</span>
                    <label><input type="checkbox" class="disc-check" data-chk="c6"><span>Pontuação: nenhuma vírgula separando sujeito de verbo nem verbo de complemento?</span></label>
                    <label><input type="checkbox" class="disc-check" data-chk="c7"><span>Concordância: <code>haver</code> (existir) e <code>fazer</code> (tempo) no singular; <code>se</code> apassivador concordando no plural?</span></label>
                    <label><input type="checkbox" class="disc-check" data-chk="c8"><span>Regência e crase: <code>implicar</code> direto (sem <em>em</em>), <code>preferir X a Y</code>, <code>visar/obedecer a</code> e zero crase antes de masculino/verbo/plural sem artigo?</span></label>
                    <label><input type="checkbox" class="disc-check" data-chk="c9"><span>Pronomes: zero frase iniciada por pronome átono (<code>Trata-se</code>, nunca <em>Se trata</em>), <code>cujo</code> sem artigo e zero uso de <code>o mesmo</code> como pronome?</span></label>
                    <label><input type="checkbox" class="disc-check" data-chk="c10"><span>Coesão e léxico: <code>em que</code> (não <code>onde</code>) para situações abstratas, sem repetir conectivo e paralelismo sintático preservado?</span></label>
                  </div>
                </div>
              </div>
            </div>
            </details>
          </section>
        </article>
        <script>const FICHA_REPERTORIO_TEXTO = {repertorio_js};</script>
        """
    else:
        bloco_principal = """
        <article class="hero-card" id="leitura">
          <h2 class="hero-title">Não foi possível coletar publicações neste momento</h2>
          <p>Verifique sua conexão com a internet e execute novamente o atalho <strong>Abrir_Boletim_de_Hoje.bat</strong>.</p>
        </article>
        """

    # Cards de Análises Técnicas (ordenados do mais recente ao mais antigo; sem data no fim)
    analises_exib = sorted(
        analises,
        key=lambda it: (1 if it.get("tem_data", True) else 0, it.get("data_ts", 0.0)),
        reverse=True,
    )
    cards_analises = []
    for it in analises_exib:
        resumo_exib = it.get("resumo") or "Publicação técnica aberta disponível na fonte oficial."
        dias_it = dias_desde(it, agora)
        selo_novo = '<span class="badge-novo">Novo</span>' if (dias_it is not None and dias_it <= 1) else ""
        cards_analises.append(
            f"""
            <article class="analysis-card" data-eixo="{e(it['eixo_bacen'])}" data-article-id="{e(it['link'])}">
              <div class="card-top">
                <span class="source-pill">{e(it['fonte_sigla'])}</span>
                {selo_novo}
                <span class="axis-label">{e(it['eixo_bacen'])}</span>
              </div>
              <h3 class="card-title">
                <a href="{e(it['link'])}" target="_blank" rel="noopener noreferrer">{e(it['titulo'])}</a>
              </h3>
              <p class="card-summary">{e(resumo_exib)}</p>
              <div class="card-footer">
                <span class="card-date">{e(rotulo_data(it, agora))}</span>
                <div class="card-links">
                  <button class="btn-mini-read btn-marcar-lida" type="button" aria-pressed="false" onclick="toggleLida(this, '{e(it['link'])}')">Marcar como lida</button>
                  <a class="read-link" href="{e(it['link'])}" target="_blank" rel="noopener noreferrer">Abrir &rarr;</a>
                </div>
              </div>
            </article>
            """
        )
    html_analises = "\n".join(cards_analises)

    botoes_filtro = [
        '<button class="filter-btn active" type="button" onclick="filtrarEixo(\'TODOS\', this)">Todos os eixos</button>'
    ]
    for eixo in eixos_presentes:
        botoes_filtro.append(
            f'<button class="filter-btn" type="button" onclick="filtrarEixo(\'{e(eixo)}\', this)">{e(eixo)}</button>'
        )
    html_filtros = "\n".join(botoes_filtro)

    # Pulso Diário
    if notas_diarias:
        itens_pulso = []
        for it in notas_diarias:
            itens_pulso.append(
                f"""
                <li class="pulse-item">
                  <div class="pulse-meta">
                    <span class="pulse-source">{e(it['fonte_sigla'])}</span>
                    <span>{e(rotulo_data(it, agora))}</span>
                  </div>
                  <a class="pulse-title" href="{e(it['link'])}" target="_blank" rel="noopener noreferrer">{e(it['titulo'])}</a>
                  <p class="pulse-desc">{e(resumir_texto(it.get('resumo', ''), 165))}</p>
                </li>
                """
            )
        html_pulso = "\n".join(itens_pulso)
    else:
        html_pulso = '<li class="pulse-item"><p class="pulse-desc">Sem notas adicionais de conjuntura diária que passaram no filtro macro/finanças nesta execução.</p></li>'

    # Glossário Técnico com Frase-Modelo para Discursiva
    if glossario:
        cards_glossario = []
        for g in glossario:
            cards_glossario.append(
                f"""
                <div class="glossary-card">
                  <h4>{e(g['termo'])}</h4>
                  <p class="gloss-def">{e(g['definicao'])}</p>
                  <p class="gloss-quote"><strong>Uso na discursiva:</strong> {e(g['frase_modelo'])}</p>
                </div>
                """
            )
        html_glossario = "\n".join(cards_glossario)
    else:
        html_glossario = '<p class="muted">Nenhum termo adicional destacado nesta edição.</p>'

    # Portais de Referência
    cards_ref = []
    for ref in LINKS_REFERENCIA_ABERTA:
        cards_ref.append(
            f"""
            <a class="ref-card" href="{e(ref['url'])}" target="_blank" rel="noopener noreferrer">
              <span class="ref-tag">{e(ref['tag'])}</span>
              <strong>{e(ref['nome'])}</strong>
              <span>{e(ref['descricao'])}</span>
            </a>
            """
        )
    html_refs = "\n".join(cards_ref)

    # Arquivo de edições anteriores (últimas 10)
    links_arquivo = []
    for ed in reversed(edicoes_anteriores[-10:]):
        dt_ed = ed.get("data", "")
        num_ed = ed.get("numero", 0)
        tit_ed = ed.get("principal_titulo", "Edição arquivada")
        if not dt_ed:
            continue
        href = f"edicoes/boletim_{dt_ed}.html"
        marcador = " (Hoje)" if dt_ed == hoje_str else ""
        links_arquivo.append(
            f'<a class="archive-pill" href="{e(href)}">Ed. #{num_ed:03d} &bull; {e(dt_ed)}{marcador} — {e(resumir_texto(tit_ed, 55))}</a>'
        )
    html_arquivo = "\n".join(links_arquivo)

    # Rodapé de status
    pills_status = []
    for st in status_fontes:
        classe = "st-ok" if st["ok"] else "st-err"
        detalhe = f"{st['qtd']} itens" if st["ok"] else "indisponível"
        pills_status.append(
            f'<span class="st-pill {classe}" title="{e(st["erro"])}">{e(st["nome"])}: {detalhe}</span>'
        )
    html_status = " ".join(pills_status)

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Boletim Econômico Diário — Auditor BCB ({e(agora.strftime('%d/%m/%Y'))})</title>
  <style>
    :root {{
      --bg: #F6F3EC;
      --surface: #FFFDF9;
      --surface-alt: #EFECE3;
      --disc-bg: #F3F6FA;
      --ink: #17202A;
      --ink-soft: #4A5568;
      --rule: #D6CFC2;
      --rule-strong: #1B365D;
      --accent: #1B365D;
      --burgundy: #8B1E3F;
      --ok: #1E6B45;
      --ok-bg: #E7F4EC;
      --serif: Georgia, "Palatino Linotype", "Book Antiqua", Cambria, serif;
      --sans: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif;
    }}
    body.dark {{
      --bg: #11151B;
      --surface: #1A2029;
      --surface-alt: #222A35;
      --disc-bg: #161F2B;
      --ink: #ECE8DF;
      --ink-soft: #A8B3C2;
      --rule: #323C4A;
      --rule-strong: #C9A96E;
      --accent: #C9A96E;
      --burgundy: #E07A96;
      --ok: #68C895;
      --ok-bg: #1B3529;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font-family: var(--sans);
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
    }}
    .container {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 20px 18px 60px;
    }}
    .masthead {{
      border-top: 4px solid var(--rule-strong);
      border-bottom: 1px solid var(--rule);
      padding: 16px 0 14px;
      margin-bottom: 18px;
    }}
    .masthead-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      font-size: 11.5px;
      letter-spacing: 0.08em;
      text-transform: uppercase;
      color: var(--ink-soft);
      margin-bottom: 10px;
    }}
    .masthead-controls {{ display: flex; gap: 8px; flex-wrap: wrap; }}
    .ctrl-btn {{
      border: 1px solid var(--rule);
      background: var(--surface);
      color: var(--ink);
      padding: 6px 11px;
      border-radius: 4px;
      font-size: 12px;
      cursor: pointer;
    }}
    .ctrl-btn:hover {{ border-color: var(--accent); }}
    .masthead h1 {{
      font-family: var(--serif);
      font-size: clamp(26px, 4.2vw, 42px);
      font-weight: 700;
      letter-spacing: -0.02em;
      margin: 0;
      line-height: 1.12;
    }}
    .masthead-role {{
      display: inline-block;
      margin-top: 6px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.07em;
      text-transform: uppercase;
      color: var(--burgundy);
    }}
    .masthead-sub {{
      margin: 6px 0 0;
      font-size: 14.5px;
      color: var(--ink-soft);
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 8px;
    }}
    html {{ scroll-behavior: smooth; }}
    #leitura, #discursiva, #noticias, #vocabulario, #referencias, #arquivo, #status-fontes {{
      scroll-margin-top: 64px;
    }}
    .stats-strip {{
      display: flex;
      flex-wrap: wrap;
      gap: 14px;
      padding: 10px 0;
      border-bottom: 2px solid var(--rule);
      margin-bottom: 12px;
      font-size: 13px;
      color: var(--ink-soft);
    }}
    .stats-strip strong {{ color: var(--ink); }}
    .stats-strip a {{ color: var(--accent); }}
    .sumario {{
      position: sticky;
      top: 0;
      z-index: 20;
      display: flex;
      gap: 6px;
      overflow-x: auto;
      white-space: nowrap;
      -webkit-overflow-scrolling: touch;
      background: var(--bg);
      border-bottom: 1px solid var(--rule);
      padding: 8px 0;
      margin-bottom: 14px;
    }}
    .sumario a {{
      flex: 0 0 auto;
      padding: 6px 12px;
      border: 1px solid var(--rule);
      border-radius: 999px;
      background: var(--surface);
      color: var(--ink);
      font-size: 13px;
      text-decoration: none;
    }}
    .sumario a:hover, .sumario a:focus-visible {{ border-color: var(--accent); color: var(--accent); }}
    .como-usar {{
      background: var(--surface);
      border: 1px solid var(--rule);
      border-left: 4px solid var(--accent);
      padding: 12px 16px;
      margin-bottom: 18px;
      font-size: 14px;
    }}
    .como-usar ol {{ margin: 6px 0 0; padding-left: 20px; }}
    .como-usar a {{ color: var(--accent); font-weight: 600; }}

    /* Hero + Laboratório de Discursiva */
    .hero-card {{
      background: var(--surface);
      border: 1px solid var(--rule);
      border-left: 5px solid var(--burgundy);
      padding: 26px 28px;
      margin-bottom: 32px;
      box-shadow: 0 2px 10px rgba(0, 0, 0, 0.04);
    }}
    .hero-card.is-read {{ border-left-color: var(--ok); }}
    .hero-kicker {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      margin-bottom: 14px;
      font-size: 11.5px;
    }}
    .badge-editorial {{
      background: var(--burgundy);
      color: #fff;
      font-weight: 700;
      letter-spacing: 0.07em;
      padding: 3px 9px;
      border-radius: 2px;
    }}
    body.dark .badge-editorial {{ color: #11151B; }}
    .badge-axis {{
      background: var(--surface-alt);
      color: var(--accent);
      font-weight: 600;
      padding: 3px 9px;
      border-radius: 2px;
      border: 1px solid var(--rule);
    }}
    .hero-meta {{ color: var(--ink-soft); font-weight: 500; }}
    .hero-title {{
      font-family: var(--serif);
      font-size: clamp(22px, 2.8vw, 31px);
      line-height: 1.24;
      margin: 0 0 16px;
    }}
    .hero-title a {{ color: var(--ink); text-decoration: none; }}
    .hero-title a:hover {{ text-decoration: underline; }}
    .hero-body {{
      font-family: var(--serif);
      font-size: 16.8px;
      line-height: 1.72;
      max-width: 82ch;
    }}
    .hero-body p {{ margin: 0 0 13px; }}
    .hero-footer {{
      margin-top: 18px;
      padding-top: 15px;
      border-top: 1px solid var(--rule);
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
    }}
    .kw-list {{ display: flex; flex-wrap: wrap; gap: 6px; }}
    .kw {{
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--ink-soft);
      background: var(--surface-alt);
      padding: 3px 8px;
      border-radius: 2px;
    }}
    .hero-actions {{ display: flex; gap: 10px; flex-wrap: wrap; }}
    .btn-primary {{
      background: var(--accent);
      color: #fff;
      text-decoration: none;
      font-weight: 600;
      font-size: 13.5px;
      padding: 10px 16px;
      border-radius: 3px;
    }}
    body.dark .btn-primary {{ color: #11151B; }}
    .btn-primary:hover {{ opacity: 0.9; }}
    .btn-read {{
      background: transparent;
      border: 1px solid var(--rule-strong);
      color: var(--ink);
      font-weight: 600;
      font-size: 13px;
      padding: 9px 14px;
      border-radius: 3px;
      cursor: pointer;
    }}
    .btn-read.done, .btn-mini-read.done {{
      background: var(--ok-bg);
      border-color: var(--ok);
      color: var(--ok);
    }}

    /* Banco de Repertório (4 pilares) */
    .repertorio-box {{
      margin-top: 22px;
      background: var(--surface-alt);
      border: 1px solid var(--rule);
      border-top: 3px solid var(--burgundy);
      padding: 18px 20px;
    }}
    .rep-top {{
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 14px;
    }}
    .rep-top h3 {{
      font-family: var(--serif);
      font-size: 19px;
      margin: 2px 0 0;
    }}
    .rep-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 12px;
    }}
    .rep-item {{
      background: var(--surface);
      border: 1px solid var(--rule);
      padding: 12px 14px;
    }}
    .rep-label {{
      display: block;
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--burgundy);
      margin-bottom: 5px;
    }}
    .rep-item p {{
      font-size: 13.2px;
      margin: 0;
      color: var(--ink);
    }}

    /* Bloco de Prova Discursiva */
    .discursiva-box {{
      margin-top: 20px;
      background: var(--disc-bg);
      border: 1px solid var(--rule);
      border-top: 3px solid var(--accent);
      padding: 20px 22px;
    }}
    .disc-badges {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 6px;
    }}
    .format-pill {{
      font-size: 11px;
      font-weight: 700;
      color: #fff;
      background: var(--accent);
      padding: 3px 9px;
      border-radius: 2px;
    }}
    body.dark .format-pill {{ color: #11151B; }}
    .timer-bar {{
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .timer-display {{
      font-family: monospace;
      font-size: 13px;
      font-weight: 700;
      padding: 2px 7px;
      background: var(--surface-alt);
      border: 1px solid var(--rule);
      border-radius: 3px;
    }}
    .checklist-box {{
      margin-top: 14px;
      padding-top: 12px;
      border-top: 1px dashed var(--rule);
      display: grid;
      gap: 10px;
      font-size: 12.8px;
      color: var(--ink-soft);
    }}
    .checklist-dual {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(270px, 1fr));
      gap: 14px;
    }}
    .check-col {{
      background: var(--bg);
      border: 1px solid var(--rule);
      padding: 12px 14px;
      display: grid;
      gap: 7px;
      align-content: start;
    }}
    .check-subtitle {{
      font-size: 11.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.04em;
      color: var(--burgundy);
      margin-bottom: 2px;
    }}
    .checklist-box label {{
      display: flex;
      align-items: flex-start;
      gap: 9px;
      cursor: pointer;
      line-height: 1.5;
    }}
    .checklist-box input[type="checkbox"] {{
      flex-shrink: 0;
      margin: 3px 0 0;
    }}
    .checklist-box label > span {{
      flex: 1;
      min-width: 0;
      display: inline;
    }}
    .discursiva-box code {{
      font-family: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace;
      font-size: 0.91em;
      background: var(--surface-alt);
      border: 1px solid var(--rule);
      border-radius: 3px;
      padding: 0 4px;
      color: var(--ink);
    }}
    .check-title {{
      font-weight: 700;
      font-size: 12px;
      color: var(--ink);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    .disc-step-box {{
      background: var(--surface);
      border: 1px solid var(--rule);
      padding: 14px 16px;
      margin-bottom: 16px;
    }}
    .step-kicker {{
      display: block;
      font-size: 11.5px;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--burgundy);
      margin-bottom: 8px;
    }}
    .step-lead {{
      font-size: 13.4px;
      color: var(--ink);
      margin: 0 0 12px;
    }}
    .piramide-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
      gap: 10px;
      margin-bottom: 10px;
    }}
    .pir-level {{
      border: 1px solid var(--rule);
      background: var(--bg);
      padding: 10px 12px;
    }}
    .pir-l1 {{ border-top: 3px solid var(--ink-soft); }}
    .pir-l2 {{ border-top: 3px solid var(--accent); }}
    .pir-l3 {{ border-top: 3px solid var(--burgundy); }}
    .pir-tag {{
      display: block;
      font-size: 10.8px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--accent);
      margin-bottom: 4px;
    }}
    .pir-l3 .pir-tag {{ color: var(--burgundy); }}
    .pir-level p {{
      margin: 0;
      font-size: 13px;
      color: var(--ink);
    }}
    .estrutura-banner {{
      font-size: 13px;
      background: var(--surface-alt);
      border-left: 3px solid var(--accent);
      padding: 8px 12px;
      color: var(--ink);
    }}
    .aberturas-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 10px;
      margin-bottom: 10px;
    }}
    .abertura-card {{
      background: var(--bg);
      border: 1px solid var(--rule);
      padding: 10px 12px;
    }}
    .abertura-card p {{
      margin: 0;
      font-family: var(--serif);
      font-size: 13.4px;
      color: var(--ink);
    }}
    .movimentos-strip {{
      font-size: 13px;
      background: var(--surface-alt);
      border: 1px solid var(--rule);
      padding: 9px 12px;
      margin-bottom: 10px;
      display: grid;
      gap: 3px;
    }}
    .conectivos-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 8px;
    }}
    .conec-card {{
      background: var(--bg);
      border: 1px solid var(--rule);
      padding: 8px 10px;
    }}
    .conec-step {{
      display: block;
      font-size: 10.8px;
      font-weight: 700;
      text-transform: uppercase;
      color: var(--accent);
      margin-bottom: 3px;
    }}
    .conec-card p {{
      margin: 0;
      font-size: 12.4px;
      color: var(--ink-soft);
    }}
    .manuscrito-note {{
      font-size: 12.6px;
      color: var(--ink-soft);
      background: var(--surface-alt);
      border-left: 3px solid var(--burgundy);
      padding: 7px 10px;
      margin: 0 0 8px;
    }}
    .lab-summary {{
      cursor: pointer;
      list-style: none;
      margin-top: 14px;
      padding: 12px 14px;
      border: 1px solid var(--accent);
      border-radius: 4px;
      background: var(--surface);
      color: var(--accent);
      font-weight: 700;
    }}
    .lab-summary::-webkit-details-marker {{ display: none; }}
    .lab-summary::before {{ content: "▸ "; }}
    .lab-details[open] > .lab-summary::before {{ content: "▾ "; }}
    .lab-details[open] > .lab-summary {{ margin-bottom: 16px; }}
    .lab-details[open] .quando-fechado {{ display: none; }}
    .lab-details:not([open]) .quando-aberto {{ display: none; }}
    .aviso-local {{ font-size: 12.5px; color: var(--ink-soft); margin: 6px 0 12px; }}
    .solucao-box {{
      margin-top: 12px;
      border: 1px solid var(--rule-strong);
      background: var(--bg);
      border-radius: 2px;
    }}
    .solucao-box summary {{
      cursor: pointer;
      padding: 10px 14px;
      font-size: 13px;
      font-weight: 700;
      color: var(--accent);
      background: var(--surface-alt);
    }}
    .solucao-body {{
      padding: 12px 16px 14px;
      border-top: 1px solid var(--rule);
    }}
    .solucao-instrucao {{
      margin: 0 0 10px;
      font-size: 12.6px;
      color: var(--ink-soft);
    }}
    .folha-simulada {{
      background: var(--surface);
      border: 1px solid var(--rule);
      padding: 14px 18px;
      font-family: var(--serif);
      font-size: 14.4px;
      line-height: 1.68;
      color: var(--ink);
    }}
    .solucao-p {{
      margin: 0 0 10px;
      text-indent: 2em;
      text-align: left;
    }}
    .solucao-p:last-child {{ margin-bottom: 0; }}
    .disc-tag {{
      display: inline-block;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.08em;
      color: var(--accent);
      margin-bottom: 6px;
    }}
    .disc-header h3 {{
      font-family: var(--serif);
      font-size: 20px;
      margin: 0 0 6px;
    }}
    .disc-focus {{
      font-size: 14px;
      color: var(--ink-soft);
      margin: 0 0 16px;
    }}
    .disc-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 16px;
      margin-bottom: 16px;
    }}
    .disc-panel {{
      background: var(--surface);
      border: 1px solid var(--rule);
      padding: 14px 16px;
    }}
    .disc-panel h4, .disc-prompt h4 {{
      font-size: 13px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--burgundy);
      margin: 0 0 10px;
    }}
    .disc-list {{
      margin: 0;
      padding-left: 18px;
      font-size: 13.5px;
      color: var(--ink);
    }}
    .disc-list li {{ margin-bottom: 7px; }}
    .disc-prompt {{
      background: var(--surface);
      border: 1px solid var(--rule);
      border-left: 4px solid var(--accent);
      padding: 15px 18px;
      margin-bottom: 16px;
    }}
    .disc-prompt p {{
      font-family: var(--serif);
      font-size: 14.5px;
      margin: 0 0 8px;
    }}
    .disc-quesitos {{
      list-style: none;
      margin: 0;
      padding: 0;
      font-size: 13.8px;
    }}
    .disc-quesitos li {{ margin-bottom: 6px; }}
    .disc-scratch {{
      background: var(--surface);
      border: 1px solid var(--rule);
      padding: 14px 16px;
    }}
    .scratch-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
      font-size: 13px;
      margin-bottom: 8px;
    }}
    .scratch-counter {{
      font-size: 12px;
      font-weight: 600;
      color: var(--accent);
    }}
    #rascunho-discursiva {{
      width: 100%;
      background: var(--bg);
      color: var(--ink);
      border: 1px solid var(--rule);
      border-radius: 3px;
      padding: 10px 12px;
      font-family: var(--sans);
      font-size: 14px;
      line-height: 1.55;
      resize: vertical;
    }}

    /* Layout principal */
    .main-grid {{
      display: grid;
      grid-template-columns: minmax(0, 2.2fr) minmax(280px, 1fr);
      gap: 28px;
      align-items: start;
    }}
    @media (max-width: 900px) {{
      .main-grid {{ grid-template-columns: 1fr; }}
      .hero-card {{ padding: 20px 18px; }}
      .discursiva-box {{ padding: 16px; }}
    }}
    .section-header {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      flex-wrap: wrap;
      gap: 6px;
      border-bottom: 2px solid var(--rule-strong);
      padding-bottom: 8px;
      margin: 0 0 16px;
    }}
    .section-header h2 {{
      font-family: var(--serif);
      font-size: 21px;
      margin: 0;
    }}
    .section-note {{
      font-size: 11.5px;
      color: var(--ink-soft);
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }}

    .filter-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 7px;
      margin-bottom: 18px;
    }}
    .filter-btn {{
      border: 1px solid var(--rule);
      background: var(--surface);
      color: var(--ink-soft);
      padding: 6px 12px;
      border-radius: 99px;
      font-size: 12px;
      cursor: pointer;
    }}
    .filter-btn.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
      font-weight: 600;
    }}
    body.dark .filter-btn.active {{ color: #11151B; }}

    .analysis-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 16px;
    }}
    .analysis-card {{
      background: var(--surface);
      border: 1px solid var(--rule);
      padding: 18px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .analysis-card:hover {{ border-color: var(--accent); }}
    .analysis-card.is-read {{ opacity: 0.68; }}
    .card-top {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin-bottom: 10px;
      font-size: 11px;
    }}
    .source-pill {{
      background: var(--accent);
      color: #fff;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 2px;
      letter-spacing: 0.05em;
      white-space: nowrap;
    }}
    body.dark .source-pill {{ color: #11151B; }}
    .badge-novo {{
      background: var(--ok-bg);
      color: var(--ok);
      border: 1px solid var(--ok);
      font-size: 10.5px;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      padding: 1px 6px;
      border-radius: 3px;
      white-space: nowrap;
    }}
    .axis-label {{
      color: var(--burgundy);
      font-weight: 600;
      text-align: right;
      margin-left: auto;
    }}
    .card-title {{
      font-family: var(--serif);
      font-size: 17.5px;
      line-height: 1.32;
      margin: 0 0 10px;
    }}
    .card-title a {{ color: var(--ink); text-decoration: none; }}
    .card-title a:hover {{ text-decoration: underline; }}
    .card-summary {{
      font-size: 13.8px;
      color: var(--ink-soft);
      margin: 0 0 14px;
      flex-grow: 1;
    }}
    .card-footer {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-top: 1px solid var(--rule);
      padding-top: 10px;
      font-size: 12px;
    }}
    .card-date {{ color: var(--ink-soft); }}
    .card-links {{ display: flex; gap: 10px; align-items: center; }}
    .btn-mini-read {{
      border: 1px solid var(--rule);
      background: transparent;
      color: var(--ink-soft);
      font-size: 11px;
      padding: 3px 8px;
      border-radius: 3px;
      cursor: pointer;
    }}
    .read-link {{ color: var(--accent); font-weight: 700; text-decoration: none; }}
    .read-link:hover {{ text-decoration: underline; }}

    .sidebar-box {{
      background: var(--surface);
      border: 1px solid var(--rule);
      padding: 20px;
    }}
    .pulse-list {{ list-style: none; margin: 0; padding: 0; }}
    .pulse-item {{ padding: 12px 0; border-bottom: 1px solid var(--rule); }}
    .pulse-item:last-child {{ border-bottom: none; padding-bottom: 0; }}
    .pulse-meta {{
      display: flex;
      justify-content: space-between;
      font-size: 11px;
      color: var(--ink-soft);
      margin-bottom: 4px;
    }}
    .pulse-source {{
      font-weight: 700;
      color: var(--burgundy);
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    .pulse-title {{
      display: block;
      font-family: var(--serif);
      font-size: 15px;
      font-weight: 700;
      color: var(--ink);
      text-decoration: none;
      line-height: 1.35;
      margin-bottom: 5px;
    }}
    .pulse-title:hover {{ text-decoration: underline; }}
    .pulse-desc {{ font-size: 13px; color: var(--ink-soft); margin: 0; }}

    /* Glossário Técnico com Frase-Modelo */
    .block-section {{ margin-top: 38px; }}
    .glossary-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 14px;
    }}
    .glossary-card {{
      background: var(--surface);
      border: 1px solid var(--rule);
      border-top: 3px solid var(--accent);
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }}
    .glossary-card h4 {{
      font-family: var(--serif);
      font-size: 16px;
      margin: 0;
      color: var(--ink);
    }}
    .gloss-def {{ font-size: 13.5px; color: var(--ink-soft); margin: 0; }}
    .gloss-quote {{
      font-family: var(--serif);
      font-style: italic;
      font-size: 13px;
      color: var(--ink);
      background: var(--surface-alt);
      padding: 9px 11px;
      border-left: 3px solid var(--burgundy);
      margin: 0;
    }}
    .gloss-quote strong {{ font-style: normal; font-family: var(--sans); font-size: 11.5px; color: var(--burgundy); }}

    .ref-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
      gap: 12px;
    }}
    .ref-card {{
      display: flex;
      flex-direction: column;
      gap: 5px;
      background: var(--surface);
      border: 1px solid var(--rule);
      padding: 14px;
      text-decoration: none;
      color: var(--ink);
    }}
    .ref-card:hover {{ border-color: var(--accent); }}
    .ref-tag {{
      font-size: 10px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--burgundy);
    }}
    .ref-card strong {{ font-family: var(--serif); font-size: 15px; }}
    .ref-card span:last-child {{ font-size: 12.5px; color: var(--ink-soft); }}

    .archive-list {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .archive-pill {{
      text-decoration: none;
      color: var(--ink);
      background: var(--surface);
      border: 1px solid var(--rule);
      padding: 6px 11px;
      border-radius: 3px;
      font-size: 12.5px;
    }}
    .archive-pill:hover {{ border-color: var(--accent); }}

    .edition-footer {{
      margin-top: 40px;
      padding-top: 18px;
      border-top: 2px solid var(--rule);
      font-size: 12px;
      color: var(--ink-soft);
    }}
    .status-list {{ display: flex; flex-wrap: wrap; gap: 6px; margin-top: 10px; }}
    .st-pill {{
      padding: 3px 8px;
      border-radius: 3px;
      font-size: 11px;
      border: 1px solid var(--rule);
      background: var(--surface);
    }}
    .st-ok {{ border-color: var(--ok); color: var(--ok); }}
    .st-err {{ border-color: #b54747; color: #b54747; }}

    @media print {{
      .masthead-controls, .sumario, .como-usar, .filter-bar, .btn-read, .btn-mini-read, .disc-scratch {{ display: none !important; }}
      body {{ background: #fff; color: #000; }}
    }}
  </style>
</head>
<body>
  <div class="container">
    <header class="masthead">
      <div class="masthead-top">
        <span>Edição nº {numero_edicao:03d} &bull; Fontes 100% Abertas &bull; Foco Banca FGV (Discursiva &amp; Específicas)</span>
        <div class="masthead-controls">
          <button class="ctrl-btn" type="button" onclick="alternarTema()">Modo Escuro / Claro</button>
          <button class="ctrl-btn" type="button" onclick="window.print()">Imprimir / PDF</button>
        </div>
      </div>
      <h1>Boletim Econômico Diário</h1>
      <span class="masthead-role">Auditor do Banco Central &bull; Área de Economia e Finanças &bull; Banca FGV</span>
      <div class="masthead-sub">
        <span>{e(data_extenso)} &bull; Atualizado às {e(hora_geracao)} (BRT)</span>
        <span>Política Monetária &bull; Finanças Públicas &bull; Regulação Prudencial &bull; Mercado Financeiro</span>
      </div>
    </header>

    <div class="stats-strip">
      <span title="Quantos sites oficiais o boletim conseguiu ler na atualização de hoje">Fontes consultadas hoje: <strong>{txt_fontes}</strong></span>
      <span>Textos nesta edição: <strong>{total_textos}</strong></span>
      <span>Lidas nesta edição: <strong id="contador-lidas">0</strong></span>
    </div>

    {html_sumario}

    {bloco_principal}

    <div class="main-grid">
      <section id="noticias">
        <div class="section-header">
          <h2>Análises Técnicas &amp; Documentos Oficiais</h2>
          <span class="section-note">{nota_fontes}</span>
        </div>
        <div class="filter-bar">
          {html_filtros}
        </div>
        <div class="analysis-grid" id="grid-analises">
          {html_analises}
        </div>
      </section>

      <aside class="sidebar-box">
        <div class="section-header">
          <h2>Pulso Diário de Conjuntura</h2>
          <span class="section-note">Filtro Macro &amp; Finanças</span>
        </div>
        <ul class="pulse-list">
          {html_pulso}
        </ul>
      </aside>
    </div>

    <section class="block-section" id="vocabulario">
      <div class="section-header">
        <h2>Vocabulário de Rigor Técnico &amp; Frases para Discursiva</h2>
        <span class="section-note">Conceitos presentes nos textos desta edição</span>
      </div>
      <div class="glossary-grid">
        {html_glossario}
      </div>
    </section>

    <section class="block-section" id="referencias">
      <div class="section-header">
        <h2>Research Aberto de Bancos &amp; Publicações de Referência</h2>
        <span class="section-note">Acesso direto gratuito</span>
      </div>
      <div class="ref-grid">
        {html_refs}
      </div>
    </section>

    <section class="block-section" id="arquivo">
      <div class="section-header">
        <h2>Arquivo de Edições</h2>
        <span class="section-note">Últimas edições geradas</span>
      </div>
      <div class="archive-list">
        {html_arquivo}
      </div>
    </section>

    <footer class="edition-footer" id="status-fontes">
      <div><strong>Transparência da coleta:</strong> todos os itens provêm exclusivamente de feeds RSS/Atom oficiais e páginas abertas ao público, sem contornar paywalls.</div>
      <div class="status-list">{html_status}</div>
    </footer>
  </div>

  <script>
    const STORAGE_LIDAS = "boletim_bacen_lidas_v1";
    const STORAGE_TEMA = "boletim_bacen_tema_v1";
    const STORAGE_RASCUNHO = "boletim_bacen_rascunho_{e(hoje_str)}";
    const STORAGE_CHECKS = "boletim_bacen_checks_{e(hoje_str)}";
    let timerSegundos = 0;
    let timerInterval = null;

    function copiarRepertorio() {{
      if (typeof FICHA_REPERTORIO_TEXTO === "undefined") return;
      navigator.clipboard.writeText(FICHA_REPERTORIO_TEXTO).then(() => {{
        const btn = document.getElementById("btn-copiar-rep");
        if (btn) {{
          btn.textContent = "✓ Ficha copiada!";
          setTimeout(() => {{ btn.textContent = "Copiar Ficha de Repertório"; }}, 2200);
        }}
      }});
    }}
    function formatarTempo(seg) {{
      const m = String(Math.floor(seg / 60)).padStart(2, "0");
      const s = String(seg % 60).padStart(2, "0");
      return m + ":" + s;
    }}
    function toggleTimer() {{
      const btn = document.getElementById("btn-timer");
      const disp = document.getElementById("timer-display");
      if (timerInterval) {{
        clearInterval(timerInterval);
        timerInterval = null;
        if (btn) btn.textContent = "Retomar";
      }} else {{
        timerInterval = setInterval(() => {{
          timerSegundos += 1;
          if (disp) disp.textContent = formatarTempo(timerSegundos);
        }}, 1000);
        if (btn) btn.textContent = "Pausar";
      }}
    }}
    function resetTimer() {{
      if (timerInterval) {{ clearInterval(timerInterval); timerInterval = null; }}
      timerSegundos = 0;
      const disp = document.getElementById("timer-display");
      const btn = document.getElementById("btn-timer");
      if (disp) disp.textContent = "00:00";
      if (btn) btn.textContent = "Iniciar tempo";
    }}

    function carregarLidas() {{
      try {{ return JSON.parse(localStorage.getItem(STORAGE_LIDAS) || "[]"); }}
      catch {{ return []; }}
    }}
    function salvarLidas(lista) {{
      localStorage.setItem(STORAGE_LIDAS, JSON.stringify(lista));
    }}
    function atualizarEstadoLidas() {{
      const lidas = new Set(carregarLidas());
      const idsPagina = new Set(
        [...document.querySelectorAll("[data-article-id]")].map(el => el.getAttribute("data-article-id"))
      );
      const lidasNaPagina = [...lidas].filter(id => idsPagina.has(id)).length;
      document.getElementById("contador-lidas").textContent = lidasNaPagina + " de " + idsPagina.size;
      document.querySelectorAll("[data-article-id]").forEach(el => {{
        const id = el.getAttribute("data-article-id");
        const marcada = lidas.has(id);
        el.classList.toggle("is-read", marcada);
        const btn = el.querySelector(".btn-marcar-lida");
        if (btn) {{
          btn.classList.toggle("done", marcada);
          btn.setAttribute("aria-pressed", marcada ? "true" : "false");
          btn.title = marcada ? "Clique para desmarcar" : "";
          if (btn.classList.contains("btn-read")) {{
            btn.textContent = marcada ? "✓ Lida (clique para desmarcar)" : "Marcar como lida";
          }} else {{
            btn.textContent = marcada ? "✓ Lida" : "Marcar como lida";
          }}
        }}
      }});
    }}
    function toggleLida(btn, id) {{
      const lidas = new Set(carregarLidas());
      if (lidas.has(id)) lidas.delete(id); else lidas.add(id);
      salvarLidas([...lidas]);
      atualizarEstadoLidas();
    }}
    function filtrarEixo(eixo, btn) {{
      document.querySelectorAll(".filter-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      document.querySelectorAll("#grid-analises .analysis-card").forEach(card => {{
        const cEixo = card.getAttribute("data-eixo");
        card.style.display = (eixo === "TODOS" || cEixo === eixo) ? "flex" : "none";
      }});
    }}
    function alternarTema() {{
      const escuro = document.body.classList.toggle("dark");
      localStorage.setItem(STORAGE_TEMA, escuro ? "dark" : "light");
    }}
    if (localStorage.getItem(STORAGE_TEMA) === "dark") {{
      document.body.classList.add("dark");
    }}

    const STORAGE_LAB = "boletim_bacen_lab_aberto_v1";
    const lab = document.getElementById("lab-details");
    if (lab) {{
      if (localStorage.getItem(STORAGE_LAB) === "1") lab.open = true;
      lab.addEventListener("toggle", () => {{
        localStorage.setItem(STORAGE_LAB, lab.open ? "1" : "0");
      }});
      const abrirLabPelaAncora = () => {{
        if (location.hash === "#discursiva") lab.open = true;
      }};
      window.addEventListener("hashchange", abrirLabPelaAncora);
      document.querySelectorAll('a[href="#discursiva"]').forEach(a => {{
        a.addEventListener("click", () => {{ lab.open = true; }});
      }});
      abrirLabPelaAncora();
      window.addEventListener("beforeprint", () => {{ lab.open = true; }});
    }}

    const areaRascunho = document.getElementById("rascunho-discursiva");
    const contadorRascunho = document.getElementById("contador-rascunho");
    if (areaRascunho && contadorRascunho) {{
      const salvo = localStorage.getItem(STORAGE_RASCUNHO);
      if (salvo) areaRascunho.value = salvo;
      const atualizarContador = () => {{
        const palavras = areaRascunho.value.trim() ? areaRascunho.value.trim().split(/\\s+/).length : 0;
        const linhasAprox = Math.max(0, Math.ceil(palavras / 11));
        const minL = parseInt(contadorRascunho.getAttribute("data-min") || "25", 10);
        const maxL = parseInt(contadorRascunho.getAttribute("data-max") || "30", 10);
        let statusFaixa = "";
        if (linhasAprox > 0 && linhasAprox < minL) statusFaixa = " • abaixo da faixa (" + minL + "–" + maxL + ")";
        else if (linhasAprox > maxL) statusFaixa = " • acima do limite (" + maxL + ")";
        else if (linhasAprox >= minL) statusFaixa = " • ✓ na faixa ideal";
        contadorRascunho.textContent = palavras + " palavras (~" + linhasAprox + " linhas" + statusFaixa + ")";
      }};
      atualizarContador();
      areaRascunho.addEventListener("input", () => {{
        localStorage.setItem(STORAGE_RASCUNHO, areaRascunho.value);
        atualizarContador();
      }});
    }}
    // Checklist persistente da discursiva
    const checksSalvos = (() => {{
      try {{ return JSON.parse(localStorage.getItem(STORAGE_CHECKS) || "{{}}"); }}
      catch {{ return {{}}; }}
    }})();
    document.querySelectorAll(".disc-check").forEach(cb => {{
      const k = cb.getAttribute("data-chk");
      if (checksSalvos[k]) cb.checked = true;
      cb.addEventListener("change", () => {{
        checksSalvos[k] = cb.checked;
        localStorage.setItem(STORAGE_CHECKS, JSON.stringify(checksSalvos));
      }});
    }});
    atualizarEstadoLidas();
  </script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Gera o Boletim Econômico Diário para Auditor de Economia e Finanças (BCB)."
    )
    parser.add_argument("--abrir", action="store_true", help="Abre o boletim no navegador padrão após gerar.")
    parser.add_argument(
        "--nova-principal",
        action="store_true",
        help="Força a rotação para outra leitura principal caso já exista edição hoje.",
    )
    args = parser.parse_args()

    EDICOES_DIR.mkdir(parents=True, exist_ok=True)
    agora = datetime.now(FUSO_BRT)
    hoje_str = agora.strftime("%Y-%m-%d")
    historico = carregar_historico()

    if args.nova_principal:
        historico["edicoes"] = [e for e in historico.get("edicoes", []) if e.get("data") != hoje_str]

    print(
        "Coletando 19 fontes abertas (BCB, FGV IBRE, IBGE, IPEA, IFI, BIS, Federal Reserve, Agência Brasil e Poder360)..."
    )
    todos_itens: list[dict] = []
    status_fontes: list[dict] = []

    with ThreadPoolExecutor(max_workers=4) as pool:
        futuros = [pool.submit(coletar_rss, f) for f in FONTES_RSS]
        futuros.append(pool.submit(coletar_blog_ibre, FONTE_BLOG_IBRE))
        futuros.append(pool.submit(coletar_ibge_api, FONTE_IBGE_API))
        for fut in as_completed(futuros):
            itens_f, st = fut.result()
            todos_itens.extend(itens_f)
            status_fontes.append(st)

    status_fontes.sort(key=lambda s: s["nome"])

    vistos_primeira = historico.get("vistos_pela_primeira_vez")
    if not isinstance(vistos_primeira, dict):
        vistos_primeira = {}
    for reg_ant in historico.get("principais_usadas", []) + historico.get("edicoes", []):
        lk = reg_ant.get("link") or reg_ant.get("principal_link") or ""
        dt_reg = reg_ant.get("data") or ""
        if lk and dt_reg and lk not in vistos_primeira:
            vistos_primeira[lk] = dt_reg
    for it in todos_itens:
        if not it.get("tem_data", True) and it.get("link"):
            lk = it["link"]
            if lk not in vistos_primeira:
                vistos_primeira[lk] = hoje_str
            it["visto_em"] = _formatar_iso_curta(vistos_primeira[lk])
    if len(vistos_primeira) > 400:
        chaves_recentes = list(vistos_primeira.keys())[-400:]
        vistos_primeira = {k: vistos_primeira[k] for k in chaves_recentes}
    historico["vistos_pela_primeira_vez"] = vistos_primeira

    principal, analises, notas_diarias = selecionar_conteudo(todos_itens, historico, hoje_str)

    alvos_previa = []
    if principal:
        alvos_previa.append(principal)
    for it in analises:
        if it["fonte_id"] == "fgv_blog_ibre":
            alvos_previa.append(it)
            if len(alvos_previa) >= 4:
                break

    if alvos_previa:
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(enriquecer_previa_aberta, alvos_previa))

    enquadramento = gerar_enquadramento_discursivo(principal)
    ficha_repertorio = construir_ficha_repertorio(
        principal, enquadramento, itens_apoio=analises + notas_diarias
    )
    itens_edicao = ([principal] if principal else []) + analises + notas_diarias
    glossario = extrair_glossario_da_edicao(itens_edicao, limite=6)

    edicoes = historico.get("edicoes", [])
    ja_existe = next((e for e in edicoes if e.get("data") == hoje_str), None)
    if ja_existe:
        numero_edicao = ja_existe.get("numero", len(edicoes))
        ja_existe["atualizado_em"] = agora.isoformat()
        if principal:
            ja_existe["principal_link"] = principal["link"]
            ja_existe["principal_titulo"] = principal["titulo"]
    else:
        numero_edicao = len(edicoes) + 1
        edicoes.append(
            {
                "numero": numero_edicao,
                "data": hoje_str,
                "atualizado_em": agora.isoformat(),
                "principal_link": principal["link"] if principal else "",
                "principal_titulo": principal["titulo"] if principal else "",
            }
        )
    historico["edicoes"] = edicoes

    if principal:
        usadas = historico.get("principais_usadas", [])
        if not any(u.get("link") == principal["link"] for u in usadas):
            usadas.append({"data": hoje_str, "link": principal["link"], "titulo": principal["titulo"]})
        historico["principais_usadas"] = usadas[-90:]

    salvar_historico(historico)

    html_final = renderizar_html(
        agora=agora,
        numero_edicao=numero_edicao,
        hoje_str=hoje_str,
        principal=principal,
        enquadramento=enquadramento,
        ficha_repertorio=ficha_repertorio,
        analises=analises,
        notas_diarias=notas_diarias,
        glossario=glossario,
        edicoes_anteriores=edicoes,
        status_fontes=status_fontes,
    )

    arquivo_dia = EDICOES_DIR / f"boletim_{hoje_str}.html"
    arquivo_dia.write_text(html_final, encoding="utf-8")
    BOLETIM_ATUAL_PATH.write_text(html_final, encoding="utf-8")
    INDEX_HTML_PATH.write_text(html_final, encoding="utf-8")

    ok_count = sum(1 for s in status_fontes if s["ok"])
    print(f"Boletim gerado com sucesso! Fontes OK: {ok_count}/{len(status_fontes)}")
    if principal:
        print(f"Leitura Principal: [{principal['fonte_sigla']}] {principal['titulo']}")
        print(f"Enquadramento Discursivo: {enquadramento['nome']}")
    print(f"Salvo em: {arquivo_dia} e {INDEX_HTML_PATH}")

    if args.abrir:
        webbrowser.open(BOLETIM_ATUAL_PATH.as_uri())

    return 0


if __name__ == "__main__":
    sys.exit(main())
