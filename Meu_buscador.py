import gc
import html
import io
import re
import zipfile
import pymupdf  # Substitui o antigo 'import fitz'
import streamlit as st

st.set_page_config(page_title="Buscador de PDFs", page_icon="🔎", layout="centered")

st.title("🔎 Buscador de Processos e Textos em PDFs")
st.write("Funciona no **PC, Android e iOS** diretamente pelo navegador.")


def limpar_marca_dagua(texto_bruto):
    linhas = texto_bruto.splitlines()
    linhas_limpas = []
    for linha in linhas:
        linha_strip = linha.strip()
        if re.fullmatch(r"\d{11}", linha_strip):
            continue
        if not linhas_limpas or linha_strip != linhas_limpas[-1]:
            linhas_limpas.append(linha_strip)
    return "\n".join(linhas_limpas).strip()


def gerar_variacoes_termo(termo_individual):
    termo_limpo = termo_individual.strip()
    variacoes = {termo_limpo}

    if re.fullmatch(r"[\d.]+", termo_limpo) and any(c.isdigit() for c in termo_limpo):
        apenas_digitos = termo_limpo.replace(".", "")
        variacoes.add(apenas_digitos)

        if len(apenas_digitos) > 3:
            partes = []
            s = apenas_digitos
            while len(s) > 3:
                partes.append(s[-3:])
                s = s[:-3]
            partes.append(s)
            com_pontos = ".".join(reversed(partes))
            variacoes.add(com_pontos)

    return list(variacoes)


def destacar_texto_html(texto, lista_variacoes):
    texto_seguro = html.escape(texto)
    variacoes_ordenadas = sorted(lista_variacoes, key=len, reverse=True)
    padrao = "|".join(re.escape(html.escape(v)) for v in variacoes_ordenadas if v)
    if not padrao:
        return texto_seguro

    texto_destacado = re.sub(
        f"({padrao})",
        r'<mark style="background-color: #fff176; color: #000000; padding: 1px 3px; border-radius: 3px; font-weight: bold;">\1</mark>',
        texto_seguro,
        flags=re.IGNORECASE,
    )
    return texto_destacado


def iterar_pdfs_enviados(lista_uploads):
    """Gerador (yield): processa um PDF por vez sem acumular todos na memória RAM."""
    for item in lista_uploads:
        nome_lower = item.name.lower()
        item.seek(0)
        if nome_lower.endswith(".pdf"):
            yield item.name, item.read()
        elif nome_lower.endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(item.read())) as zf:
                    for nome_interno in zf.namelist():
                        if nome_interno.lower().endswith(".pdf") and not nome_interno.startswith("__MACOSX"):
                            nome_limpo = nome_interno.split("/")[-1]
                            if nome_limpo:
                                yield nome_limpo, zf.read(nome_interno)
            except Exception as erro:
                st.error(f"Erro ao abrir o arquivo ZIP '{item.name}': {erro}")


# Inicializa o estado da sessão para permitir paginação sem perder a busca
if "resultados_busca" not in st.session_state:
    st.session_state.resultados_busca = None
if "pdf_final_bytes" not in st.session_state:
    st.session_state.pdf_final_bytes = None
if "nome_arquivo_saida" not in st.session_state:
    st.session_state.nome_arquivo_saida = "Resultados.pdf"
if "pagina_atual" not in st.session_state:
    st.session_state.pagina_atual = 1


arquivos_enviados = st.file_uploader(
    "1. Selecione um ou mais arquivos PDF (ou uma pasta compactada em .ZIP):",
    type=["pdf", "zip"],
    accept_multiple_files=True,
)

entrada_termos = st.text_input(
    "2. O que deseja procurar? (Para buscar vários termos, separe por vírgula)",
    placeholder="Digite sua busca",
)

if st.button("🔍 Buscar", type="primary", use_container_width=True):
    if not arquivos_enviados:
        st.warning("Selecione pelo menos um arquivo PDF ou ZIP primeiro!")
    elif not entrada_termos.strip():
        st.warning("Digite pelo menos um texto ou número que deseja buscar!")
    else:
        # Limpa resultados anteriores da memória antes de começar nova busca
        st.session_state.resultados_busca = None
        st.session_state.pdf_final_bytes = None
        st.session_state.pagina_atual = 1
        gc.collect()

        termos_brutos = [
            t.strip() for t in re.split(r"[,;]", entrada_termos) if t.strip()
        ]

        todas_variacoes = []
        for t in termos_brutos:
            todas_variacoes.extend(gerar_variacoes_termo(t))
        todas_variacoes = list(dict.fromkeys(todas_variacoes))

        doc_saida = pymupdf.open()
        resultados_texto = []

        with st.spinner("Analisando arquivos e aplicando marca-texto..."):
            for nome_arquivo, bytes_arquivo in iterar_pdfs_enviados(arquivos_enviados):
                try:
                    with pymupdf.open(stream=bytes_arquivo, filetype="pdf") as doc_origem:
                        for num_pagina in range(len(doc_origem)):
                            pagina = doc_origem[num_pagina]
                            texto_pagina = pagina.get_text("text") or ""

                            # Filtro rápido em Python antes de chamar o motor gráfico search_for
                            if not any(v.lower() in texto_pagina.lower() for v in todas_variacoes):
                                continue

                            areas_destaque = []
                            for variacao in todas_variacoes:
                                ocorrencias = pagina.search_for(variacao)
                                if ocorrencias:
                                    areas_destaque.extend(ocorrencias)

                            if areas_destaque:
                                for rect in areas_destaque:
                                    annot = pagina.add_highlight_annot(rect)
                                    annot.set_colors(stroke=(1, 1, 0))
                                    annot.update()

                                doc_saida.insert_pdf(
                                    doc_origem, from_page=num_pagina, to_page=num_pagina
                                )

                                texto_limpo = limpar_marca_dagua(texto_pagina)
                                texto_html = destacar_texto_html(texto_limpo, todas_variacoes)

                                resultados_texto.append(
                                    {
                                        "arquivo": nome_arquivo,
                                        "pagina": num_pagina + 1,
                                        "html": texto_html,
                                    }
                                )
                except Exception as erro:
                    st.error(f"Erro ao ler '{nome_arquivo}': {erro}")
                finally:
                    # Libera os bytes do PDF atual da memória imediatamente
                    del bytes_arquivo
                    gc.collect()

        if not resultados_texto:
            doc_saida.close()
            st.error("❌ Nenhuma ocorrência encontrada nos arquivos selecionados.")
        else:
            # Salva o PDF com compressão (deflate/garbage) para ocupar bem menos RAM
            pdf_bytes = doc_saida.tobytes(garbage=4, deflate=True)
            doc_saida.close()
            gc.collect()

            nome_base = "_".join(termos_brutos[:3])
            termo_limpo = re.sub(r'[\\/*?:"<>|]', "_", nome_base)

            st.session_state.resultados_busca = resultados_texto
            st.session_state.pdf_final_bytes = pdf_bytes
            st.session_state.nome_arquivo_saida = f"Resultados_{termo_limpo}.pdf"


# Exibição dos resultados com paginação (evita travar a tela com 400+ itens)
if st.session_state.resultados_busca:
    resultados = st.session_state.resultados_busca
    total_paginas_achadas = len(resultados)

    st.success(f"🎉 CONCLUÍDO! {total_paginas_achadas} página(s) encontrada(s).")

    st.download_button(
        label="📥 Baixar PDF com Marca-Texto",
        data=st.session_state.pdf_final_bytes,
        file_name=st.session_state.nome_arquivo_saida,
        mime="application/pdf",
        type="primary",
        use_container_width=True,
    )

    st.divider()
    st.subheader("3. Detalhes encontrados:")

    itens_por_pagina = 20
    total_blocos = (total_paginas_achadas - 1) // itens_por_pagina + 1

    if total_blocos > 1:
        st.session_state.pagina_atual = st.number_input(
            f"Página de resultados (1 a {total_blocos} — exibindo {itens_por_pagina} por vez):",
            min_value=1,
            max_value=total_blocos,
            value=st.session_state.pagina_atual,
            step=1,
        )

    inicio = (st.session_state.pagina_atual - 1) * itens_por_pagina
    fim = inicio + itens_por_pagina

    for item in resultados[inicio:fim]:
        with st.expander(f"✅ {item['arquivo']} — Página {item['pagina']}"):
            st.markdown(
                f'<div style="white-space: pre-wrap; font-family: monospace; font-size: 0.9em; line-height: 1.5;">{item["html"]}</div>',
                unsafe_allow_html=True,
            )


