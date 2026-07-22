# Cinematic Lesson Prompts API

API que transforma material de aula (PDF, DOCX ou PPTX) em prompts cinematográficos VEO 3, estruturados para uso como inserts chroma-key em videoaulas. Cada prompt cobre um conceito pedagógico com 3 gerações independentes (enquadramentos diferentes do mesmo conceito), saída 100% em PT-BR, com toda a disciplina de movimento e as regras de fotorrealismo do fluxo original embutidas no servidor.

## Como funciona

```
POST /gerar-prompts        → envia o arquivo, recebe os prompts
GET  /docs                 → documentação interativa (Swagger) — é aqui que os colegas usam
GET  /health               → verificação simples de status
```

Parâmetros do `POST /gerar-prompts`:

| Parâmetro | Tipo | Descrição |
|---|---|---|
| `arquivo` | file | PDF, DOCX ou PPTX da aula (obrigatório) |
| `quantidade` | int | Mínimo de prompts a gerar (padrão: 10) |
| `instrucao_extra` | string | Opcional — ex: "focar apenas no capítulo 2" |

A resposta é um JSON com o texto completo dos prompts no campo `resultado`, pronto para copiar e colar no VEO 3.

## Rodar localmente

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sua-chave-aqui
uvicorn main:app --reload
```

Abra http://localhost:8000/docs, clique em `POST /gerar-prompts` → "Try it out" → escolha o arquivo → "Execute".

## Deploy no Railway (recomendado)

1. Crie um repositório no GitHub com estes arquivos (`main.py`, `requirements.txt`, `Procfile`).
2. Em https://railway.app → **New Project** → **Deploy from GitHub repo** → selecione o repositório.
3. No painel do serviço, aba **Variables**, adicione:
   - `ANTHROPIC_API_KEY` = sua chave da Anthropic (crie em https://console.anthropic.com)
4. Aba **Settings** → **Networking** → **Generate Domain** para obter a URL pública.
5. Pronto. Envie aos colegas o link `https://SEU-DOMINIO.up.railway.app/docs`.

O Railway detecta Python automaticamente e usa o `Procfile` para iniciar o servidor.

## Como os colegas usam (sem saber programar)

1. Abrem o link `/docs` que você enviou.
2. Clicam em **POST /gerar-prompts** → **Try it out**.
3. Escolhem o arquivo da aula e clicam em **Execute**.
4. Copiam o conteúdo do campo `resultado` na resposta.

Quem preferir linha de comando:

```bash
curl -X POST "https://SEU-DOMINIO.up.railway.app/gerar-prompts" \
  -F "arquivo=@aula-licitacoes.pdf" \
  -F "quantidade=10"
```

## Custos e avisos

- **Cada chamada consome créditos da SUA chave Anthropic.** Uma aula típica custa centavos de dólar por geração (Sonnet), mas o gasto é seu — acompanhe em console.anthropic.com → Usage.
- A API está **aberta** (sem autenticação): qualquer pessoa com o link pode usá-la. Evite divulgar a URL publicamente. Se quiser adicionar controle depois, um token simples via header resolve — me peça que eu adapto.
- PDFs escaneados (imagem, sem texto selecionável) não funcionam — converta para PDF pesquisável antes.
- O modelo usado é configurável pela variável de ambiente `MODEL` (padrão: `claude-sonnet-4-5`).

## Estrutura dos arquivos

```
main.py            → servidor FastAPI + lógica da skill embutida no system prompt
requirements.txt   → dependências Python
Procfile           → comando de inicialização (Railway/Render/Heroku)
```
