import yt_dlp
import os


def extract_audio(url):
    os.makedirs("temp", exist_ok=True)

    output_path = "temp/audio.mp3"

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": "temp/audio.%(ext)s",

        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],

        "noplaylist": True,
        "quiet": False,
        "no_warnings": False,

        # Helps yt-dlp behave more like a normal browser
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/140.0.0.0 Safari/537.36"
            )
        }
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])

    return output_path