import io
import re
import streamlit as st
from pypdf import PdfReader, PdfWriter

st.set_page_config(page_title="Buscador de PDFs", page_icon="🔎", layout="centered")

st.title("🔎 Buscador de Processos e Textos em PDFs")
st.write("Funciona no **PC, Android e iOS** diretamente pelo navegador.")

arquivos_enviados = st.file_uploader(
    "1. Selecione um ou mais arquivos PDF:",
    type=["pdf"],
    accept_multiple_files=True
)

termo = st.text_input("2. O que deseja procurar? (Ex: número do processo ou palavra-chave)")

if st.button("🔍 Buscar", type="primary", use_container_width=True):
    if not arquivos_enviados:
        st.warning("Selecione pelo menos um arquivo PDF primeiro!")
    elif not termo.strip():
        st.warning("Digite o texto ou número que deseja buscar!")
    else:
        escritor = PdfWriter()
        paginas_encontradas = 0
        resultados_texto = []

        with st.spinner("Analisando arquivos PDF..."):
            for arquivo in arquivos_enviados:
                try:
                    leitor = PdfReader(arquivo)
                    for num_pagina, pagina in enumerate(leitor.pages, start=1):
                        texto = pagina.extract_text() or ""
                        if termo.strip().lower() in texto.lower():
                            paginas_encontradas += 1
                            escritor.add_page(pagina)
                            resultados_texto.append({
                                "arquivo": arquivo.name,
                                "pagina": num_pagina,
                                "conteudo": texto.strip()
                            })
                except Exception as erro:
                    st.error(f"Erro ao ler '{arquivo.name}': {erro}")

        if paginas_encontradas == 0:
            st.error("❌ Nenhuma ocorrência encontrada nos arquivos selecionados.")
        else:
            st.success(f"🎉 CONCLUÍDO! {paginas_encontradas} página(s) encontrada(s).")

            buffer_pdf = io.BytesIO()
            escritor.write(buffer_pdf)
            buffer_pdf.seek(0)

            termo_limpo = re.sub(r'[\\/*?:"<>|]', "_", termo.strip())
            st.download_button(
                label="📥 Baixar PDF com os Resultados",
                data=buffer_pdf,
                file_name=f"Resultados_{termo_limpo}.pdf",
                mime="application/pdf",
                type="primary",
                use_container_width=True
            )

            st.divider()
            st.subheader("3. Detalhes encontrados:")
            for item in resultados_texto:
                with st.expander(f"✅ {item['arquivo']} — Página {item['pagina']}"):
                    st.text(item["conteudo"])
