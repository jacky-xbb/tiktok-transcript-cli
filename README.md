# TikTok Transcript CLI

A command-line tool to extract subtitles from TikTok videos. It first attempts to download existing subtitles, and if unavailable, uses AssemblyAI for speech-to-text transcription.

## Features

- Extract existing subtitles from TikTok videos (if available)
- Fallback to AssemblyAI speech-to-text when subtitles are unavailable
- Support for multiple languages
- Output in SRT format
- Simple command-line interface

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd tiktok-transcript-cli
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up your AssemblyAI API key:
```bash
export ASSEMBLYAI_API_KEY="your-api-key-here"
```

Or create a `.env` file:
```
ASSEMBLYAI_API_KEY=your-api-key-here
```

## Usage

Basic usage:
```bash
python tiktok_transcript.py <tiktok-url>
```

With language preferences:
```bash
python tiktok_transcript.py <tiktok-url> --langs "zh.*,en.*"
```

Specify output file:
```bash
python tiktok_transcript.py <tiktok-url> -o output.srt
```

With cookies (for restricted videos):
```bash
python tiktok_transcript.py <tiktok-url> --cookies cookies.txt
```

## Options

- `url`: TikTok video URL (required)
- `--langs`: Preferred subtitle languages (default: "zh.*,en.*")
- `-o, --output`: Output file name (default: auto-generated)
- `--cookies`: Path to cookies file for restricted videos
- `--language-code`: Language code for AssemblyAI transcription

## How It Works

1. **Subtitle Check**: First attempts to download existing subtitles using yt-dlp
2. **Audio Extraction**: If no subtitles are available, extracts audio stream URL
3. **Transcription**: Sends audio URL to AssemblyAI for speech-to-text
4. **SRT Generation**: Generates and saves subtitles in SRT format

## Requirements

- Python 3.9+
- yt-dlp
- AssemblyAI API key
- Internet connection

## Notes

- Some TikTok videos may have burned-in subtitles that cannot be extracted
- Audio stream URLs are temporary and expire after a few minutes
- For restricted videos, you may need to provide cookies from an authenticated session
- Rate limiting applies for both TikTok and AssemblyAI APIs

## License

MIT
