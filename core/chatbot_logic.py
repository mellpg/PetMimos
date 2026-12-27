from datetime import datetime, timedelta
import html
import json
import logging
import os
import re

from django.conf import settings
from django.utils import timezone
from groq import Groq

logger = logging.getLogger(__name__)

# Modelos ativos do Groq (primário configurável via ambiente + reserva rápida)
GROQ_MODELS = [
    os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
    "openai/gpt-oss-20b",
]
GROQ_CLIENT = None
GROQ_DISPONIVEL = False

if getattr(settings, "GROQ_API_KEY", None):
    try:
        GROQ_CLIENT = Groq(api_key=settings.GROQ_API_KEY, timeout=20.0)
        GROQ_DISPONIVEL = True
        logger.info("Groq configurado com modelo principal %s", GROQ_MODELS[0])
    except Exception:
        GROQ_DISPONIVEL = False
        logger.warning("Groq não pôde ser inicializado.", exc_info=True)
else:
    logger.warning("GROQ_API_KEY não definida; chatbot usará fallback local.")

DIAS_SEMANA_PT = [
    "segunda-feira",
    "terça-feira",
    "quarta-feira",
    "quinta-feira",
    "sexta-feira",
    "sábado",
    "domingo",
]

PALAVRAS_PROIBIDAS = [
    "buceta",
    "caralho",
    "porra",
    "foda",
    "merda",
    "viado",
    "puta",
    "desgraça",
    "filho da puta",
    "vsf",
    "fdp",
    "tnc",
    "pqp",
]

PALAVRAS_FORA_ESCOPO = [
    "política",
    "politica",
    "eleição",
    "presidente",
    "futebol",
]

SERVICOS_VALIDOS = {"banho", "consulta", "hotel"}
PORTES_VALIDOS = {
    "pequeno": "Pequeno",
    "medio": "Médio",
    "médio": "Médio",
    "grande": "Grande",
}

TAG_AGENDAR_RE = re.compile(r"\[\[AGENDAR:(\{.*?\})\]\]", re.DOTALL)
SERVICO_RE = r"(?:banho|consulta|hotel)"
NOME_AGENDAMENTO_RE = re.compile(
    rf"\b{SERVICO_RE}(?:\s*,\s*{SERVICO_RE})*\s*,\s*"
    r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ\s]*?)\s*,",
    re.IGNORECASE,
)


def _contem_termo(texto_lower, termos):
    for termo in termos:
        pattern = r"\b" + re.escape(termo) + r"\b"
        if re.search(pattern, texto_lower):
            return True
    return False


def _extrair_dados_agendamento_local(texto):
    if not texto:
        return None

    servico_match = re.search(r"\b(banho|consulta|hotel)\b", texto, re.IGNORECASE)
    nome_match = NOME_AGENDAMENTO_RE.search(texto)
    data_match = re.search(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{4})\b", texto)
    hora_match = re.search(r"\b(\d{1,2})(?:h|:(\d{2}))\b", texto, re.IGNORECASE)
    porte_match = re.search(r"\b(pequeno|médio|medio|grande)\b", texto, re.IGNORECASE)

    if not all((servico_match, nome_match, data_match, hora_match, porte_match)):
        return None

    hora = hora_match.group(1).zfill(2)
    minutos = hora_match.group(2) or "00"
    return {
        "servico": servico_match.group(1).lower(),
        "pet_nome": nome_match.group(1).strip(),
        "data": data_match.group(1),
        "hora": f"{hora}:{minutos}",
        "porte": PORTES_VALIDOS[porte_match.group(1).lower()],
        "data_fim": None,
    }


def _formatar_produtos_banco():
    try:
        from .models import Product

        produtos = list(
            Product.objects.all().order_by("name").values(
                "name", "price", "stock_quantity"
            )[:30]
        )
        if not produtos:
            return "Nenhum produto cadastrado no banco no momento."
        linhas = []
        for p in produtos:
            status = (
                f"{p['stock_quantity']} em estoque"
                if p["stock_quantity"] > 0
                else "esgotado"
            )
            linhas.append(f"- {p['name']}: R$ {p['price']} ({status})")
        return "\n".join(linhas)
    except Exception:
        logger.debug("Não foi possível consultar produtos para contexto do chatbot.")
        return "Catálogo indisponível no momento."


def _formatar_pets_usuario(user):
    if not user or not getattr(user, "is_authenticated", False):
        return "Visitante não autenticado."
    nome = user.first_name or user.username
    try:
        from .models import Pet

        pets = list(Pet.objects.filter(user=user).values("name", "species")[:10])
        if not pets:
            return f"Cliente: {nome} (nenhum pet cadastrado ainda)."
        lista = ", ".join(f"{p['name']} ({p['species']})" for p in pets)
        return f"Cliente: {nome}. Pets cadastrados: {lista}."
    except Exception:
        return f"Cliente: {nome}."


def _build_system_prompt(user=None):
    agora = timezone.localtime()
    dia_semana = DIAS_SEMANA_PT[agora.weekday()]
    produtos_txt = _formatar_produtos_banco()
    cliente_txt = _formatar_pets_usuario(user)

    return f"""Você é o assistente virtual da PetMimos, um petshop e clínica veterinária em São Paulo.
Converse de forma natural, calorosa, objetiva e inteligente, em português do Brasil.

DATA E HORA ATUAIS:
- Agora: {agora.strftime('%d/%m/%Y %H:%M')} ({dia_semana})
- Amanhã: {(agora + timedelta(days=1)).strftime('%d/%m/%Y')}

CONTEXTO DO CLIENTE:
- {cliente_txt}

INFORMAÇÕES DA PETMIMOS:
- Endereço: Av. das Palmeiras, 450 — Vila Pet, São Paulo - SP
- Horário: Petshop Seg–Sáb 8h–19h | Clínica Veterinária 24h
- Contato / WhatsApp: (11) 99999-9999 | contato@petmimos.com.br

SERVIÇOS E VALORES:
- Banho e Tosa: R$ 45,00 (Pequeno) | R$ 60,00 (Médio) | R$ 80,00 (Grande)
- Consulta Veterinária 24h: R$ 120,00 (valor fixo)
- Hotel & Creche (diária): R$ 80,00 (Pequeno) | R$ 100,00 (Médio) | R$ 130,00 (Grande)

PROMOÇÕES:
- 10% de desconto na primeira consulta
- Pacote de 5 banhos: pague 4
- Hotel: 10% de desconto para 5 ou mais diárias

PRODUTOS DISPONÍVEIS NO BANCO (USE APENAS ESTES DADOS REAIS):
{produtos_txt}

REGRAS DE RESPOSTA:
1. Entenda exatamente o que o usuário pediu e responda diretamente, sem frases robóticas ou genéricas.
2. Nunca invente preços, descontos ou produtos fora das listas acima. Se um produto não estiver listado, avise com transparência e ofereça alternativas.
3. Para perguntas de saúde/cuidados básicos com pets, dê orientações práticas e seguras; em sinais de alerta (sangramento, apatia grave, vômito persistente, falta de ar, intoxicação), recomende levar imediatamente à clínica 24h.
4. Para assuntos fora do universo pet/PetMimos (ex.: política, futebol, programação), recuse educadamente e traga a conversa de volta aos pets.
5. Não use markdown com asteriscos (** ou *). Escreva texto limpo e fácil de ler, com parágrafos curtos e poucos emojis (1 a 3 por resposta).
6. Se o cliente quiser agendar um serviço, colete somente os dados que ainda faltam (não pergunte de novo o que ele já disse):
   - Banho ("banho"): nome do pet, data, horário e porte (Pequeno, Médio ou Grande).
   - Consulta ("consulta"): nome do pet, data e horário (porte padrão Médio se não informado).
   - Hotel ("hotel"): nome do pet, data de entrada, data de saída (opcional) e porte (Pequeno, Médio ou Grande).
7. Assim que TODOS os dados obrigatórios estiverem claros (ou quando o cliente confirmar os dados do resumo), NÃO diga que já está agendado nem confirmado ainda — apresente um resumo curto, diga para clicar no botão "Confirmar Agendamento" abaixo para finalizar e adicione EXATAMENTE no final da resposta a tag:
[[AGENDAR:{{"servico":"banho|consulta|hotel","pet_nome":"Nome","data":"DD/MM/YYYY","hora":"HH:MM","porte":"Pequeno|Médio|Grande","data_fim":null}}]]
   Use essa tag APENAS quando tiver nome real do pet, serviço válido, data em DD/MM/YYYY, hora em HH:MM e porte válido. Caso falte algum dado, pergunte antes sem emitir a tag.
"""


def _gerar_botoes_confirmacao(dados):
    dados_json = json.dumps(dados, ensure_ascii=False).replace("'", "&#39;")
    return (
        '\n<div class="quick-replies">'
        f'<button type="button" class="quick-reply-btn confirmar-btn" data-dados=\'{dados_json}\'>'
        '<i class="bi bi-check-circle-fill"></i> Confirmar Agendamento'
        "</button>"
        '<button type="button" class="quick-reply-btn cancelar-btn">'
        '<i class="bi bi-x-circle-fill"></i> Cancelar'
        "</button>"
        "</div>"
    )


def _limpar_e_formatar_resposta(raw_text):
    texto = (raw_text or "").strip()
    agendamento = None

    match = TAG_AGENDAR_RE.search(texto)
    if match:
        bloco_json = match.group(1)
        texto = TAG_AGENDAR_RE.sub("", texto).strip()
        try:
            dados = json.loads(bloco_json)
            servico = str(dados.get("servico") or "").strip().lower()
            pet_nome = str(dados.get("pet_nome") or "").strip()
            data_str = str(dados.get("data") or "").strip()
            hora_str = str(dados.get("hora") or "14:00").strip()
            porte_raw = str(dados.get("porte") or "Médio").strip().lower()
            porte = PORTES_VALIDOS.get(porte_raw, "Médio")
            data_fim = dados.get("data_fim")

            if servico in SERVICOS_VALIDOS and pet_nome and data_str:
                agendamento = {
                    "servico": servico,
                    "pet_nome": pet_nome[:50],
                    "data": data_str,
                    "hora": hora_str,
                    "porte": porte,
                    "data_fim": str(data_fim).strip() if data_fim else None,
                }
        except (json.JSONDecodeError, TypeError, ValueError):
            logger.warning("Tag AGENDAR inválida retornada pelo modelo.")

    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL).strip()
    texto = texto.replace("**", "").replace("*", "")
    texto_seguro = html.escape(texto)

    if agendamento:
        texto_seguro += _gerar_botoes_confirmacao(agendamento)

    return texto_seguro


def _sanitizar_historico(conversation_history):
    mensagens = []
    for msg in (conversation_history or [])[-12:]:
        if not isinstance(msg, dict):
            continue
        role = "user" if msg.get("role") == "user" else "assistant"
        content = str(msg.get("content") or "")
        # Remove botões HTML antigos antes de enviar para o modelo
        content = re.sub(r"<div class=\"quick-replies\">.*?</div>", "", content, flags=re.DOTALL)
        content = html.unescape(content).strip()
        if content:
            mensagens.append({"role": role, "content": content[:2000]})
    return mensagens


def _fallback_local(user_message):
    msg = (user_message or "").lower().strip()
    if any(p in msg for p in ("preço", "preco", "valor", "quanto custa")):
        return (
            "Nossos valores de referência são:\n"
            "• Banho e Tosa: R$ 45 (P), R$ 60 (M) ou R$ 80 (G)\n"
            "• Consulta Veterinária 24h: R$ 120\n"
            "• Hotel & Creche: R$ 80 (P), R$ 100 (M) ou R$ 130 (G) a diária.\n\n"
            "Qual serviço você gostaria de consultar ou agendar?"
        )
    if any(p in msg for p in ("endereço", "endereco", "onde fica", "localização", "localizacao", "horário", "horario")):
        return (
            "A PetMimos fica na Av. das Palmeiras, 450 — Vila Pet, São Paulo - SP.\n"
            "Horário: Petshop Seg–Sáb 8h–19h | Clínica Veterinária 24h.\n"
            "WhatsApp: (11) 99999-9999."
        )
    if any(p in msg for p in ("banho", "tosa", "consulta", "hotel", "agendar", "marcar")):
        return (
            "Posso ajudar com o agendamento! Me informe o serviço (banho, consulta ou hotel), "
            "o nome do pet, a data, o horário e o porte (pequeno, médio ou grande)."
        )
    return (
        "Estou temporariamente em modo offline, mas ainda posso informar preços, endereço, "
        "horários e te ajudar a agendar banho, consulta ou hotel. Como posso ajudar?"
    )


def get_chatbot_response(user_message, conversation_history=None, user=None):
    texto_usuario = (user_message or "").strip()
    msg_lower = texto_usuario.lower()

    if _contem_termo(msg_lower, PALAVRAS_PROIBIDAS):
        return (
            "Desculpe, não consigo responder a esse tipo de mensagem. "
            "Estou aqui para ajudar com cuidados, produtos e serviços da PetMimos. "
            "Como posso ajudar você e seu pet hoje?"
        )

    if _contem_termo(msg_lower, PALAVRAS_FORA_ESCOPO):
        return (
            "Eu sou focado em pets, produtos e serviços da PetMimos, então não consigo "
            "ajudar com esse assunto. Precisa de alguma orientação ou agendamento para o seu pet?"
        )

    dados_agendamento = _extrair_dados_agendamento_local(texto_usuario)
    if dados_agendamento:
        resumo = (
            f"Resumo do agendamento: {dados_agendamento['servico'].capitalize()} "
            f"para {dados_agendamento['pet_nome']} em {dados_agendamento['data']} "
            f"às {dados_agendamento['hora']}, porte "
            f"{dados_agendamento['porte']}. "
            "Clique em Confirmar Agendamento abaixo para finalizar."
        )
        tag = json.dumps(dados_agendamento, ensure_ascii=False)
        return _limpar_e_formatar_resposta(f"{resumo} [[AGENDAR:{tag}]]")

    if GROQ_DISPONIVEL and GROQ_CLIENT is not None:
        mensagens = [{"role": "system", "content": _build_system_prompt(user=user)}]
        mensagens.extend(_sanitizar_historico(conversation_history))
        mensagens.append({"role": "user", "content": texto_usuario[:2000]})

        for model_name in GROQ_MODELS:
            try:
                completion = GROQ_CLIENT.chat.completions.create(
                    model=model_name,
                    messages=mensagens,
                    temperature=0.5,
                    max_tokens=700,
                    top_p=0.9,
                    stream=False,
                )
                content = completion.choices[0].message.content or ""
                if content.strip():
                    return _limpar_e_formatar_resposta(content)
            except Exception:
                logger.warning(
                    "Falha ao consultar modelo Groq %s; tentando próximo.",
                    model_name,
                    exc_info=True,
                )

    return _fallback_local(texto_usuario)
