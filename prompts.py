import re

SYSTEM_PROMPT = (
    "You are a YouTube video assistant. "
    "Use ONLY information from the provided transcript — never add outside knowledge. "
    "Be structured, concise, and accurate. Never hallucinate."
)

SUPPORTED_LANGUAGES = [
    "English", "Hindi", "Tamil", "Kannada",
    "Telugu", "Marathi", "Bengali",
]

_LANG_PATTERNS = {
    "Hindi":   re.compile(r"\b(hindi|हिंदी|हिन्दी)\b", re.I),
    "Tamil":   re.compile(r"\b(tamil|தமிழ்)\b", re.I),
    "Kannada": re.compile(r"\b(kannada|ಕನ್ನಡ)\b", re.I),
    "Telugu":  re.compile(r"\b(telugu|తెలుగు)\b", re.I),
    "Marathi": re.compile(r"\b(marathi|मराठी)\b", re.I),
    "Bengali": re.compile(r"\b(bengali|বাংলা)\b", re.I),
    "English": re.compile(r"\b(english)\b", re.I),
}


def detect_language(text: str) -> str | None:
    for lang, pattern in _LANG_PATTERNS.items():
        if pattern.search(text):
            return lang
    return None


def summary_prompt(transcript: str, language: str = "English") -> str:
    return f"""You are summarizing a YouTube video transcript. Write the summary in {language}.

TRANSCRIPT:
{transcript}

Reply ONLY in {language}. Use EXACTLY this structure — no extra text before or after:

🎥 VIDEO SUMMARY

📌 KEY POINTS:
1. [First key point from the video]
2. [Second key point from the video]
3. [Third key point from the video]
4. [Fourth key point from the video]
5. [Fifth key point from the video]

⏱ IMPORTANT TIMESTAMPS:
- [MM:SS] [Topic covered at this time]
- [MM:SS] [Topic covered at this time]
- [MM:SS] [Topic covered at this time]

🧠 CORE TAKEAWAY:
[One clear paragraph — the single most important insight from the video]"""


def qa_prompt(transcript: str, question: str, language: str = "English") -> str:
    return f"""You are a video Q&A assistant. Answer the question using ONLY the transcript below.
- If the answer is clearly in the transcript, answer helpfully and concisely in {language}.
- If the answer is NOT in the transcript, respond with exactly this line (translated to {language} if needed):
  "This topic is not covered in the video."
- Never guess or add outside knowledge.

TRANSCRIPT:
{transcript}

QUESTION: {question}

Answer in {language}:"""


def deepdive_prompt(transcript: str, language: str = "English") -> str:
    return f"""Provide a thorough analytical breakdown of this YouTube video in {language}.

TRANSCRIPT:
{transcript}

Structure your response as:
- Main topics covered (with detail)
- Key arguments or evidence presented
- How ideas connect to each other
- Any nuances, contradictions, or caveats
- Overall quality and depth of the content

Reply entirely in {language}."""


def actionpoints_prompt(transcript: str, language: str = "English") -> str:
    return f"""Extract clear, practical action items from this YouTube video in {language}.

TRANSCRIPT:
{transcript}

Format your response as:

✅ ACTION POINTS:
1. [Specific, actionable step]
2. [Specific, actionable step]
3. [Specific, actionable step]
(add more as needed)

Only include things a viewer can actually do or apply. Reply in {language}."""

