# 🎬 YouTube Auto AI Channel - 100% Open Source

Chaîne YouTube automatisée **100% gratuite et open source** avec animations 2D motion graphics.

## ✨ Features

✅ **AI Story Generation** - Groq API (Llama 3.3 70B) - gratuit et ultra-rapide
✅ **2D Motion Graphics** - Manim (style 3Blue1Brown) - animations professionnelles
✅ **Natural Voice** - Piper TTS (offline, multilingue)
✅ **Multi-language** - 9 langues supportées
✅ **7 Video Formats** - Facts, Quiz, Would-You-Rather, Ranking, Text-Message, News, Epic Quiz
✅ **Auto Upload** - YouTube API
✅ **Scheduling** - GitHub Actions toutes les 6h
✅ **100% Free** - Aucune API payante requise

## 🔑 Secrets GitHub nécessaires

| Secret | Où l'obtenir |
|--------|-------------|
| `GROQ_API_KEY` | [console.groq.com](https://console.groq.com) - gratuit |
| `YOUTUBE_CLIENT_ID` | Google Cloud Console |
| `YOUTUBE_CLIENT_SECRET` | Google Cloud Console |
| `YOUTUBE_REFRESH_TOKEN` | OAuth flow YouTube |
| `DISCORD_WEBHOOK_URL` | Discord (optionnel) |

## 🚀 Usage

```bash
# Local
python main.py --once

# Forcer langue/format
python main.py --topic "space" --lang en --format quiz

# Test connections
python main.py --test

# Stats
python main.py --stats
```

## 📦 Stack technique

| Composant | Technologie | Coût |
|-----------|-------------|------|
| LLM | Groq (Llama 3.3 70B) | **Gratuit** |
| Animation 2D | Manim | **Gratuit** |
| TTS | Piper | **Gratuit** |
| Montage | MoviePy | **Gratuit** |
| Upload | YouTube API | Quota gratuit |

## 🎨 Formats de vidéo

- **facts** - "Did you know?" avec texte cinétique
- **quiz** - QCM avec révélation dramatique
- **would_you_rather** - Dilemme écran partagé
- **ranking** - Top-N countdown
- **text_message** - Conversation SMS bulles
- **news** - Breaking News style journal
- **epic_quiz** - Quiz 3 niveaux difficulté croissante
