# 🔎 LEAL BuscadorPDF

Aplicativo web multiplataforma desenvolvido em Python para localizar processos, palavras-chave e trechos específicos dentro de múltiplos arquivos PDF simultaneamente, gerando um novo PDF consolidado apenas com as páginas encontradas.

🌐 **Acesse o aplicativo online (PC, Android e iOS):**  
👉 **[https://streamlit.app](https://streamlit.app)**

---

## ✨ Funcionalidades

* **Busca em Lote:** Analisa dezenas de arquivos PDF de uma única vez.
* **Multiplataforma:** Funciona diretamente pelo navegador no Windows, Mac, Linux, Android e iPhone (iOS), sem necessidade de instalação.
* **Extração Automática:** Reúne todas as páginas onde o termo foi encontrado e gera um novo arquivo `.pdf` pronto para download.
* **Pré-visualização Rápida:** Exibe na tela o nome do arquivo, o número da página e o texto completo encontrado.
* **Privacidade:** Os arquivos enviados são processados apenas em memória durante a sessão e não ficam armazenados no servidor.

---

## 📱 Como usar no Celular como Aplicativo

1. Abra o link **[leal-buscadorpdf.streamlit.app](https://streamlit.app)** no navegador do seu celular (**Chrome** no Android ou **Safari** no iPhone).
2. Abra o menu do navegador (**⋮** no Android ou ícone **Compartilhar** no iOS).
3. Selecione **Adicionar à tela inicial**.

---

## 🛠️ Tecnologias Utilizadas

* **[Python](https://python.org)** — Linguagem principal do projeto.
* **[Streamlit](https://streamlit.io)** — Criação da interface web responsiva e hospedagem em nuvem.
* **[pypdf](https://pypi.org)** — Leitura, extração de texto e criação de novos documentos PDF.

---

## 💻 Como rodar localmente no PC

Caso deseje executar o projeto diretamente na sua máquina:

```bash
# 1. Clone este repositório
git clone https://github.com

# 2. Acesse a pasta do projeto
cd Buscador-pdf

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Inicie o aplicativo
streamlit run Meu_buscador.py
```

---

Desenvolvido por **Luis Leal** (`lpcb105`).
