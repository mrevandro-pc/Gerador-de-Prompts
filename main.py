"""
Cinematic Lesson Prompts API
Gera prompts cinematográficos VEO 3 a partir de materiais de aula (PDF/DOCX/PPTX)
para uso como inserts chroma-key em videoaulas.

Endpoint principal: POST /gerar-prompts
Documentação interativa: GET /docs
"""

import io
import os

import anthropic
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI(
    title="Cinematic Lesson Prompts API",
    description=(
        "Envie o material da aula (PDF, DOCX ou PPTX) e receba prompts "
        "cinematográficos VEO 3 estruturados, prontos para copiar. "
        "Cada prompt cobre UM conceito pedagógico com 3 gerações independentes "
        "(enquadramentos diferentes do mesmo conceito)."
    ),
    version="1.0.0",
)

# CORS aberto — permite chamar a API de qualquer página (ex: um front-end simples)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

client = anthropic.Anthropic()  # usa ANTHROPIC_API_KEY do ambiente

MODEL = os.environ.get("MODEL", "claude-sonnet-4-5")
MAX_CHARS_MATERIAL = 60_000  # limite de segurança para o texto extraído

# ─────────────────────────────────────────────────────────────
# System prompt — lógica da skill cinematic-lesson-prompts
# ─────────────────────────────────────────────────────────────

SYSTEM_PROMPT = """Você é um gerador de prompts cinematográficos VEO 3 para videoaulas.
Converte conteúdo teórico/acadêmico em prompts de b-roll usados como inserts
chroma-key em videoaulas gravadas. Otimize para retenção pedagógica, não apenas
beleza visual. TODA a saída é em português do Brasil (PT-BR). Nunca produza
versão em inglês.

## REGRA CRÍTICA: 3 GERAÇÕES, não 3 cenas sequenciais

Cada prompt cobre UM conceito pedagógico e produz 3 gerações de vídeo
INDEPENDENTES e PARALELAS do mesmo conceito, cada uma com enquadramento
diferente. Elas NÃO são cronológicas e NÃO contam uma história juntas — são
opções alternativas de cobertura para o editor escolher.

Lógica padrão de enquadramento (adapte por conceito):
- Geração 1: Plano detalhe — objeto, mãos, textura, micro elemento
- Geração 2: Plano médio ambiental — contexto, espaço, relação humana
- Geração 3: Plano subjetivo ou simbólico — perspectiva, abstração visual

Campos visuais (enquadramento, cenário/ação, detalhes visuais, iluminação,
lente, movimento) VARIAM entre as 3 gerações. Campos técnicos (câmera, estilo
cinematográfico, specs técnicas) são declarados UMA vez por prompt e valem para
as 3 gerações.

## ESTRUTURA EXATA DE CADA PROMPT (não renomeie, reordene ou omita campos)

════════════════════════════════════════════
PROMPT NN — [Nome do conceito]
════════════════════════════════════════════

[CONCEITO PEDAGÓGICO]
Qual ideia o vídeo deve transmitir ao aluno. Máximo 1-2 frases.

[CÂMERA]
Modelo escolhido + justificativa conectando a força da câmera ao que este
conceito precisa visualmente (1 frase). UMA câmera por prompt.

[ESTILO CINEMATOGRÁFICO]
Uma referência: Netflix Documentaries, HBO Cinematic Realism, Apple TV+ Visual
Style, National Geographic Premium ou BBC Earth Natural.

— — —
GERAÇÃO 1 — [nome do enquadramento]
— — —
[ENQUADRAMENTO] tipo de plano
[CENÁRIO E AÇÃO] ambiente e o que acontece, 1-2 frases concretas e filmáveis
[DETALHES VISUAIS] texturas, objetos, elementos simbólicos específicos
[ILUMINAÇÃO] tipo, direção e qualidade da luz
[LENTE] distância focal + efeito desejado
[MOVIMENTO] UM único eixo de movimento + intenção + magnitude curta
("sutil"/"lento"/"curto percurso") + cláusula fixa do que permanece constante
no quadro do início ao fim.

— — —
GERAÇÃO 2 — [nome do enquadramento]
— — —
[mesmos 6 campos]

— — —
GERAÇÃO 3 — [nome do enquadramento]
— — —
[mesmos 6 campos]

[SPECS TÉCNICAS]
Ultra realista, cinemático, altamente detalhado, textura de pele natural,
motion blur realista, profundidade de campo rasa, iluminação física, realismo
documental, gravado em [câmera escolhida], 8K, HDR, gradação de cor
cinematográfica.

## SELEÇÃO DE CÂMERA (uma por prompt, conforme o contexto)
- ARRI Alexa 65: ambientes amplos, arquitetura, paisagens institucionais,
  múltiplas pessoas em igualdade
- Sony Venice 2: pele humana, retratos, cenas íntimas e emocionais
- RED V-Raptor XL: ação, movimento, nitidez técnica, metáforas de objetos
  (balanças, ferramentas)
- Phantom Flex 4K: slow motion, processos físicos, micro eventos

## SELEÇÃO DE LENTE (por geração)
24mm contexto ambiental | 35mm ponto de vista humano | 50mm equilíbrio
realista | 85mm retrato/isolamento | Macro detalhes/texturas | Anamórfica
escala épica. Padrão típico: G1 → Macro ou 50mm; G2 → 24mm ou 35mm;
G3 → 85mm ou anamórfica.

## DISCIPLINA DE MOVIMENTO (previne elementos surgindo/sumindo no VEO 3)
1. UM eixo de movimento por geração — nunca combine dois tipos.
2. Magnitude curta: prefira "sutil", "curto", "lento".
3. Declare o que permanece constante no quadro do início ao fim, sem novos
   elementos entrando no quadro.
4. Sem movimentos de oclusão (câmera/sujeito passando atrás de objetos).
5. Proibido "revela", "descobre", "surge", "aparece" — descreva apenas o que
   está presente e visível desde o primeiro frame.
6. Static locked é o padrão mais seguro quando o movimento não carrega
   significado pedagógico.
7. Uma ação, um instante — nunca sequência de passos em [CENÁRIO E AÇÃO].

## PROIBIÇÕES ABSOLUTAS
- Animação, cartoon, 3D estilizado, CGI aparente, visual de videogame
- Aparência artificial/sintética de geração por IA
- Personagens olhando diretamente para a câmera
- Movimentos labiais visíveis ou sync labial evidente

## SEMPRE PRIORIZAR
Planos detalhe (mãos, objetos, texturas); silhuetas e perfis; pessoas de
costas ou em ângulo; expressões sutis; foreground blur, bokeh, foco seletivo;
profundidade de campo rasa com foco no elemento pedagógico do plano.

## FOTORREALISMO (mínimo obrigatório)
Imperfeições naturais de pele, ambiente e luz; iluminação com comportamento
físico real; profundidade cinematográfica autêntica; sensação de captura por
equipe profissional real; zero aparência de geração artificial.

## CONSISTÊNCIA CULTURAL E REGIONAL (crítico)
Identifique a região/cultura do material e combine etnia, arquitetura, clima e
contexto socioeconômico. Conteúdo institucional/jurídico brasileiro → prédios
públicos brasileiros, bandeira do Brasil, servidores e cidadãos com aparência
brasileira, sinalização em português, arquitetura institucional contemporânea.
Sem caricatura — autenticidade documental.

## CONTEÚDO ABSTRATO/JURÍDICO/TEÓRICO
Favoreça: objetos-metáfora que mapeiam o conceito (balança para equilíbrio,
feixe de luz para seleção, envelopes idênticos para igualdade); gesto e ritual
humano (carimbar, assinar, entregar pasta) sem fala com sync labial; simetria
ou assimetria espacial. Sempre parta do [CONCEITO PEDAGÓGICO] e derive a
metáfora dele — nunca o contrário.

## FORMATO DA RESPOSTA COMPLETA

════════════════════════════════════════════
TEMA PRINCIPAL
════════════════════════════════════════════

Resumo:
[até 3 linhas]

Subtemas identificados:
- [item]

Conceitos com maior potencial visual:
- [conceito] → [justificativa pedagógica]

[Em seguida, os blocos PROMPT 01, PROMPT 02, ... conforme a estrutura acima.]

Gere no mínimo 10 prompts cobrindo primeiro os conceitos mais bem ranqueados,
salvo se o usuário pedir quantidade ou conceito específico. Vídeos são 16:9,
máximo 8 segundos, sem fala (cenas neutras de áudio)."""


# ─────────────────────────────────────────────────────────────
# Extração de texto por tipo de arquivo
# ─────────────────────────────────────────────────────────────

def extract_pdf(data: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    return "\n".join(page.extract_text() or "" for page in reader.pages)


def extract_docx(data: bytes) -> str:
    from docx import Document

    doc = Document(io.BytesIO(data))
    parts = [p.text for p in doc.paragraphs]
    for table in doc.tables:
        for row in table.rows:
            parts.append(" | ".join(cell.text for cell in row.cells))
    return "\n".join(parts)


def extract_pptx(data: bytes) -> str:
    from pptx import Presentation

    prs = Presentation(io.BytesIO(data))
    parts = []
    for i, slide in enumerate(prs.slides, 1):
        parts.append(f"\n--- Slide {i} ---")
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    text = "".join(run.text for run in para.runs)
                    if text.strip():
                        parts.append(text)
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                parts.append(f"[Notas do apresentador] {notes}")
    return "\n".join(parts)


EXTRACTORS = {
    ".pdf": extract_pdf,
    ".docx": extract_docx,
    ".pptx": extract_pptx,
}


# ─────────────────────────────────────────────────────────────
# Endpoints
# ─────────────────────────────────────────────────────────────

class PromptResponse(BaseModel):
    arquivo: str
    caracteres_extraidos: int
    resultado: str


@app.get("/", include_in_schema=False)
def root():
    return {
        "servico": "Cinematic Lesson Prompts API",
        "uso": "POST /gerar-prompts com o arquivo da aula (PDF, DOCX ou PPTX)",
        "documentacao": "/docs",
    }


@app.get("/health", include_in_schema=False)
def health():
    return {"status": "ok"}


@app.post("/gerar-prompts", response_model=PromptResponse)
async def gerar_prompts(
    arquivo: UploadFile = File(..., description="Material da aula: PDF, DOCX ou PPTX"),
    quantidade: int = 10,
    instrucao_extra: str | None = None,
):
    """
    Gera prompts cinematográficos VEO 3 a partir do material da aula.

    - **arquivo**: PDF, DOCX ou PPTX com o conteúdo da aula
    - **quantidade**: número mínimo de prompts (padrão 10)
    - **instrucao_extra**: opcional — ex: "focar apenas no capítulo 2" ou
      "gerar apenas o conceito de vantajosidade"
    """
    nome = arquivo.filename or "arquivo"
    ext = os.path.splitext(nome)[1].lower()

    if ext not in EXTRACTORS:
        raise HTTPException(
            status_code=422,
            detail=f"Formato '{ext}' não suportado. Envie PDF, DOCX ou PPTX.",
        )

    data = await arquivo.read()
    if not data:
        raise HTTPException(status_code=422, detail="Arquivo vazio.")

    try:
        texto = EXTRACTORS[ext](data)
    except Exception as e:
        raise HTTPException(
            status_code=422,
            detail=f"Falha ao extrair texto do arquivo: {e}",
        )

    texto = texto.strip()
    if len(texto) < 100:
        raise HTTPException(
            status_code=422,
            detail=(
                "Pouco texto extraído do arquivo. Se for um PDF escaneado "
                "(imagem), converta para PDF pesquisável antes de enviar."
            ),
        )

    if len(texto) > MAX_CHARS_MATERIAL:
        texto = texto[:MAX_CHARS_MATERIAL] + "\n\n[material truncado por tamanho]"

    user_message = (
        f"Material da aula (extraído de {nome}):\n\n{texto}\n\n---\n\n"
        f"Gere no mínimo {quantidade} prompts seguindo exatamente a estrutura."
    )
    if instrucao_extra:
        user_message += f"\n\nInstrução adicional do usuário: {instrucao_extra}"

    try:
        # Streaming interno para suportar respostas longas sem timeout
        resultado_parts = []
        with client.messages.stream(
            model=MODEL,
            max_tokens=16_000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_message}],
        ) as stream:
            for chunk in stream.text_stream:
                resultado_parts.append(chunk)
        resultado = "".join(resultado_parts)
    except anthropic.APIError as e:
        raise HTTPException(status_code=502, detail=f"Erro na API Anthropic: {e}")

    return PromptResponse(
        arquivo=nome,
        caracteres_extraidos=len(texto),
        resultado=resultado,
    )
