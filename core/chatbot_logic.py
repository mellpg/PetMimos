# core/chatbot_logic.py
from django.conf import settings
import random
import re
from datetime import datetime, timedelta
import json
from groq import Groq  # Adicione esta importação

# ============================================================
# CONFIGURAÇÃO DO GROQ
# ============================================================
try:
    # Inicializa o cliente Groq
    GROQ_CLIENT = Groq(api_key=settings.GROQ_API_KEY)  # Adicione GROQ_API_KEY no settings.py
    MODELO_GROQ = "llama3-70b-8192"  # ou "mixtral-8x7b-32768", "gemma2-9b-it"
    
    GROQ_DISPONIVEL = True
    print(f"✅ Groq configurado com: {MODELO_GROQ}")
except Exception as e:
    GROQ_DISPONIVEL = False
    print(f"⚠️ Groq não disponível: {e}")

# ============================================================
# CONTEXTO DA PETMIMOS
# ============================================================
PETMIMOS_CONTEXT = """
Você é o assistente virtual da PetMimos, um petshop especializado em cuidado animal.

SOBRE A PETMIMOS:
- Nome: PetMimos
- Fundação: 2014
- Missão: Oferecer amor e cuidado para pets
- Localização: Av. dos Pets, 123 — Bairro dos Mimos, São Paulo - SP
- Horário: Petshop Seg-Sáb 8h-19h | Clínica Veterinária 24h
- Contato: (11) 99999-9999 | atendimento@petmimos.com.br
- WhatsApp: (11) 99999-9999

SERVIÇOS OFERECIDOS:
1. Banho e Tosa: R$ 45 (pequeno) / R$ 60 (médio) / R$ 80 (grande)
2. Clínica Veterinária 24h: Consulta R$ 120
3. Hotel e Creche: Diária R$ 80 (pequeno) / R$ 100 (médio) / R$ 130 (grande)
4. Produtos: Rações, brinquedos, acessórios, farmácia

PROMOÇÕES ATUAIS:
- 10% na primeira consulta
- Pacote de 5 banhos: pague 4
- Hotel: 10% desconto para 5+ dias

REGRAS DE COMPORTAMENTO:
- Seja educado, atencioso e use emojis (🐾, 🐶, 🐱, ❤️)
- Se o usuário quiser agendar, peça: nome do pet, serviço, data e horário
- Se perguntar sobre política, futebol ou coisas fora do contexto, diga que não pode ajudar
- SEMPRE finalize com uma pergunta
- NUNCA use linguagem ofensiva
- NUNCA use asteriscos (*) ou formatação markdown nas respostas
- Seja direto, claro e mantenha o tom amigável
"""

# ============================================================
# PALAVRAS PROIBIDAS (BLOQUEADAS)
# ============================================================
PALAVRAS_PROIBIDAS = [
    'política', 'politica', 'eleição', 'presidente', 'governo', 'futebol',
    'guerra', 'exército', 'bomba', 'arma', 'sexo', 'porn', 'droga',
    'buceta', 'caralho', 'porra', 'foda', 'merda', 'viado', 'puta',
    'desgraça', 'filho da puta', 'vsf', 'fdp', 'tnc', 'pqp'
]

# ============================================================
# PALAVRAS QUE NÃO SÃO NOMES DE PET
# ============================================================
PALAVRAS_IGNORAR = [
    'banho', 'tosa', 'consulta', 'hotel', 'agendar', 'marcar', 'reservar',
    'data', 'horário', 'horario', 'porte', 'pequeno', 'medio', 'médio', 'grande',
    'quero', 'quer', 'queria', 'gostaria', 'preciso', 'vou', 'ir', 'levar',
    'meu', 'minha', 'seu', 'sua', 'para', 'com', 'por', 'em', 'de', 'do', 'da',
    'pet', 'nome', 'chama', 'chamo', 'chamado', 'chamada', 'hoje', 'amanhã', 'amanha',
    'depois', 'tarde', 'noite', 'manhã', 'manha', 'urgente', 'emergência', 'emergencia',
    'cachorro', 'gato', 'cão', 'gata', 'filhote', 'idoso', 'doente',
]

def extrair_informacoes(texto):
    msg = texto.lower().strip()
    info = {
        'pet_nome': None,
        'data': None,
        'hora': None,
        'porte': None,
        'servico': None,
        'confirmado': False,
        'data_fim': None
    }
    
    # 🔥 PALAVRAS QUE NUNCA PODEM SER NOME DE PET
    palavras_proibidas_nome = [
        'banho', 'tosa', 'consulta', 'hotel', 'agendar', 'marcar', 'reservar',
        'data', 'horário', 'horario', 'porte', 'pequeno', 'medio', 'médio', 'grande',
        'quero', 'quer', 'queria', 'gostaria', 'preciso', 'vou', 'ir', 'levar',
        'meu', 'minha', 'seu', 'sua', 'para', 'com', 'por', 'em', 'de', 'do', 'da',
        'pet', 'nome', 'chama', 'chamo', 'chamado', 'chamada', 'hoje', 'amanhã', 'amanha',
        'depois', 'tarde', 'noite', 'manhã', 'manha', 'urgente', 'emergência', 'emergencia',
        'cachorro', 'gato', 'cão', 'gata', 'filhote', 'idoso', 'doente',
        'veterinária', 'veterinaria', 'veterinario', 'veterinário',
        'médica', 'medica', 'médico', 'medico',
        'consultar', 'marcacao', 'marcação', 'reservar', 'hospedagem',
        'diária', 'daycare', 'estética', 'higiene', 'lavar', 'limpar',
        'problema', 'dor', 'sintoma', 'sintomas', 'tratamento'
    ]
    
    # 🔥 NOME DO PET - IGNORA PALAVRAS PROIBIDAS
    palavras = texto.split()
    for palavra in palavras:
        palavra_limpa = re.sub(r'[.,!?;:]', '', palavra)
        # Só aceita se NÃO estiver na lista de palavras proibidas
        if len(palavra_limpa) > 2 and palavra_limpa.lower() not in palavras_proibidas_nome:
            # Se a palavra começa com maiúscula ou é a última palavra da frase
            if palavra_limpa[0].isupper() or palavra == palavras[-1]:
                info['pet_nome'] = palavra_limpa.capitalize()
                break
    
    # 🔥 Se ainda não encontrou, tenta procurar após "Pet:" ou "Nome:"
    padrao_pet = re.search(r'(?:pet|nome)[:\s]+([A-Za-zÀ-ÖØ-öø-ÿ]+)', texto, re.IGNORECASE)
    if padrao_pet and not info['pet_nome']:
        nome_capturado = padrao_pet.group(1)
        if nome_capturado.lower() not in palavras_proibidas_nome:
            info['pet_nome'] = nome_capturado.capitalize()
    
    # 🔥 DATAS - múltiplos formatos
    padroes_data = [
        r'(\d{2}[/-]\d{2}[/-]\d{4})',  # 23/07/2026
        r'(\d{2}[/-]\d{2})',           # 23/07
        r'(\d{4}[/-]\d{2}[/-]\d{2})',  # 2026-07-23
    ]
    for padrao in padroes_data:
        match = re.search(padrao, msg)
        if match:
            info['data'] = match.group(1)
            break
    
    if 'hoje' in msg:
        info['data'] = datetime.now().strftime('%d/%m/%Y')
    elif 'amanhã' in msg or 'amanha' in msg:
        info['data'] = (datetime.now() + timedelta(days=1)).strftime('%d/%m/%Y')
    elif 'depois de amanhã' in msg or 'depois de amanha' in msg:
        info['data'] = (datetime.now() + timedelta(days=2)).strftime('%d/%m/%Y')
    
    # 🔥 HORÁRIO - múltiplos formatos
    hora_match = re.search(r'(\d{1,2})[:h](\d{2})?', msg)
    if hora_match:
        hora = hora_match.group(1)
        minuto = hora_match.group(2) if hora_match.group(2) else '00'
        info['hora'] = f"{hora}:{minuto}"
    
    if not info['hora']:
        if 'manhã' in msg or 'manha' in msg:
            info['hora'] = '10:00'
        elif 'tarde' in msg:
            info['hora'] = '15:00'
        elif 'noite' in msg:
            info['hora'] = '19:00'
    
    # 🔥 PORTE
    if any(word in msg for word in ['pequeno', 'mini', 'peq', 'pequenino']):
        info['porte'] = 'Pequeno'
    elif any(word in msg for word in ['médio', 'medio', 'med']):
        info['porte'] = 'Médio'
    elif any(word in msg for word in ['grande', 'gr', 'enorme']):
        info['porte'] = 'Grande'
    
    # 🔥 SERVIÇO - PRIORIDADE MAIOR PARA CONSULTA
    if any(word in msg for word in ['consulta', 'veterinário', 'veterinaria', 'veterinario', 'médico', 'medico', 'emergência', 'emergencia', 'doente', 'dor', 'problema', 'urgente', 'sintoma']):
        info['servico'] = 'consulta'
    elif any(word in msg for word in ['banho', 'tosa', 'estética', 'higiene', 'lavar', 'limpar']):
        info['servico'] = 'banho'
    elif any(word in msg for word in ['hotel', 'creche', 'hospedagem', 'diária', 'daycare', 'passar o dia']):
        info['servico'] = 'hotel'
    
    # 🔥 DATA DE FIM (para hotel)
    data_fim_match = re.search(r'(?:até|ate|até dia|ate dia)\s*(\d{2}[/-]\d{2}[/-]\d{4})', msg)
    if data_fim_match:
        info['data_fim'] = data_fim_match.group(1)
    elif 'sábado' in msg or 'sabado' in msg:
        info['data_fim'] = (datetime.now() + timedelta(days=5)).strftime('%d/%m/%Y')
    elif 'domingo' in msg:
        info['data_fim'] = (datetime.now() + timedelta(days=6)).strftime('%d/%m/%Y')
    
    return info

# ============================================================
# CALCULAR VALOR
# ============================================================
def calcular_valor(servico, porte):
    valores = {
        'banho': {'Pequeno': 45, 'Médio': 60, 'Grande': 80},
        'consulta': {'Pequeno': 120, 'Médio': 120, 'Grande': 120},
        'hotel': {'Pequeno': 80, 'Médio': 100, 'Grande': 130},
    }
    return valores.get(servico, {}).get(porte, 60)

def gerar_botoes_confirmacao(servico, pet_nome, data, hora, porte, data_fim=None):
    dados = {
        'servico': servico,
        'pet_nome': pet_nome,
        'data': data,
        'hora': hora,
        'porte': porte,
        'data_fim': data_fim
    }
    dados_json = json.dumps(dados).replace('"', '&quot;')
    
    return f"""
<div class="quick-replies">
    <button class="quick-reply-btn confirmar-btn" data-dados='{dados_json}'>
        <i class="bi bi-check-circle-fill"></i> Confirmar Agendamento
    </button>
    <button class="quick-reply-btn cancelar-btn">
        <i class="bi bi-x-circle-fill"></i> Cancelar
    </button>
</div>
"""

# ============================================================
# RESPOSTAS INTELIGENTES - SEM ASTERISCOS
# ============================================================
def get_resposta_inteligente(message, info, history=None):
    msg = message.lower().strip()
    
    # 🔥 BLOQUEIO DE PALAVRAS IMPRÓPRIAS
    for palavra in PALAVRAS_PROIBIDAS:
        if palavra in msg:
            return "🙅‍♂️ Desculpe, não posso responder a essa pergunta. Sou o assistente da PetMimos e estou aqui para ajudar com pets e serviços! 🐾\n\nComo posso ajudar você e seu pet hoje? 😊"
    
    # 🔥 SAUDAÇÃO
    if any(word in msg for word in ['olá', 'oi', 'ola', 'hey', 'eai', 'e aí', 'opa', 'bom dia', 'boa tarde', 'boa noite']):
        return random.choice([
            "🐾 Olá! Seja bem-vindo(a) à PetMimos! Como posso ajudar você e seu pet hoje? 😊",
            "Oi! 🌟 Que bom te ver por aqui! O que você precisa para seu pet?",
            "🐶 Olá! Estou aqui para ajudar com tudo que seu pet precisa! ❤️"
        ])
    
    # ============================================================
    # AGENDAMENTO DE BANHO - SEM ASTERISCOS
    # ============================================================
    if any(word in msg for word in ['banho', 'tosa', 'estética', 'higiene', 'lavar', 'limpar']) or info.get('servico') == 'banho':
        if info.get('pet_nome') and info.get('data') and info.get('hora') and info.get('porte'):
            return f"""
✅ Agendamento pronto para confirmar! 🎉

📋 Resumo do agendamento:
• 🐾 Pet: {info['pet_nome']}
• 🛁 Serviço: Banho & Tosa
• 📅 Data: {info['data']}
• 🕐 Horário: {info['hora']}
• 📏 Porte: {info['porte']}
• 💰 Valor: R$ {calcular_valor('banho', info['porte'])}

📌 Clique no botão abaixo para confirmar:

{gerar_botoes_confirmacao('banho', info['pet_nome'], info['data'], info['hora'], info['porte'])}
"""
        
        if info.get('pet_nome') and info.get('data'):
            return f"""
🐾 Vamos agendar o banho do {info['pet_nome']}!

📋 Já tenho:
• Pet: {info['pet_nome']}
• Data: {info['data']}

⏰ Me informe o horário desejado e o porte do pet (pequeno/médio/grande)! 🐾
"""
        
        return """
🛁 Temos banho a partir de R$ 45,00!

📋 Para agendar, me informe:
1. Nome do pet 🐶/🐱
2. Data e horário 📅⏰
3. Porte (pequeno/médio/grande) 📏

Pode me passar essas informações? 🐾
"""
    
    # ============================================================
    # AGENDAMENTO DE CONSULTA - SEM ASTERISCOS
    # ============================================================
    if any(word in msg for word in ['consulta', 'veterinário', 'veterinaria', 'médico', 'emergência', 'doente', 'dor', 'problema', 'urgente']) or info.get('servico') == 'consulta':
        if info.get('pet_nome') and info.get('data') and info.get('hora'):
            return f"""
✅ Consulta agendada! 🏥

📋 Resumo:
• 🐾 Pet: {info['pet_nome']}
• 🏥 Serviço: Consulta Veterinária
• 📅 Data: {info['data']}
• 🕐 Horário: {info['hora']}
• 💰 Valor: R$ 120,00

📌 Clique no botão abaixo para confirmar:

{gerar_botoes_confirmacao('consulta', info['pet_nome'], info['data'], info['hora'], info.get('porte', 'Médio'))}
"""
        
        if info.get('pet_nome') and info.get('data'):
            return f"""
🏥 Vamos marcar a consulta do {info['pet_nome']}!

📋 Já tenho:
• Pet: {info['pet_nome']}
• Data: {info['data']}

⏰ Me informe o horário desejado! 🐾
"""
        
        return """
🏥 Nossa clínica veterinária funciona 24h!

💰 Consulta: R$ 120,00
📞 Emergência: (11) 99999-9999

📋 Para agendar, me informe:
1. Nome do pet 🐶/🐱
2. Data e horário 📅⏰

Quer agendar? 🐾
"""
    
    # ============================================================
    # AGENDAMENTO DE HOTEL - SEM ASTERISCOS
    # ============================================================
    if any(word in msg for word in ['hotel', 'creche', 'hospedagem', 'diária', 'daycare', 'passar o dia']) or info.get('servico') == 'hotel':
        if info.get('pet_nome') and info.get('data') and info.get('porte'):
            data_fim = info.get('data_fim') or (datetime.strptime(info['data'], '%d/%m/%Y') + timedelta(days=1)).strftime('%d/%m/%Y')
            return f"""
🏨 Reserva de Hotel confirmada! 🎉

📋 Resumo:
• 🐾 Pet: {info['pet_nome']}
• 🏨 Serviço: Hotel & Creche
• 📅 Entrada: {info['data']}
• 📅 Saída: {data_fim}
• 📏 Porte: {info['porte']}
• 💰 Diária: R$ {calcular_valor('hotel', info['porte'])}

📌 Clique no botão abaixo para confirmar:

{gerar_botoes_confirmacao('hotel', info['pet_nome'], info['data'], info['hora'] or '12:00', info['porte'], data_fim)}
"""
        
        if info.get('pet_nome') and info.get('data'):
            return f"""
🏨 Vamos reservar o hotel para {info['pet_nome']}!

📋 Já tenho:
• Pet: {info['pet_nome']}
• Data: {info['data']}

📏 Me informe o porte do pet (pequeno/médio/grande)! 🐾
"""
        
        return """
🏨 Hotel e creche para seu pet!

💰 Diárias: R$ 80-130 (dependendo do porte)

📋 Para reservar, me informe:
1. Nome do pet 🐶/🐱
2. Data de entrada 📅
3. Porte (pequeno/médio/grande) 📏

Quer reservar? 🐾
"""
    
    # ============================================================
    # PREÇOS - SEM ASTERISCOS
    # ============================================================
    if any(word in msg for word in ['preço', 'precos', 'valor', 'quanto custa']):
        return """
💰 Nossos valores:

🛁 Banho & Tosa: R$ 45-80
🏥 Consulta Veterinária: R$ 120
🏨 Hotel & Creche: R$ 80-130
🛒 Produtos: a partir de R$ 34,90

🎁 Promoções:
• 10% na primeira consulta
• Pacote de 5 banhos: pague 4
• Hotel: 10% desconto para 5+ dias

Qual serviço te interessa? 🐾
"""
    
    # ============================================================
    # ENDEREÇO - SEM ASTERISCOS
    # ============================================================
    if any(word in msg for word in ['endereço', 'endereco', 'localização', 'localizacao', 'onde fica']):
        return """
📍 Onde estamos:

PetMimos
Av. dos Pets, 123 — Bairro dos Mimos
São Paulo - SP

🕐 Horário de funcionamento:
• Petshop: Seg-Sáb 8h-19h
• Clínica Veterinária: 24h

📞 (11) 99999-9999

Te esperamos! 🐾
"""
    
    # ============================================================
    # CONTATO - SEM ASTERISCOS
    # ============================================================
    if any(word in msg for word in ['contato', 'telefone', 'whatsapp', 'celular']):
        return """
📞 Fale conosco:

📱 WhatsApp: (11) 99999-9999
📧 E-mail: atendimento@petmimos.com.br
📞 Telefone: (11) 99999-9999

🕐 Atendimento 24h para emergências!

Estamos aqui para você! 🐾
"""
    
    # ============================================================
    # SOBRE - SEM ASTERISCOS
    # ============================================================
    if any(word in msg for word in ['quem é', 'quem são', 'sobre', 'história', 'historia']):
        return """
❤️ Sobre a PetMimos

Somos um petshop especializado em cuidado animal desde 2014.

🏆 Nossa missão: Oferecer amor, carinho e excelência no cuidado do seu pet.

🌟 O que nos diferencia:
• Equipe qualificada e apaixonada por animais
• Estrutura moderna e equipamentos de ponta
• Atendimento humanizado 24/7
• Parceria com as melhores marcas

💫 Nossa filosofia: "Tratar cada pet como se fosse único, com amor, respeito e excelência."

Como podemos ajudar seu pet hoje? 🐾
"""
    
    # ============================================================
    # RESPOSTA GENÉRICA
    # ============================================================
    return random.choice([
        "🐾 Entendi! Pode me contar mais sobre o que você precisa? Estou aqui para ajudar! 😊",
        "🤔 Não tenho certeza se entendi. Você pode me dar mais detalhes?",
        "😊 Que legal! Me fale mais sobre isso para eu poder te ajudar melhor.",
        "💡 Ótima pergunta! Você pode me explicar melhor o que deseja?"
    ])

# ============================================================
# FUNÇÃO PRINCIPAL - COM GROQ
# ============================================================
def get_chatbot_response(user_message, conversation_history=None):
    if conversation_history is None:
        conversation_history = []
    
    info = extrair_informacoes(user_message)
    
    # 🔥 VERIFICA PALAVRAS PROIBIDAS
    for palavra in PALAVRAS_PROIBIDAS:
        if palavra in user_message.lower():
            return "🙅‍♂️ Desculpe, não posso responder a isso. Estou aqui para ajudar com pets e serviços da PetMimos! 🐾\n\nComo posso ajudar você e seu pet hoje? 😊"
    
    # 🔥 EXTRAI INFORMAÇÕES DO HISTÓRICO (para lembrar dados anteriores)
    for msg in conversation_history[-10:]:
        if msg.get("role") == "user":
            msg_texto = msg.get("content", "")
            info_extra = extrair_informacoes(msg_texto)
            if not info.get('pet_nome') and info_extra.get('pet_nome'):
                info['pet_nome'] = info_extra['pet_nome']
            if not info.get('data') and info_extra.get('data'):
                info['data'] = info_extra['data']
            if not info.get('hora') and info_extra.get('hora'):
                info['hora'] = info_extra['hora']
            if not info.get('porte') and info_extra.get('porte'):
                info['porte'] = info_extra['porte']
            if not info.get('servico') and info_extra.get('servico'):
                info['servico'] = info_extra['servico']
    
    print(f"🔍 INFO extraída: {info}")  # Debug
    
    # 🔥 VERIFICA SE TEM TODOS OS DADOS DO BANHO
    if info.get('servico') == 'banho' or any(word in user_message.lower() for word in ['banho', 'tosa', 'lavar']):
        tem_pet = info.get('pet_nome')
        tem_data = info.get('data')
        tem_hora = info.get('hora')
        tem_porte = info.get('porte')
        
        if tem_pet and tem_data and tem_hora and tem_porte:
            return get_resposta_inteligente(user_message, info, conversation_history)
        
        if tem_pet and tem_data:
            return get_resposta_inteligente(user_message, info, conversation_history)
        
        return get_resposta_inteligente(user_message, info, conversation_history)
    
    # 🔥 VERIFICA SE TEM TODOS OS DADOS DA CONSULTA
    if info.get('servico') == 'consulta' or any(word in user_message.lower() for word in ['consulta', 'veterinário', 'veterinaria', 'médico']):
        tem_pet = info.get('pet_nome')
        tem_data = info.get('data')
        tem_hora = info.get('hora')
        
        if tem_pet and tem_data and tem_hora:
            return get_resposta_inteligente(user_message, info, conversation_history)
        
        if tem_pet and tem_data:
            return get_resposta_inteligente(user_message, info, conversation_history)
        
        return get_resposta_inteligente(user_message, info, conversation_history)
    
    # 🔥 VERIFICA SE TEM TODOS OS DADOS DO HOTEL
    if info.get('servico') == 'hotel' or any(word in user_message.lower() for word in ['hotel', 'creche', 'hospedagem', 'diária']):
        tem_pet = info.get('pet_nome')
        tem_data = info.get('data')
        tem_porte = info.get('porte')
        
        if tem_pet and tem_data and tem_porte:
            return get_resposta_inteligente(user_message, info, conversation_history)
        
        if tem_pet and tem_data:
            return get_resposta_inteligente(user_message, info, conversation_history)
        
        return get_resposta_inteligente(user_message, info, conversation_history)
    
    # 🔥 SE FOR UMA PERGUNTA SOBRE AGENDAMENTO
    if any(word in user_message.lower() for word in ['agendar', 'banho', 'consulta', 'hotel', 'marcar', 'reservar', 'quero']):
        return get_resposta_inteligente(user_message, info, conversation_history)
    
    # 🔥 PERGUNTAS NORMAIS USA O GROQ
    if GROQ_DISPONIVEL:
        try:
            # Prepara o histórico para o Groq
            messages = [
                {"role": "system", "content": PETMIMOS_CONTEXT}
            ]
            
            # Adiciona o histórico da conversa
            for msg in conversation_history[-10:]:
                role = "user" if msg.get("role") == "user" else "assistant"
                messages.append({
                    "role": role,
                    "content": msg.get("content", "")
                })
            
            # Adiciona a mensagem atual
            messages.append({
                "role": "user",
                "content": user_message
            })
            
            # Chama a API do Groq
            completion = GROQ_CLIENT.chat.completions.create(
                model=MODELO_GROQ,
                messages=messages,
                temperature=0.85,
                max_tokens=600,
                top_p=0.95,
                stream=False
            )
            
            response_text = completion.choices[0].message.content
            # Remove asteriscos da resposta do Groq
            response_text = response_text.replace('**', '').replace('*', '')
            return response_text
            
        except Exception as e:
            print(f"❌ Erro no Groq: {e}")
            return get_resposta_inteligente(user_message, info, conversation_history)
    
    return get_resposta_inteligente(user_message, info, conversation_history)