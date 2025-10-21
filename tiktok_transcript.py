#!/usr/bin/env python3
"""
TikTok Transcript Extractor
Extract subtitles from TikTok videos using yt-dlp and AssemblyAI
"""

import os
import sys
import json
import time
import argparse
import subprocess
from pathlib import Path
from typing import Optional, List, Dict
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

ASSEMBLYAI_API_KEY = os.environ.get("ASSEMBLYAI_API_KEY")


class TikTokTranscript:
    """Main class for extracting transcripts from TikTok videos"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or ASSEMBLYAI_API_KEY
        if not self.api_key:
            print("Warning: ASSEMBLYAI_API_KEY not set. STT will not be available.")

    def list_subtitles(self, url: str, cookies_file: Optional[str] = None) -> str:
        """
        List available subtitles for a video

        Args:
            url: TikTok video URL
            cookies_file: Optional path to cookies file

        Returns:
            String output from yt-dlp --list-subs
        """
        cmd = ["yt-dlp", "--list-subs", url]
        if cookies_file:
            cmd.extend(["--cookies", cookies_file])

        try:
            output = subprocess.check_output(cmd, text=True, stderr=subprocess.PIPE)
            return output
        except subprocess.CalledProcessError as e:
            print(f"Error listing subtitles: {e.stderr}")
            return ""

    def download_subtitles(
        self,
        url: str,
        langs: str = "zh.*,en.*",
        output_template: str = "%(id)s.%(ext)s",
        cookies_file: Optional[str] = None
    ) -> List[str]:
        """
        Download subtitles if available

        Args:
            url: TikTok video URL
            langs: Preferred languages (comma-separated)
            output_template: yt-dlp output template
            cookies_file: Optional path to cookies file

        Returns:
            List of downloaded subtitle file paths
        """
        cmd = [
            "yt-dlp",
            "--skip-download",
            "--write-subs",
            "--sub-langs", langs,
            "--convert-subs", "srt",
            "-o", output_template,
            url
        ]

        if cookies_file:
            cmd.extend(["--cookies", cookies_file])

        try:
            subprocess.check_call(cmd, stderr=subprocess.PIPE)
            # Find downloaded subtitle files
            srt_files = list(Path.cwd().glob("*.srt"))
            return [str(f) for f in srt_files]
        except subprocess.CalledProcessError as e:
            return []

    def get_audio_url(
        self,
        url: str,
        cookies_file: Optional[str] = None
    ) -> Optional[str]:
        """
        Extract audio stream URL from video

        Args:
            url: TikTok video URL
            cookies_file: Optional path to cookies file

        Returns:
            Temporary audio stream URL or None
        """
        cmd = ["yt-dlp", "-f", "bestaudio", "--get-url", url]

        if cookies_file:
            cmd.extend(["--cookies", cookies_file])

        try:
            output = subprocess.check_output(cmd, text=True, stderr=subprocess.PIPE)
            # Get the last line (audio URL)
            lines = output.strip().splitlines()
            return lines[-1] if lines else None
        except subprocess.CalledProcessError as e:
            print(f"Error getting audio URL: {e.stderr}")
            return None

    def transcribe_audio(
        self,
        audio_url: str,
        language_code: Optional[str] = None
    ) -> Dict:
        """
        Transcribe audio using AssemblyAI

        Args:
            audio_url: URL to audio file
            language_code: Optional language code (e.g., 'zh', 'en')

        Returns:
            Transcription result dictionary
        """
        if not self.api_key:
            raise ValueError("ASSEMBLYAI_API_KEY is required for transcription")

        # Submit transcription job
        payload = {"audio_url": audio_url}
        if language_code:
            payload["language_code"] = language_code

        headers = {
            "Authorization": self.api_key,
            "Content-Type": "application/json"
        }

        print("Submitting transcription job to AssemblyAI...")
        response = requests.post(
            "https://api.assemblyai.com/v2/transcript",
            headers=headers,
            data=json.dumps(payload),
            timeout=30
        )
        response.raise_for_status()
        job = response.json()

        # Poll for completion
        print(f"Transcription job ID: {job['id']}")
        print("Waiting for transcription to complete...")

        while True:
            status_response = requests.get(
                f"https://api.assemblyai.com/v2/transcript/{job['id']}",
                headers={"Authorization": self.api_key},
                timeout=15
            )
            status_response.raise_for_status()
            result = status_response.json()

            status = result["status"]

            if status == "completed":
                print("Transcription completed successfully!")
                return result
            elif status == "error":
                raise Exception(f"Transcription failed: {result.get('error')}")
            else:
                print(f"Status: {status}... (waiting 3 seconds)")
                time.sleep(3)

    def get_srt_from_transcript(self, transcript_id: str) -> str:
        """
        Get SRT formatted subtitles from transcript ID

        Args:
            transcript_id: AssemblyAI transcript ID

        Returns:
            SRT formatted subtitle text
        """
        if not self.api_key:
            raise ValueError("ASSEMBLYAI_API_KEY is required")

        response = requests.get(
            f"https://api.assemblyai.com/v2/transcript/{transcript_id}/subtitles",
            params={"format": "srt"},
            headers={"Authorization": self.api_key},
            timeout=30
        )
        response.raise_for_status()
        return response.text

    def process_video(
        self,
        url: str,
        output_file: Optional[str] = None,
        langs: str = "zh.*,en.*",
        language_code: Optional[str] = None,
        cookies_file: Optional[str] = None
    ) -> str:
        """
        Process a TikTok video to extract subtitles

        Args:
            url: TikTok video URL
            output_file: Optional output file path
            langs: Preferred subtitle languages
            language_code: Optional language code for STT
            cookies_file: Optional cookies file path

        Returns:
            Path to the generated subtitle file
        """
        print(f"Processing TikTok video: {url}\n")

        # Step 1: Try to get existing subtitles
        print("Step 1: Checking for existing subtitles...")
        subs_listing = self.list_subtitles(url, cookies_file)

        # Check if subtitles are available
        has_subs = any(tag in subs_listing.lower() for tag in ["available subtitles", "zh", "en"])

        if has_subs and subs_listing.strip():
            print("Found available subtitles. Downloading...")
            sub_files = self.download_subtitles(url, langs, cookies_file=cookies_file)

            if sub_files:
                print(f"\nSuccess! Downloaded subtitles: {sub_files}")

                # If output file specified, rename the first subtitle file
                if output_file:
                    os.rename(sub_files[0], output_file)
                    return output_file

                return sub_files[0]

        # Step 2: No subtitles available, use STT
        print("\nNo subtitles available. Proceeding with speech-to-text...")

        # Get audio URL
        print("Step 2: Extracting audio stream URL...")
        audio_url = self.get_audio_url(url, cookies_file)

        if not audio_url:
            raise Exception("Failed to extract audio URL from video")

        print(f"Audio URL obtained: {audio_url[:80]}...")

        # Transcribe audio
        print("\nStep 3: Transcribing audio with AssemblyAI...")
        result = self.transcribe_audio(audio_url, language_code)

        if result["status"] == "completed":
            print(f"\nTranscription preview:\n{result['text'][:400]}...\n")

            # Get SRT format
            srt_content = self.get_srt_from_transcript(result['id'])

            # Save to file
            output_path = output_file or "subtitles.srt"
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(srt_content)

            print(f"\nSuccess! Subtitles saved to: {output_path}")
            return output_path
        else:
            raise Exception(f"Transcription failed: {result.get('error')}")


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description="Extract subtitles from TikTok videos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s https://www.tiktok.com/@user/video/123456
  %(prog)s <url> --langs "zh.*,en.*" -o output.srt
  %(prog)s <url> --cookies cookies.txt --language-code zh
        """
    )

    parser.add_argument(
        "url",
        help="TikTok video URL"
    )
    parser.add_argument(
        "--langs",
        default="zh.*,en.*",
        help="Preferred subtitle languages (default: zh.*,en.*)"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output subtitle file path"
    )
    parser.add_argument(
        "--cookies",
        help="Path to cookies file for restricted videos"
    )
    parser.add_argument(
        "--language-code",
        help="Language code for AssemblyAI transcription (e.g., zh, en)"
    )

    args = parser.parse_args()

    # Validate cookies file if provided
    if args.cookies and not os.path.exists(args.cookies):
        print(f"Error: Cookies file not found: {args.cookies}")
        sys.exit(1)

    # Create transcript extractor
    extractor = TikTokTranscript()

    try:
        # Process the video
        output_path = extractor.process_video(
            url=args.url,
            output_file=args.output,
            langs=args.langs,
            language_code=args.language_code,
            cookies_file=args.cookies
        )

        print(f"\n{'='*60}")
        print(f"Subtitle file: {output_path}")
        print(f"{'='*60}")

    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
