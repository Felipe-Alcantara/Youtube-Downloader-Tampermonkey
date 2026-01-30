import sys
import subprocess
import os
import yt_dlp
from typing import List

from fastapi import FastAPI, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Custom logger to print messages to the console
class MyLogger:
    def debug(self, msg):
        # For yt-dlp, debug messages are often too verbose, so we might filter some
        if "[debug]" in msg:
            if "youtube_dl.downloader.common" in msg:
                return  # Suppress some common debug messages
            if "Enabling downloader" in msg:
                return # Suppress some common debug messages
        print(msg)

    def warning(self, msg):
        print(msg)

    def error(self, msg):
        print(msg)

app = FastAPI()

# Configure CORS to allow requests from any origin (for Tampermonkey script)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust this to specific origins if known, e.g., ["https://www.youtube.com"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def read_root():
    return {"message": "YouTube Downloader API is running"}

@app.post("/download")
async def download_youtube_video(youtube_url: str = Form(...)):
    """
    Endpoint to download a YouTube video.
    This will trigger yt-dlp and interact with the console for user input.
    """
    print(f"\n--- Initiating download for: {youtube_url} ---")

    # Options for retrieving video information
    ydl_opts_info = {
        'quiet': True,
        'no_warnings': True,
        'logger': MyLogger(),
    }

    try:
        # 1. Extract Video Information
        with yt_dlp.YoutubeDL(ydl_opts_info) as ydl:
            try:
                info_dict = ydl.extract_info(youtube_url, download=False)
            except yt_dlp.utils.DownloadError as e:
                raise HTTPException(status_code=500, detail=f"Failed to fetch video info: {e}")

            title = info_dict.get('title', 'Unknown Title')
            formats: List[dict] = info_dict.get('formats', [])
            
            # Identify available resolutions
            available_resolutions = set()
            for f in formats:
                if f.get('vcodec') != 'none' and f.get('height'):
                    available_resolutions.add(f['height'])
            
            sorted_resolutions = sorted(list(available_resolutions), reverse=True)

            print(f"\nVideo Found: {title}")
            print("Choose download quality:")

            # Build Menu Options
            menu_options = []

            # Option: Best Quality
            menu_options.append({
                'label': 'Best Quality (Video + Audio)',
                'format_str': 'bestvideo+bestaudio/best',
                'is_audio': False
            })

            # Option: Specific Resolutions (Prioritize standard ones)
            standard_res = [2160, 1440, 1080, 720, 480, 360]
            for res in standard_res:
                if res in sorted_resolutions:
                    menu_options.append({
                        'label': f'{res}p (MP4/MKV)',
                        'format_str': f'bestvideo[height={res}]+bestaudio/best[height={res}]',
                        'is_audio': False
                    })

            # Option: MP3
            menu_options.append({
                'label': 'Audio Only (MP3)',
                'format_str': 'bestaudio/best',
                'is_audio': True
            })

            # Display Menu
            for i, opt in enumerate(menu_options):
                print(f"{i+1}. {opt['label']}")

            # User Selection Loop
            selected_index = -1
            while True:
                try:
                    user_input = input("Select an option (number) or 'q' to cancel: ").strip()
                    if user_input.lower() == 'q':
                        print("Download cancelled.")
                        return {"message": "Download cancelled by user."}
                    
                    selected_index = int(user_input) - 1
                    if 0 <= selected_index < len(menu_options):
                        break
                    else:
                        print(f"Please enter a number between 1 and {len(menu_options)}.")
                except ValueError:
                    print("Invalid input. Please enter a number.")

            selection = menu_options[selected_index]
            print(f"\n--- Selected: {selection['label']} ---")

            # 2. Configure Download Options
            ydl_opts_download = {
                'format': selection['format_str'],
                'noplaylist': True,
                'logger': MyLogger(),
                'progress_hooks': [lambda d: print(f"Status: {d['status']}") if d['status'] == 'finished' else None],
                'outtmpl': '%(title)s.%(ext)s',
                
                # Disable metadata downloading as requested
                'writedescription': False,
                'writeinfojson': False,
                'writesubtitles': False,
                'writeautomaticsub': False,
                'embedsubtitles': False,
                'embedthumbnail': False,
                'addmetadata': False,
                
                'ignoreerrors': True,
                'sleep_interval': 2,
            }

            # Handle MP3 conversion
            if selection['is_audio']:
                ydl_opts_download['postprocessors'] = [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }]
            else:
                # Merge into MP4 for video compatibility
                ydl_opts_download['merge_output_format'] = 'mp4'

            # 3. Perform Download
            with yt_dlp.YoutubeDL(ydl_opts_download) as download_ydl:
                download_ydl.download([youtube_url])

            print(f"--- Download complete for {youtube_url} ---")
            return {"message": f"Download completed: {selection['label']}"}

    except HTTPException as e:
        print(f"HTTP Error: {e.detail}")
        raise e
    except Exception as e:
        print(f"Unexpected Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

def check_and_install_dependencies():
    requirements_file = "requirements.txt"
    if not os.path.exists(requirements_file):
        print(f"Warning: '{requirements_file}' not found. Skipping dependency check.")
        return

    print("Checking and installing dependencies...")
    try:
        # Use pip to install packages listed in requirements.txt
        # This will only install packages that are not already present
        process = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-r", requirements_file],
            capture_output=True,
            text=True,
            check=True
        )
        if process.stdout:
            print("Pip stdout:")
            print(process.stdout)
        if process.stderr:
            print("Pip stderr:")
            print(process.stderr)
        print("Dependencies check and installation complete.")
    except subprocess.CalledProcessError as e:
        print(f"Error during dependency installation: {e}")
        print("Pip stdout (error):")
        print(e.stdout)
        print("Pip stderr (error):")
        print(e.stderr)
        sys.exit(1) # Exit if dependencies cannot be installed
    except Exception as e:
        print(f"An unexpected error occurred during dependency check: {e}")
        sys.exit(1)

def start_server():
    # When bundled as a PyInstaller executable (frozen), installed dependencies
    # are already included. Skip runtime pip installation to avoid blocking
    # or network operations at startup.
    if not getattr(sys, "frozen", False):
        check_and_install_dependencies() # Call this before uvicorn.run
    else:
        print("Running as frozen executable; skipping dependency installation check.")

    # Use 0.0.0.0 to listen on all available network interfaces
    # The default port for uvicorn is 8000
    print("Starting FastAPI server on http://0.0.0.0:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)

if __name__ == "__main__":
    start_server()
