#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bot do Telegram - IS Gerenciamento Imobiliário
Versão otimizada para Railway
"""

import logging
import os
import pymysql
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters, ConversationHandler

# Configurações do bot
BOT_TOKEN = os.getenv('BOT_TOKEN', '8334669983:AAGo-koaeZJ4Ndta1EmvAng4udJ0CdLisuE')

# Configurações do banco de dados
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'sql100.byethost14.com'),
    'user': os.getenv('DB_USER', 'b14_39746795'),
    'password': os.getenv('DB_PASS', 'Zeuszika2@'),
    'database': os.getenv('DB_NAME', 'b14_39746795_imoveis02'),
    'charset': 'utf8mb4',
    'connect_timeout': 10
}

# Estados da conversa
LOGIN_EMAIL, LOGIN_SENHA = range(2)

# Configurar logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Armazenamento temporário
user_sessions = {}
temp_data = {}


# ==================== BANCO DE DADOS ====================

def get_db_connection():
    """Cria conexão com o banco de dados"""
    try:
        connection = pymysql.connect(**DB_CONFIG)
        return connection
    except Exception as e:
        logger.error(f"Erro ao conectar ao banco: {e}")
        return None


# ==================== FUNÇÕES AUXILIARES ====================

def verificar_autenticacao(user_id):
    """Verifica se o usuário está autenticado"""
    return user_id in user_sessions


def formatar_preco(valor):
    """Formata valor para moeda brasileira"""
    try:
        return f"R$ {float(valor):,.2f}".replace(',', '_').replace('.', ',').replace('_', '.')
    except:
        return str(valor)


def criar_teclado_principal():
    """Cria teclado principal com botões"""
    keyboard = [
        [KeyboardButton("📊 Estatísticas"), KeyboardButton("🏠 Listar Imóveis")],
        [KeyboardButton("❓ Ajuda"), KeyboardButton("🚪 Sair")]
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


# ==================== COMANDOS PRINCIPAIS ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /start - Início do bot"""
    user = update.effective_user
    user_id = user.id
    
    # Verificar se já está logado
    if verificar_autenticacao(user_id):
        await mostrar_menu_principal(update, context)
        return
    
    # Botões de início
    keyboard = [
        [InlineKeyboardButton("🔐 Fazer Login", callback_data='iniciar_login')],
        [InlineKeyboardButton("❓ Ajuda", callback_data='mostrar_ajuda')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    mensagem = f"""
🏠 <b>Bem-vindo ao IS Gerenciamento Imobiliário!</b>

Olá, {user.first_name}! 👋

Este é o bot oficial para gerenciar imóveis do sistema IS Gerenciamento Imobiliário.

<b>🔐 Para começar, você precisa fazer login:</b>

Clique no botão abaixo para autenticar com suas credenciais do painel administrativo.
"""
    
    await update.message.reply_text(mensagem, reply_markup=reply_markup, parse_mode='HTML')


async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Comando /ajuda - Mostra ajuda"""
    mensagem = """
📖 <b>Ajuda - IS Gerenciamento Imobiliário</b>

<b>Como usar o bot:</b>

1️⃣ <b>Login:</b> Clique em "🔐 Fazer Login" e informe suas credenciais

2️⃣ <b>Menu:</b> Use os botões para navegar:
   • 📊 Estatísticas - Ver números do sistema
   • 🏠 Listar Imóveis - Ver todos os imóveis
   • ❓ Ajuda - Esta mensagem
   • 🚪 Sair - Fazer logout

<b>💡 Dica:</b> Use os botões, não precisa digitar comandos!
"""
    
    if update.callback_query:
        await update.callback_query.edit_message_text(mensagem, parse_mode='HTML')
    else:
        await update.message.reply_text(mensagem, parse_mode='HTML')


# ==================== AUTENTICAÇÃO ====================

async def iniciar_login_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Callback para iniciar login"""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        "🔐 <b>Login - IS Gerenciamento Imobiliário</b>\n\n"
        "Por favor, digite seu <b>email</b> cadastrado no sistema:",
        parse_mode='HTML'
    )
    
    return LOGIN_EMAIL


async def login_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Inicia processo de login via comando"""
    user_id = update.effective_user.id
    
    if verificar_autenticacao(user_id):
        await update.message.reply_text(
            "✅ Você já está logado!",
            reply_markup=criar_teclado_principal()
        )
        return ConversationHandler.END
    
    await update.message.reply_text(
        "🔐 <b>Login - IS Gerenciamento Imobiliário</b>\n\n"
        "Por favor, digite seu <b>email</b> cadastrado no sistema:",
        parse_mode='HTML'
    )
    return LOGIN_EMAIL


async def login_email(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Recebe email do login"""
    email = update.message.text.strip()
    user_id = update.effective_user.id
    
    # Validação básica de email
    if '@' not in email or '.' not in email:
        await update.message.reply_text("❌ Email inválido. Por favor, digite um email válido:")
        return LOGIN_EMAIL
    
    # Armazenar email temporariamente
    if user_id not in temp_data:
        temp_data[user_id] = {}
    temp_data[user_id]['email'] = email
    
    await update.message.reply_text(
        "✅ Email recebido!\n\n"
        "Agora digite sua <b>senha</b>:",
        parse_mode='HTML'
    )
    return LOGIN_SENHA


async def login_senha(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Recebe senha e faz login"""
    senha = update.message.text.strip()
    user_id = update.effective_user.id
    
    # Deletar mensagem com a senha por segurança
    try:
        await update.message.delete()
    except:
        pass
    
    # Obter email armazenado
    email = temp_data.get(user_id, {}).get('email', '')
    
    if not email:
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="❌ Erro: Email não encontrado. Por favor, inicie o login novamente com /login"
        )
        return ConversationHandler.END
    
    # Fazer login via banco de dados
    msg = await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="🔄 Autenticando...\n<i>Conectando ao banco de dados...</i>",
        parse_mode='HTML'
    )
    
    try:
        conn = get_db_connection()
        if not conn:
            await msg.edit_text("❌ Erro ao conectar ao banco de dados. Tente novamente.")
            return ConversationHandler.END
        
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT id, nome, email, senha, tipo FROM usuarios WHERE email = %s LIMIT 1", (email,))
        usuario = cursor.fetchone()
        
        if not usuario:
            await msg.edit_text(
                "❌ <b>Email não encontrado!</b>\n\n"
                "Tente novamente com /login",
                parse_mode='HTML'
            )
            cursor.close()
            conn.close()
            if user_id in temp_data:
                del temp_data[user_id]
            return ConversationHandler.END
        
        # Verificar senha
        senha_valida = False
        import hashlib
        if hashlib.md5(senha.encode()).hexdigest() == usuario['senha']:
            senha_valida = True
        elif senha == usuario['senha']:
            senha_valida = True
        
        if not senha_valida:
            await msg.edit_text(
                "❌ <b>Senha incorreta!</b>\n\n"
                "Tente novamente com /login",
                parse_mode='HTML'
            )
            cursor.close()
            conn.close()
            if user_id in temp_data:
                del temp_data[user_id]
            return ConversationHandler.END
        
        # Login bem-sucedido
        cursor.execute("UPDATE usuarios SET telegram_id = %s WHERE id = %s", (str(user_id), usuario['id']))
        conn.commit()
        cursor.close()
        conn.close()
        
        # Salvar sessão
        user_sessions[user_id] = usuario
        
        # Limpar dados temporários
        if user_id in temp_data:
            del temp_data[user_id]
        
        await msg.edit_text(
            f"✅ <b>Login realizado com sucesso!</b>\n\n"
            f"👤 Bem-vindo, <b>{usuario['nome']}</b>!\n"
            f"📧 Email: {usuario['email']}\n"
            f"👔 Tipo: {usuario['tipo']}\n\n"
            f"Use os botões abaixo para navegar:",
            parse_mode='HTML'
        )
        
        # Mostrar teclado principal
        await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text="🏠 <b>Menu Principal</b>\n\nEscolha uma opção:",
            reply_markup=criar_teclado_principal(),
            parse_mode='HTML'
        )
        
    except Exception as e:
        logger.error(f"Erro no login: {e}")
        await msg.edit_text(f"❌ Erro ao fazer login: {str(e)}")
    
    return ConversationHandler.END


async def login_cancelar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Cancela o processo de login"""
    user_id = update.effective_user.id
    if user_id in temp_data:
        del temp_data[user_id]
    
    await update.message.reply_text("❌ Login cancelado.")
    return ConversationHandler.END


async def logout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Faz logout do sistema"""
    user_id = update.effective_user.id
    
    if not verificar_autenticacao(user_id):
        await update.message.reply_text("ℹ️ Você não está logado.")
        return
    
    # Fazer logout no banco
    try:
        conn = get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("UPDATE usuarios SET telegram_id = NULL WHERE telegram_id = %s", (str(user_id),))
            conn.commit()
            cursor.close()
            conn.close()
    except:
        pass
    
    # Remover sessão local
    if user_id in user_sessions:
        del user_sessions[user_id]
    
    await update.message.reply_text(
        "✅ <b>Logout realizado com sucesso!</b>\n\n"
        "Até logo! Use /start para entrar novamente.",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode='HTML'
    )


# ==================== MENU PRINCIPAL ====================

async def mostrar_menu_principal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Mostra menu principal"""
    await update.message.reply_text(
        "🏠 <b>Menu Principal</b>\n\nEscolha uma opção:",
        reply_markup=criar_teclado_principal(),
        parse_mode='HTML'
    )


async def processar_botao(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Processa cliques nos botões do teclado"""
    user_id = update.effective_user.id
    texto = update.message.text
    
    # Verificar autenticação
    if not verificar_autenticacao(user_id):
        if texto == "❓ Ajuda":
            await ajuda(update, context)
            return
        
        keyboard = [[InlineKeyboardButton("🔐 Fazer Login", callback_data='iniciar_login')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "🔒 Você precisa fazer login primeiro!",
            reply_markup=reply_markup
        )
        return
    
    # Processar cada botão
    if texto == "📊 Estatísticas":
        await mostrar_estatisticas(update, context)
    
    elif texto == "🏠 Listar Imóveis":
        await listar_imoveis(update, context)
    
    elif texto == "❓ Ajuda":
        await ajuda(update, context)
    
    elif texto == "🚪 Sair":
        await logout(update, context)


# ==================== ESTATÍSTICAS ====================

async def mostrar_estatisticas(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Mostra estatísticas do sistema"""
    msg = await update.message.reply_text("🔄 Carregando estatísticas...")
    
    try:
        conn = get_db_connection()
        if not conn:
            await msg.edit_text("❌ Erro ao conectar ao banco de dados.")
            return
        
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        # Buscar estatísticas
        cursor.execute("SELECT COUNT(*) as total FROM imoveis")
        total = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM imoveis WHERE status = 'Disponivel'")
        disponiveis = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM imoveis WHERE status = 'Vendido'")
        vendidos = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM imoveis WHERE status = 'Alugado'")
        alugados = cursor.fetchone()['total']
        
        cursor.execute("SELECT COUNT(*) as total FROM imoveis WHERE destaque = 1")
        destaque = cursor.fetchone()['total']
        
        cursor.close()
        conn.close()
        
        mensagem = f"""
📊 <b>Estatísticas do Sistema</b>

🏠 <b>Total de Imóveis:</b> {total}
✅ <b>Disponíveis:</b> {disponiveis}
💰 <b>Vendidos:</b> {vendidos}
🏘️ <b>Alugados:</b> {alugados}
⭐ <b>Em Destaque:</b> {destaque}

<i>Atualizado agora</i>
"""
        
        await msg.edit_text(mensagem, parse_mode='HTML')
        
    except Exception as e:
        logger.error(f"Erro ao buscar estatísticas: {e}")
        await msg.edit_text(f"❌ Erro: {str(e)}")


# ==================== LISTAR IMÓVEIS ====================

async def listar_imoveis(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lista imóveis"""
    msg = await update.message.reply_text("🔄 Carregando imóveis...")
    
    try:
        conn = get_db_connection()
        if not conn:
            await msg.edit_text("❌ Erro ao conectar ao banco de dados.")
            return
        
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        
        cursor.execute("SELECT * FROM imoveis ORDER BY id DESC LIMIT 5")
        imoveis = cursor.fetchall()
        
        cursor.execute("SELECT COUNT(*) as total FROM imoveis")
        total = cursor.fetchone()['total']
        
        cursor.close()
        conn.close()
        
        if not imoveis:
            await msg.edit_text("ℹ️ Nenhum imóvel cadastrado.")
            return
        
        mensagem = f"🏠 <b>Imóveis Cadastrados: {total}</b>\n\n"
        
        for imovel in imoveis:
            destaque = "⭐" if imovel.get('destaque') == 1 else ""
            mensagem += f"""
{destaque} <b>{imovel['titulo']}</b>
📍 {imovel['localizacao']}
💰 {formatar_preco(imovel['preco'])}
🏷️ Código: <code>{imovel['codigo']}</code>
📊 Status: {imovel['status']}
━━━━━━━━━━━━━━━
"""
        
        if total > 5:
            mensagem += f"\n<i>Mostrando 5 de {total} imóveis</i>"
        
        await msg.edit_text(mensagem, parse_mode='HTML')
        
    except Exception as e:
        logger.error(f"Erro ao listar imóveis: {e}")
        await msg.edit_text(f"❌ Erro: {str(e)}")


# ==================== CALLBACKS ====================

async def mostrar_ajuda_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Mostra ajuda via callback"""
    await ajuda(update, context)


# ==================== MAIN ====================

def main():
    """Função principal"""
    # Criar aplicação
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Handler de conversação para login
    login_handler = ConversationHandler(
        entry_points=[
            CommandHandler('login', login_start),
            CallbackQueryHandler(iniciar_login_callback, pattern='^iniciar_login$')
        ],
        states={
            LOGIN_EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, login_email)],
            LOGIN_SENHA: [MessageHandler(filters.TEXT & ~filters.COMMAND, login_senha)]
        },
        fallbacks=[CommandHandler('cancelar', login_cancelar)]
    )
    
    # Adicionar handlers
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('ajuda', ajuda))
    application.add_handler(login_handler)
    application.add_handler(CommandHandler('logout', logout))
    
    # Callbacks gerais
    application.add_handler(CallbackQueryHandler(mostrar_ajuda_callback, pattern='^mostrar_ajuda$'))
    
    # Handler para botões do teclado
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, processar_botao))
    
    # Iniciar bot
    logger.info("🤖 Bot iniciado com sucesso!")
    print("=" * 60)
    print("🏠 IS GERENCIAMENTO IMOBILIÁRIO - BOT DO TELEGRAM")
    print("=" * 60)
    print("✅ Bot está rodando no Railway!")
    print("📱 Acesse o bot no Telegram e use /start")
    print("=" * 60)
    
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
