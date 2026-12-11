import html
import io
import re
import zipfile
import fitz  # PyMuPDF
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


def extrair_pdfs_enviados(lista_uploads):
    """Lê PDFs avulsos e também extrai PDFs de dentro de pastas compactadas (.zip)."""
    pdfs_prontos = []
    for item in lista_uploads:
        nome_lower = item.name.lower()
        if nome_lower.endswith(".pdf"):
            pdfs_prontos.append((item.name, item.read()))
        elif nome_lower.endswith(".zip"):
            try:
                with zipfile.ZipFile(io.BytesIO(item.read())) as zf:
                    for nome_interno in zf.namelist():
                        if nome_interno.lower().endswith(".pdf") and not nome_interno.startswith("__MACOSX"):
                            nome_limpo = nome_interno.split("/")[-1]
                            if nome_limpo:
                                pdfs_prontos.append((nome_limpo, zf.read(nome_interno)))
            except Exception as erro:
                st.error(f"Erro ao abrir o arquivo ZIP '{item.name}': {erro}")
    return pdfs_prontos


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
        termos_brutos = [
            t.strip() for t in re.split(r"[,;]", entrada_termos) if t.strip()
        ]

        todas_variacoes = []
        for t in termos_brutos:
            todas_variacoes.extend(gerar_variacoes_termo(t))
        todas_variacoes = list(dict.fromkeys(todas_variacoes))

        doc_saida = fitz.open()
        paginas_encontradas = 0
        resultados_texto = []

        with st.spinner("Analisando arquivos e aplicando marca-texto..."):
            lista_pdfs = extrair_pdfs_enviados(arquivos_enviados)

            for nome_arquivo, bytes_arquivo in lista_pdfs:
                try:
                    doc_origem = fitz.open(stream=bytes_arquivo, filetype="pdf")

                    for num_pagina in range(len(doc_origem)):
                        pagina = doc_origem[num_pagina]
                        texto_pagina = pagina.get_text("text") or ""

                        areas_destaque = []
                        for variacao in todas_variacoes:
                            ocorrencias = pagina.search_for(variacao)
                            if ocorrencias:
                                areas_destaque.extend(ocorrencias)

                        if areas_destaque:
                            paginas_encontradas += 1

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

                    doc_origem.close()
                except Exception as erro:
                    st.error(f"Erro ao ler '{nome_arquivo}': {erro}")

        if paginas_encontradas == 0:
            st.error("❌ Nenhuma ocorrência encontrada nos arquivos selecionados.")
        else:
            st.success(f"🎉 CONCLUÍDO! {paginas_encontradas} página(s) encontrada(s).")

            buffer_pdf = io.BytesIO()
            doc_saida.save(buffer_pdf)
            doc_saida.close()
            buffer_pdf.seek(0)

            nome_base = "_".join(termos_brutos[:3])
            termo_limpo = re.sub(r'[\\/*?:"<>|]', "_", nome_base)
            st.download_button(
                label="📥 Baixar PDF com Marca-Texto",
                data=buffer_pdf,
                file_name=f"Resultados_{termo_limpo}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True,
            )

            st.divider()
            st.subheader("3. Detalhes encontrados:")
            for item in resultados_texto:
                with st.expander(f"✅ {item['arquivo']} — Página {item['pagina']}"):
                    st.markdown(
                        f'<div style="white-space: pre-wrap; font-family: monospace; font-size: 0.9em; line-height: 1.5;">{item["html"]}</div>',
                        unsafe_allow_html=True,
                    )

