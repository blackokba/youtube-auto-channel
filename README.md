
# 🎬 YouTube Auto AI Channel

A fully autonomous AI-powered YouTube automation system that generates, produces, and uploads engaging short-form videos to YouTube automatically.

## ✨ Features

✅ **AI Story Generation** - Uses Google Gemini API to create engaging stories (falls back to built-in stories if no key is set)
✅ **Multi-language, automatically** - Each run picks a random language from `LANGUAGES` in `.env` and generates the voice, script, and hashtags in that language
✅ **Multiple Video Formats** - Facts/trivia, quiz, would-you-rather, Top-N ranking countdowns, text-message stories, and news-style shorts - one is picked at random each run (or force one with `--format`)
✅ **Trending Topic Discovery** - Pulls live Google Trends data per language, shapes it into a topic with AI, and falls back to AI-brainstormed or static topics if trends aren't available
✅ **Automatic Image Search** - Fetches relevant images from Pexels (falls back to generated backgrounds)
✅ **Natural Voice** - Text-to-speech with Edge-TTS and gTTS, voice selected per language
✅ **Video Generation** - Combines images, text overlays, and audio into YouTube Shorts
✅ **Auto Upload** - Automatically uploads to YouTube
✅ **Scheduling** - Schedule videos to generate/upload at regular intervals
✅ **Error Handling** - Retry mechanism for failed uploads
✅ **Notifications** - Discord webhook support for real-time updates
✅ **Logging** - Comprehensive logging system
✅ **Statistics** - Track uploaded videos and channel stats

## 📋 Requirements

- Python 3.8+
- YouTube API credentials
- Google Gemini API key
- Pexels API key

## 🚀 Installation

1. **Clone the repository**
```bash
git clone https://github.com/blackokba/youtube-auto-channel.git
cd youtube-auto-channel
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment variables**
```bash
cp .env.example .env
```
(Note: this file previously shipped as `_env.example` by mistake, which
broke this exact command — it's now correctly named `.env.example`.)

Edit `.env` with your API keys and preferences.

## 🔑 API Setup

### 1. YouTube API
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project
3. Enable YouTube Data API v3
4. Create OAuth 2.0 credentials (Desktop app)
5. Download the credentials JSON file
6. Follow the authentication flow to get refresh token
7. Add to `.env`:
```
YOUTUBE_CLIENT_ID=your_client_id
YOUTUBE_CLIENT_SECRET=your_client_secret
YOUTUBE_REFRESH_TOKEN=your_refresh_token
```

### 2. Google Gemini API (optional)
1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Create an API key
3. Add to `.env`:
```
GEMINI_API_KEY=your_gemini_api_key
```
If this is left unset, the generator automatically falls back to a small
set of built-in stories/templates, so the pipeline still works without it.

### 3. Pexels API
1. Go to [Pexels API](https://www.pexels.com/api/)
2. Sign up and get API key
3. Add to `.env`:
```
PEXELS_API_KEY=your_pexels_api_key
```

### 4. Discord Webhook (Optional)
1. Create a Discord server/channel
2. Get the webhook URL
3. Add to `.env`:
```
DISCORD_WEBHOOK_URL=your_webhook_url
```

## 📝 Configuration

Edit `.env` file to customize:

```ini
# Languages to rotate through - one is picked at random each run
LANGUAGES=ar,en,fr

# Video formats to rotate through - one is picked at random each run
# Available: facts, quiz, would_you_rather, ranking, text_message, news
VIDEO_FORMATS=facts,quiz,would_you_rather,ranking,text_message,news,epic_quiz

# Video settings
VIDEO_QUALITY=high  # low, medium, high
VIDEO_DURATION=30   # seconds

# Scheduling
SCHEDULE_INTERVAL=24  # hours (0 to disable)
AUTO_UPLOAD=true

# YouTube settings
PRIVACY_STATUS=public  # public, unlisted, private
MAKE_FOR_KIDS=false

# Notifications
DISCORD_WEBHOOK_URL=your_webhook_url
```

## 💻 Usage

### Generate and Upload One Video
```bash
python main.py --once
```

### Generate Video for Specific Topic
```bash
python main.py --topic "Amazing facts about animals"
```

### Force a Specific Language and/or Format
```bash
python main.py --topic "space exploration" --lang en --format quiz
```

### Run in Scheduling Mode
```bash
python main.py --schedule
```

### Show Configuration
```bash
python main.py --config
```

### Test API Connections
```bash
python main.py --test
```

### Get Channel Statistics
```bash
python main.py --stats
```

### List Available Topics
```bash
python main.py --list-topics
```

## 📊 File Structure

```
youtube-auto-channel/
├── main.py                 # Main entry point
├── config.py              # Configuration management
├── requirements.txt       # Python dependencies
├── .env.example          # Environment template
├── topics.txt            # Video topics list
├── README.md             # Documentation
├── src/
│   ├── __init__.py
│   ├── logger.py         # Logging system
│   ├── generator.py      # Video generation
│   ├── uploader.py       # YouTube upload
│   ├── scheduler.py      # Scheduling system
│   ├── notifications.py  # Notifications
│   ├── topic_finder.py    # Live trending-topic discovery (Trends -> AI -> static)
│   ├── content_types.py   # AI content generation for quiz/wyr/ranking/text_message/news
│   ├── visual_formats.py  # Frame rendering for quiz/wyr/ranking/text_message/news
│   ├── render_utils.py    # Shared PIL text/drawing helpers
│   └── gemini_integration.py  # Gemini AI
├── output/               # Generated videos
├── logs/                 # Log files
└── data/                 # Stored data (topics, videos)
```

## 🤖 How It Works

1. **Language Selection** - Randomly picks one language from `LANGUAGES` in `.env` for this run
2. **Topic Discovery** - Pulls a live trending search for that language from Google Trends, shapes it into a facts/trivia topic with AI; falls back to an AI-brainstormed topic, then the static `topics.txt` list, if trends aren't available
3. **Story Generation** - Uses Gemini API to create an engaging script in the chosen language (falls back to built-in templates)
4. **Image Search** - Searches Pexels for relevant images
5. **Audio Generation** - Converts the script to speech using a language-matched Edge-TTS voice
6. **Video Creation** - Combines images with audio and text
7. **Upload** - Automatically uploads to YouTube Shorts with language-appropriate hashtags
8. **Notifications** - Sends updates to Discord
9. **Scheduling** - Repeats the whole process at scheduled intervals

## 📈 Logging and Monitoring

Logs are saved to `logs/` directory with daily files. Check logs for:
- Generation progress
- API errors
- Upload status
- Failed topics

## 🔄 Scheduling Examples

**Every 24 hours:**
```
SCHEDULE_INTERVAL=24
```

**Every 12 hours:**
```
SCHEDULE_INTERVAL=12
```

**Every 6 hours:**
```
SCHEDULE_INTERVAL=6
```

**Disable scheduling (manual only):**
```
SCHEDULE_INTERVAL=0
```

## ⚠️ Troubleshooting

### Videos Not Uploading
- Check YouTube API credentials in `.env`
- Verify refresh token is valid
- Check channel quota

### API Key Errors
- Ensure all required API keys are in `.env`
- Verify API keys are valid
- Check API quotas in respective dashboards

### Image Download Fails
- Check Pexels API key
- Verify internet connection
- Check if topics are searchable

### Audio Generation Issues
- Try both Edge-TTS and gTTS options
- Check internet connection
- Verify TTS services are accessible

## 📞 Support

- Check logs in `logs/` directory
- Run `python main.py --test` to verify connections
- Review `.env` configuration

## 📄 License

This project is open source.

## 🎯 Tips for Success

1. **Quality Topics** - Keep `topics.txt` updated with engaging topics
2. **Regular Uploads** - Set appropriate `SCHEDULE_INTERVAL`
3. **Monitor Performance** - Check stats regularly with `--stats`
4. **Backup Configuration** - Save your `.env` file securely
5. **Check Logs** - Monitor logs for any issues

## 🚀 What's New

✨ **v2.0 Updates:**
- Gemini AI story generation
- Scheduling system
- Discord notifications
- Configuration management
- Comprehensive logging
- Error retry mechanism
- Multi-language support
- Channel statistics
- Better error handling

---

**Created with ❤️ for content creators**
