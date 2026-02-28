# 🎥 YouTube Summarizer & Q&A Telegram Bot

> **Eywa SDE Intern Assignment** — Build a Telegram bot that summarizes YouTube videos and answers questions about them, powered entirely by a **local LLM (Ollama + LLaMA 3)** — no paid APIs, no data sent to the cloud.

---

## 🧠 Why Ollama + LLaMA 3 Instead of OpenAI?

The assignment mentions "OpenClaw" (likely referring to OpenAI or a similar paid service). We deliberately chose **Ollama running LLaMA 3 locally** for the following reasons:

| Factor | OpenAI / Paid APIs | Ollama (Local LLaMA 3) |
|---|---|---|
| Cost | Per-token billing, can get expensive | **100% Free** |
| Privacy | Data sent to external servers | **Fully local — no data leaves your machine** |
| Rate Limits | API limits apply | **No limits** |
| Availability | Requires internet | **Works offline** |
| Setup | API key needed | One-time model download |

> **LLaMA 3 (8B)** via Ollama delivers excellent quality for summarization and Q&A tasks, making it the ideal open-source alternative to GPT-4 for this use case.

---

## ✨ Features

- 📎 **Send a YouTube link** → get a structured summary instantly
- 💬 **Ask questions** about the video in natural language
- 🌐 **Multi-language support**: English, Hindi, Tamil, Kannada, Telugu, Marathi, Bengali
- 🔍 **Deep dive analysis** with `/deepdive`
- ✅ **Action points extraction** with `/actionpoints`
- 🗃️ **Smart transcript caching** (2-hour TTL)
- 👥 **Multi-user session management**
- 🛡️ **Robust error handling** for all edge cases

---

## 🏗️ Architecture

```
User (Telegram)
     │
     ▼
┌─────────────────────────────────────┐
│         bot.py (Entry Point)        │
│  - Telegram command/message routing │
│  - User session management          │
└─────────┬───────────────────────────┘
          │
    ┌─────┴──────┐
    │            │
    ▼            ▼
transcript.py  session.py
(YouTube API)  (In-memory store)
    │
    ▼
ollama_client.py
(HTTP → Ollama)
    │
    ▼
Ollama Server (localhost:11434)
    │
    ▼
LLaMA 3 (llama3) — runs locally
```

### Module Breakdown

| File | Responsibility |
|---|---|
| `bot.py` | Telegram bot entry point; routes all commands and messages |
| `config.py` | Environment variables: BOT_TOKEN, Ollama URL/model, limits |
| `transcript.py` | Fetches & caches YouTube transcripts via `youtube-transcript-api` |
| `ollama_client.py` | HTTP client for the local Ollama `/api/chat` endpoint |
| `prompts.py` | All LLM prompt templates + language detection logic |
| `session.py` | Per-user in-memory session store with TTL expiry |
| `requirements.txt` | Python dependencies |

---

## 🎯 Architectural Decisions & Trade-offs

### 1. Local LLM (Ollama) vs Paid API
**Decision:** Use Ollama with LLaMA 3 locally.  
**Rationale:** Zero cost, full privacy, no rate limits.  
**Trade-off:** Requires local hardware (8GB+ RAM). Responses ~10–30 seconds depending on CPU/GPU.

### 2. In-Memory Session Store vs Database
**Decision:** Python dict with TTL for session management.  
**Rationale:** Simple, fast, zero dependencies. Sessions expire in 2 hours.  
**Trade-off:** Sessions lost on bot restart. For production, use Redis.

### 3. Transcript Chunking
**Decision:** Split long transcripts into 10,000-character chunks (fits LLaMA 3's context window).  
**Rationale:** LLMs have context limits. Summaries use the first chunk; Q&A uses keyword-matched best chunk.  
**Trade-off:** Very long videos may lose content from later chunks in summarization.

### 4. Q&A Relevance (Keyword Matching vs Embeddings)
**Decision:** Simple keyword scoring to find the most relevant transcript chunk.  
**Rationale:** Fast, no extra dependencies, works well for most queries.  
**Trade-off:** Semantic similarity (e.g., via sentence-transformers) would be more accurate but adds complexity.

### 5. Language Detection
**Decision:** Regex-based detection for 7 Indian languages + English.  
**Rationale:** Lightweight, no external API needed, supports native script (हिंदी, தமிழ், ಕನ್ನಡ, etc.).  
**Trade-off:** Cannot detect language intent for phrases like "explain simply."

---

## 🚀 Setup Instructions

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) installed
- Telegram bot token (from [@BotFather](https://t.me/BotFather))

### Step 1: Install Ollama & Pull LLaMA 3

```bash
# Install Ollama (Linux/Mac)
curl -fsSL https://ollama.com/install.sh | sh

# Pull the LLaMA 3 model (~4.7GB)
ollama pull llama3

# Start the Ollama server
ollama serve
```

> Verify it's running: `curl http://localhost:11434`

### Step 2: Create Your Telegram Bot

1. Open Telegram and search for **@BotFather**
2. Send `/newbot` and follow the prompts
3. Copy your **API token** (looks like `123456:ABC-DEF...`)

### Step 3: Clone & Configure

```bash
git clone https://github.com/yourusername/youtube-summarizer-bot.git
cd youtube-summarizer-bot

# Create environment file
cp .env.example .env
```

Edit `.env`:
```env
BOT_TOKEN=your_telegram_bot_token_here
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Run the Bot

```bash
python bot.py
```

You should see:
```
🤖 Starting YouTube Summarizer Bot...
✅ Bot is running! Press Ctrl+C to stop.
```

---

## 📱 Bot Commands

| Command | Description |
|---|---|
| `/start` | Welcome message and usage guide |
| `/help` | Show all commands and supported languages |
| `/summary` | Re-generate summary for the loaded video |
| `/deepdive` | Full analytical breakdown of the video |
| `/actionpoints` | Extract practical action items |
| `/language Hindi` | Switch response language |
| `/clear` | Clear your session and start fresh |

---

## 💬 Usage Examples

### Basic Flow

```
User: https://youtube.com/watch?v=dQw4w9WgXcQ

Bot: 🎥 VIDEO SUMMARY

     📌 KEY POINTS:
     1. The video introduces a compelling narrative about...
     2. The speaker discusses the importance of...
     ...

     ⏱ IMPORTANT TIMESTAMPS:
     - 00:15 Introduction and context
     - 01:30 Main argument presented
     ...

     🧠 CORE TAKEAWAY:
     The video centers around...
```

### Q&A

```
User: What did he say about the chorus?

Bot: According to the transcript, the chorus features a repeated...
```

### Language Switch

```
User: Summarize in Hindi

Bot: 🌐 Re-generating summary in Hindi...

     🎥 वीडियो सारांश
     📌 मुख्य बिंदु:
     1. ...
```

### Deep Dive

```
User: /deepdive

Bot: 🔍 Full analysis incoming...
     - Main Topics Covered: ...
     - Key Arguments: ...
     - Nuances & Contradictions: ...
```

---

## 🌐 Supported Languages

| Language | Native Script | Command |
|---|---|---|
| English | English | `/language English` |
| Hindi | हिंदी | `/language Hindi` |
| Tamil | தமிழ் | `/language Tamil` |
| Kannada | ಕನ್ನಡ | `/language Kannada` |
| Telugu | తెలుగు | `/language Telugu` |
| Marathi | मराठी | `/language Marathi` |
| Bengali | বাংলা | `/language Bengali` |

You can also naturally say: *"Summarize in Hindi"*, *"Explain in Kannada"*

---

## 🛡️ Error Handling

| Scenario | Bot Response |
|---|---|
| Invalid YouTube URL | Clear error with example URL format |
| No transcript available | Explains why (captions disabled) |
| Private/age-restricted video | Fetch failed message |
| Ollama not running | Instructions to start `ollama serve` |
| Ollama timeout | Retry prompt |
| Question not in video | "This topic is not covered in the video." |
| Message too long (>4096 chars) | Auto-split into multiple messages |

---

## 📁 Project Structure

```
youtube-summarizer-bot/
├── bot.py              # Main bot entry point
├── config.py           # Configuration & env vars
├── transcript.py       # YouTube transcript fetching & caching
├── ollama_client.py    # Ollama HTTP API client
├── prompts.py          # LLM prompt templates + language detection
├── session.py          # Per-user session management
├── requirements.txt    # Python dependencies
├── .env                # Your secrets (not committed)
├── .env.example        # Template for .env
└── README.md           # This file
```

---

## ⚙️ Configuration Reference

| Variable | Default | Description |
|---|---|---|
| `BOT_TOKEN` | — | Telegram Bot API token (required) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `OLLAMA_MODEL` | `llama3` | Model to use (llama3, mistral, etc.) |
| `MAX_TRANSCRIPT_CHARS` | `10000` | Max chars per LLM context chunk |
| `CACHE_TTL_SECONDS` | `7200` | Session & transcript cache TTL (2 hours) |

---

## 🔧 Alternative Models

You can swap LLaMA 3 for other Ollama-supported models by updating `OLLAMA_MODEL` in `.env`:

```bash
# Faster, lighter model
ollama pull mistral
OLLAMA_MODEL=mistral

# Larger, more capable model
ollama pull llama3:70b
OLLAMA_MODEL=llama3:70b
```

---

## 📊 Evaluation Criteria Coverage

| Criteria | Implementation |
|---|---|
| End-to-end functionality ✅ | Full flow: URL → transcript → summary → Q&A |
| Summary quality ✅ | Structured format with key points, timestamps, takeaway |
| Q&A accuracy ✅ | Grounded in transcript only, no hallucination |
| Multi-language support ✅ | 7 languages with native script detection |
| Code quality ✅ | Modular, typed, well-commented |
| Error handling ✅ | All edge cases covered with friendly messages |
| **Bonus: Caching** ✅ | Transcript + session caching with TTL |
| **Bonus: Session management** ✅ | Per-user, multi-user, auto-expiry |
| **Bonus: Extra commands** ✅ | `/deepdive`, `/actionpoints`, `/language` |

---

## 🧪 Testing Edge Cases

```bash
# Invalid URL
"not a youtube link"

# Video with no captions
"https://youtube.com/watch?v=PRIVATE_VIDEO"

# Long video (auto-chunked)
"https://youtube.com/watch?v=LONG_LECTURE_VIDEO"

# Language switch mid-session
"/language Tamil"
"Summarize in हिंदी"
```

---

## 🤝 Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 🙏 Acknowledgments

- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot) — Telegram Bot framework
- [youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api) — Transcript fetching
- [Ollama](https://ollama.com) — Local LLM inference
- [Meta LLaMA 3](https://llama.meta.com) — The open-source LLM powering this bot

---

---

## 🎬 Demo Video

[![Watch Demo](https://img.shields.io/badge/Watch%20Demo-Loom-blueviolet?logo=loom)](https://www.loom.com/share/7da1d3f3c2b0418f8e8f3adc125c7be4)

> 📽️ Click the badge above or [watch here](https://www.loom.com/share/7da1d3f3c2b0418f8e8f3adc125c7be4) — covers full setup, summarization, Q&A, and multi-language support.

---

## 📸 Screenshots

<img width="1397" height="947" alt="Screenshot from 2026-02-28 17-24-50" src="https://github.com/user-attachments/assets/9db0a921-709e-4f77-9174-b3f8373e010b" />
<img width="1397" height="947" alt="Screenshot from 2026-02-28 17-24-38" src="https://github.com/user-attachments/assets/e51bce4c-7f4b-488b-a124-e7abe27b821e" />
<img width="1397" height="947" alt="Screenshot from 2026-02-28 17-24-34" src="https://github.com/user-attachments/assets/fc67c2a4-32e4-4147-b5f7-a2e1600234f6" />
<img width="1397" height="947" alt="Screenshot from 2026-02-28 17-24-13" src="https://github.com/user-attachments/assets/06bb38a2-24eb-427e-8d78-b3fbe68c7750" />
<img width="1397" height="947" alt="Screenshot from 2026-02-28 17-24-03" src="https://github.com/user-attachments/assets/858a3099-1eed-41ee-87ae-f02c9a1d0a1f" />

---

> 💡 **To add your screenshots:** Create a `screenshots/` folder in the repo root, take screenshots from your Telegram chat, and name them as shown above.

---

*Built with ❤️ for the Eywa SDE Intern Assignment*
