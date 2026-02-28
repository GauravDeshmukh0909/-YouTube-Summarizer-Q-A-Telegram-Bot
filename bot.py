#!/usr/bin/env python3
"""
YouTube Summarizer & Q&A Telegram Bot
Powered by Ollama (llama3) — runs 100% locally
"""

import logging
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

from config import BOT_TOKEN
from transcript import fetch_transcript, is_youtube_url, chunk_text
from ollama_client import ask_ollama
from prompts import (
    SYSTEM_PROMPT,
    SUPPORTED_LANGUAGES,
    detect_language,
    summary_prompt,
    qa_prompt,
    deepdive_prompt,
    actionpoints_prompt,
)
from session import set_session, get_session, clear_session, active_session_count

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ── Error Messages ─────────────────────────────────────────────────────────

ERROR_MESSAGES = {
    "INVALID_URL": (
        "❌ <b>Invalid YouTube URL</b>\n"
        "Please send a valid link like:\n"
        "<code>https://youtube.com/watch?v=VIDEO_ID</code>"
    ),
    "NO_TRANSCRIPT": (
        "❌ <b>No transcript available</b>\n\n"
        "This video has captions disabled or is unavailable.\n"
        "Try a different video — most videos with auto-generated captions work fine."
    ),
    "FETCH_FAILED": (
        "❌ <b>Could not fetch transcript</b>\n"
        "The video may be private, age-restricted, or region-locked."
    ),
    "OLLAMA_NOT_RUNNING": (
        "❌ <b>Ollama is not running!</b>\n\n"
        "Start it with:\n<code>ollama serve</code>\n\n"
        "Then send your YouTube link again."
    ),
    "OLLAMA_TIMEOUT": (
        "⏱ <b>Ollama timed out</b>\n"
        "The model is taking too long. Try again in a moment."
    ),
    "OLLAMA_ERROR": (
        "❌ <b>Ollama error</b>\n"
        "Something went wrong with the AI model. Try again."
    ),
    "NO_VIDEO_LOADED": (
        "⚠️ <b>No video loaded yet</b>\n\n"
        "📎 Send a YouTube link first, then ask your question!"
    ),
}


def get_error(code: str) -> str:
    return ERROR_MESSAGES.get(code, "❌ Something went wrong. Please try again.")


# ── Utilities ──────────────────────────────────────────────────────────────

async def typing(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        await context.bot.send_chat_action(
            chat_id=update.effective_chat.id,
            action=ChatAction.TYPING,
        )
    except Exception:
        pass


async def send_long(update: Update, text: str, parse_mode: str = "HTML"):
    """Split and send messages that exceed Telegram's 4096 char limit."""
    limit = 4000
    if len(text) <= limit:
        await update.message.reply_text(text, parse_mode=parse_mode)
        return
    for i in range(0, len(text), limit):
        await update.message.reply_text(text[i:i+limit], parse_mode=parse_mode)


def best_chunk_for_qa(transcript: str, question: str) -> str:
    """Return the transcript chunk most relevant to the question."""
    chunks = chunk_text(transcript)
    if len(chunks) == 1:
        return chunks[0]
    keywords = [w for w in question.lower().split() if len(w) > 3]
    best, best_score = chunks[0], 0
    for chunk in chunks:
        score = sum(1 for kw in keywords if kw in chunk.lower())
        if score > best_score:
            best_score, best = score, chunk
    return best


# ── Command Handlers ───────────────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.effective_user.first_name or "there"
    langs = ", ".join(SUPPORTED_LANGUAGES)
    await update.message.reply_text(
        f"👋 Hello, <b>{name}</b>!\n\n"
        "🎥 <b>YouTube Summarizer &amp; Q&amp;A Bot</b>\n"
        "Powered by Ollama llama3 — runs fully on your machine.\n\n"
        "<b>How to use:</b>\n"
        "1️⃣ Send a YouTube link → get an instant structured summary\n"
        "2️⃣ Ask any question about the video\n"
        "3️⃣ Switch language anytime\n\n"
        "<b>Commands:</b>\n"
        "/summary — Re-summarize current video\n"
        "/deepdive — Full analytical breakdown\n"
        "/actionpoints — Extract action items\n"
        "/language Hindi — Switch response language\n"
        "/clear — Clear session\n"
        "/help — Show this message\n\n"
        f"<b>Supported languages:</b> {langs}\n\n"
        "📎 Send a YouTube link to get started!",
        parse_mode="HTML",
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    langs = ", ".join(SUPPORTED_LANGUAGES)
    await update.message.reply_text(
        "<b>📖 Help</b>\n\n"
        "<b>Commands:</b>\n"
        "/summary — Re-summarize loaded video\n"
        "/deepdive — Deep analysis of the video\n"
        "/actionpoints — Practical action items\n"
        "/language [lang] — Set language\n"
        "  Example: <code>/language Hindi</code>\n"
        "/clear — Clear your session\n"
        "/help — Show this\n\n"
        f"<b>Languages:</b> {langs}\n\n"
        "<b>Natural language works too:</b>\n"
        "Just say <i>\"Summarize in Hindi\"</i> or <i>\"Explain in Kannada\"</i>",
        parse_mode="HTML",
    )


async def cmd_clear(update: Update, context: ContextTypes.DEFAULT_TYPE):
    clear_session(update.effective_user.id)
    await update.message.reply_text(
        "🗑️ Session cleared!\n\n"
        "📎 Send a new YouTube link to start fresh."
    )


async def cmd_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not context.args:
        langs = "\n".join(f"• {l}" for l in SUPPORTED_LANGUAGES)
        await update.message.reply_text(
            "<b>Supported languages:</b>\n"
            f"{langs}\n\n"
            "Usage: <code>/language Hindi</code>",
            parse_mode="HTML",
        )
        return
    lang = " ".join(context.args).strip().title()
    set_session(user_id, {"language": lang})
    await update.message.reply_text(
        f"✅ Language set to <b>{lang}</b>.\n"
        "Your next summary or Q&amp;A will be in this language.",
        parse_mode="HTML",
    )


async def cmd_summary(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = get_session(user_id)

    if not session or not session.get("transcript"):
        await update.message.reply_text(get_error("NO_VIDEO_LOADED"), parse_mode="HTML")
        return

    msg = await update.message.reply_text("⏳ Generating summary...")
    await typing(update, context)

    try:
        lang = session.get("language", "English")
        chunk = chunk_text(session["transcript"])[0]
        result = ask_ollama(summary_prompt(chunk, lang), SYSTEM_PROMPT)
        await msg.delete()
        await send_long(update, result or "Could not generate summary. Try again.")
    except RuntimeError as e:
        await msg.edit_text(get_error(str(e)), parse_mode="HTML")


async def cmd_deepdive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = get_session(user_id)

    if not session or not session.get("transcript"):
        await update.message.reply_text(get_error("NO_VIDEO_LOADED"), parse_mode="HTML")
        return

    msg = await update.message.reply_text("🔍 Deep diving... this may take a minute.")
    await typing(update, context)

    try:
        lang = session.get("language", "English")
        chunk = chunk_text(session["transcript"])[0]
        result = ask_ollama(deepdive_prompt(chunk, lang), SYSTEM_PROMPT)
        await msg.delete()
        await send_long(update, result or "Could not complete deep dive.")
    except RuntimeError as e:
        await msg.edit_text(get_error(str(e)), parse_mode="HTML")


async def cmd_actionpoints(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    session = get_session(user_id)

    if not session or not session.get("transcript"):
        await update.message.reply_text(get_error("NO_VIDEO_LOADED"), parse_mode="HTML")
        return

    msg = await update.message.reply_text("✅ Extracting action points...")
    await typing(update, context)

    try:
        lang = session.get("language", "English")
        chunk = chunk_text(session["transcript"])[0]
        result = ask_ollama(actionpoints_prompt(chunk, lang), SYSTEM_PROMPT)
        await msg.delete()
        await send_long(update, result or "No action points found.")
    except RuntimeError as e:
        await msg.edit_text(get_error(str(e)), parse_mode="HTML")


# ── Main Message Handler ───────────────────────────────────────────────────

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = (update.message.text or "").strip()

    if not text:
        return

    session = get_session(user_id)

    # ── Step 1: YouTube URL → fetch transcript + show summary ────────────────
    if is_youtube_url(text):
        msg = await update.message.reply_text("🔍 Fetching transcript...")
        await typing(update, context)

        try:
            result = fetch_transcript(text)
        except ValueError as e:
            await msg.edit_text(get_error(str(e)), parse_mode="HTML")
            return

        transcript = result["text"]
        video_id = result["video_id"]

        # Detect language preference in the same message
        lang_request = detect_language(text)
        lang = lang_request or (session or {}).get("language", "English")

        set_session(user_id, {
            "transcript": transcript,
            "video_id": video_id,
            "language": lang,
        })

        await msg.edit_text("🧠 Generating summary...")
        await typing(update, context)

        try:
            chunk = chunk_text(transcript)[0]
            summary = ask_ollama(summary_prompt(chunk, lang), SYSTEM_PROMPT)
            await msg.delete()
            await send_long(update, summary or "Could not generate summary.")
            await update.message.reply_text(
                "💬 <b>Ask me anything about this video!</b>\n"
                "Use /deepdive or /actionpoints for more insights.\n"
                "Switch language anytime: <code>/language Hindi</code>",
                parse_mode="HTML",
            )
        except RuntimeError as e:
            await msg.edit_text(get_error(str(e)), parse_mode="HTML")
        return

    # ── Step 2: No video loaded yet — nudge user ──────────────────────────────
    if not session or not session.get("transcript"):
        await update.message.reply_text(
            "📎 <b>Send a YouTube link first!</b>\n\n"
            "Example:\n<code>https://youtube.com/watch?v=VIDEO_ID</code>",
            parse_mode="HTML",
        )
        return

    # ── Step 3: Language switch + re-summarize ────────────────────────────────
    lang_request = detect_language(text)
    is_lang_cmd = any(kw in text.lower() for kw in ["summar", "explain", "translat", "in "])

    if lang_request and is_lang_cmd:
        set_session(user_id, {"language": lang_request})
        session = get_session(user_id)
        msg = await update.message.reply_text(
            f"🌐 Re-generating summary in <b>{lang_request}</b>...",
            parse_mode="HTML",
        )
        await typing(update, context)
        try:
            chunk = chunk_text(session["transcript"])[0]
            result = ask_ollama(summary_prompt(chunk, lang_request), SYSTEM_PROMPT)
            await msg.delete()
            await send_long(update, result or "Could not generate summary.")
        except RuntimeError as e:
            await msg.edit_text(get_error(str(e)), parse_mode="HTML")
        return

    # ── Step 4: Q&A — answer from transcript ─────────────────────────────────
    msg = await update.message.reply_text("💭 Thinking...")
    await typing(update, context)

    try:
        lang = session.get("language", "English")
        context_chunk = best_chunk_for_qa(session["transcript"], text)
        answer = ask_ollama(qa_prompt(context_chunk, text, lang), SYSTEM_PROMPT)
        await msg.delete()
        await send_long(update, answer or "Could not find an answer. Try rephrasing.")
    except RuntimeError as e:
        await msg.edit_text(get_error(str(e)), parse_mode="HTML")


# ── Error Handler ──────────────────────────────────────────────────────────

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Unhandled error: {context.error}", exc_info=context.error)


# ── Entry Point ────────────────────────────────────────────────────────────

def main():
    logger.info("🤖 Starting YouTube Summarizer Bot...")
    logger.info(f"Active sessions: {active_session_count()}")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("clear", cmd_clear))
    app.add_handler(CommandHandler("language", cmd_language))
    app.add_handler(CommandHandler("summary", cmd_summary))
    app.add_handler(CommandHandler("deepdive", cmd_deepdive))
    app.add_handler(CommandHandler("actionpoints", cmd_actionpoints))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)

    logger.info("✅ Bot is running! Press Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()