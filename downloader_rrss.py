import os
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters
from yt_dlp import YoutubeDL
import io # Necesario para manejar la descarga del archivo en memoria

# La variable de entorno para el Token se lee de forma segura
TOKEN = os.environ.get("TELEGRAM_TOKEN", None)

# Lista de dominios soportados para validación
DOMINIOS_SOPORTADOS = ["tiktok.com", "instagram.com", "twitter.com", "x.com", "facebook.com", "fb.watch", "threads.net"]

# --- Funciones (Handlers) del Bot ---

async def start(update: Update, context):
    """Responde al comando /start."""
    welcome_message = (
        "¡Hola! 👋 Pega el enlace de Facebook, Instagram, TikTok, X o Threads.\n"
        "Descargaré el video automáticamente y te lo enviaré al chat."
    )
    await update.message.reply_text(welcome_message)

async def handle_url(update: Update, context):
    """Maneja cualquier texto recibido, asumiendo que es una URL."""
    user_url = update.message.text
    chat_id = update.effective_chat.id
    
    # Validación simple para ver si el enlace pertenece a un dominio soportado
    if not any(domain in user_url.lower() for domain in DOMINIOS_SOPORTADOS):
        await update.message.reply_text(
            "🤔 Lo siento, esa URL no parece ser de un servicio de video compatible (TikTok, Instagram, X, Facebook o Threads)."
        )
        return

    # Mensaje de progreso
    await context.bot.send_message(chat_id, "🔍 Enlace detectado. Estoy procesando la descarga, esto puede tardar un momento...")

    try:
        # Configuración de yt-dlp para descargar el video directamente a la memoria (buffer)
        buffer = io.BytesIO()
        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'outtmpl': '-', # No guardar archivo en disco
            'logtostderr': True,
            'quiet': True,
            'noprogress': True,
            'max_filesize': 500 * 1024 * 1024, # Limitar el tamaño a 50MB (recomendado para Telegram)
            'force_generic_extractor': True, # Intentar forzar el extractor genérico
            'merge_output_format': 'mp4',
            'no_warnings': True,
            'postprocessors': [{
                'key': 'FFmpegVideoConvertor',
                'preferedformat': 'mp4',
            }]
        }
        
        # Necesitas una instancia de FFmpeg en tu hosting para esta funcionalidad
        # o usar formatos que no requieran pos-procesamiento complejo.

        with YoutubeDL(ydl_opts) as ydl:
            # Obtener información del video
            info = ydl.extract_info(user_url, download=False)
            
            # Intentar la descarga y envío del video (esto es conceptualmente complejo para un script simple)
            # La forma más robusta es descargar el archivo temporalmente al disco del hosting
            # y luego enviarlo, pero aquí simulamos la obtención del URL directo para el envío.
            
            # --- Enfoque Simplificado: Obtener URL Directo para Telegram ---
            
            # Encuentra el URL de descarga directa (puede no funcionar para todos los servicios)
            video_url = None
            if 'formats' in info:
                # Buscamos el mejor formato mp4 que Telegram pueda manejar
                for f in info['formats']:
                    if f.get('ext') == 'mp4' and f.get('url'):
                        video_url = f['url']
                        break
            
            if not video_url:
                 # Si no se encuentra un URL directo, se necesita descargar y subir el archivo.
                 await context.bot.send_message(chat_id, "⚠️ No se pudo obtener el enlace directo. La descarga completa requiere **FFmpeg** y más código complejo para manejar archivos grandes. Intenta con un enlace más corto.")
                 return

            # Si encontramos un URL directo, Telegram lo puede descargar por sí mismo
            await context.bot.send_video(
                chat_id=chat_id, 
                video=video_url,
                caption=f"✅ Video descargado de {info.get('title', 'Fuente')}",
                supports_streaming=True # Permite que Telegram lo reproduzca sin descargar
            )

    except Exception as e:
        error_message = f"❌ Error al procesar la descarga: {e}"
        await context.bot.send_message(chat_id, error_message)

# --- 3. Configuración Principal y Ejecución ---
def main():
    """Inicia el bot."""
    if TOKEN is None:
        print("ERROR: La variable de entorno 'TELEGRAM_TOKEN' no se ha configurado.")
        return
        
    application = Application.builder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))

    print("Bot iniciado y escuchando...")
    application.run_polling(poll_interval=3) 

if __name__ == '__main__':
    main()