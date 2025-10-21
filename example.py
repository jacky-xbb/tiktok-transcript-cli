#!/usr/bin/env python3
"""
Example script showing how to use the TikTokTranscript class
"""

from tiktok_transcript import TikTokTranscript

def main():
    # Initialize the extractor
    extractor = TikTokTranscript()

    # Example 1: Extract subtitles from a TikTok video
    url = input("Enter TikTok video URL: ").strip()

    if not url:
        print("No URL provided, exiting...")
        return

    try:
        # Process the video (will try subtitles first, then STT)
        output_path = extractor.process_video(
            url=url,
            output_file="my_subtitles.srt",
            langs="zh.*,en.*",  # Prefer Chinese and English
            language_code=None   # Auto-detect language for STT
        )

        print(f"\nSuccess! Subtitles saved to: {output_path}")

        # Read and display the first few lines
        with open(output_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()[:20]  # First 20 lines
            print("\nPreview of subtitles:")
            print("".join(lines))

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
