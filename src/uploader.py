"""
uploader.py - YouTubeUploader: يرفع الفيديو النهائي لقناة اليوتيوب عبر
YouTube Data API v3، بمصادقة OAuth2 (refresh token)، مع إعادة محاولة تلقائية.
"""
import os
import time

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

from src.config import Config
from src.logger import Logger

TOKEN_URI = "https://oauth2.googleapis.com/token"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
MAX_RETRIES = 3


class YouTubeUploader:
    def __init__(self):
        self._service = None

    def get_authenticated_service(self):
        if self._service:
            return self._service

        if not all([Config.YOUTUBE_CLIENT_ID, Config.YOUTUBE_CLIENT_SECRET,
                    Config.YOUTUBE_REFRESH_TOKEN]):
            raise RuntimeError("Missing YouTube OAuth credentials in environment")

        creds = Credentials(
            token=None,
            refresh_token=Config.YOUTUBE_REFRESH_TOKEN,
            token_uri=TOKEN_URI,
            client_id=Config.YOUTUBE_CLIENT_ID,
            client_secret=Config.YOUTUBE_CLIENT_SECRET,
            scopes=SCOPES,
        )
        creds.refresh(Request())

        self._service = build("youtube", "v3", credentials=creds)
        return self._service

    def upload_video(self, video_path, title, description="", tags=None,
                      category_id="24", privacy=None, is_short=True, thumbnail_path=None):
        """
        كيرجّع video_id عند النجاح، أو None عند فشل كل المحاولات.
        """
        tags = tags or ["shorts"]
        privacy = privacy or Config.UPLOAD_PRIVACY

        if is_short and "#shorts" not in title.lower() and "shorts" not in [t.lower() for t in tags]:
            title = f"🚨 #shorts {title}"

        body = {
            "snippet": {
                "title": title[:100],
                "description": description,
                "tags": tags,
                "categoryId": category_id,
            },
            "status": {
                "privacyStatus": privacy,
                "selfDeclaredMadeForKids": False,
            },
        }

        file_size_mb = os.path.getsize(video_path) / (1024 * 1024)

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                Logger.info(f"Uploading to YouTube (attempt {attempt}/{MAX_RETRIES})...")
                Logger.info(f"File size: {file_size_mb:.2f} MB")
                Logger.info(f"Title: {title}")
                Logger.info(f"Tags: {tags}")
                Logger.info(f"Privacy: {privacy}")

                service = self.get_authenticated_service()
                media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)
                request = service.videos().insert(
                    part="snippet,status", body=body, media_body=media
                )

                response = None
                while response is None:
                    status, response = request.next_chunk()

                video_id = response.get("id")
                if video_id and thumbnail_path and os.path.exists(thumbnail_path):
                    self._set_thumbnail(service, video_id, thumbnail_path)
                return video_id

            except HttpError as e:
                Logger.error(f"Upload attempt {attempt} failed: {e}")
                self._service = None  # فرض إعادة المصادقة فالمحاولة الجاية
                if attempt < MAX_RETRIES:
                    wait = 5 * attempt
                    Logger.info(f"Retrying in {wait}s...")
                    time.sleep(wait)
            except Exception as e:
                Logger.error(f"Upload attempt {attempt} failed: {e}")
                self._service = None
                if attempt < MAX_RETRIES:
                    wait = 5 * attempt
                    Logger.info(f"Retrying in {wait}s...")
                    time.sleep(wait)

        Logger.error("All upload attempts failed")
        return None

    @staticmethod
    def _set_thumbnail(service, video_id, thumbnail_path):
        """يرفع الصورة المصغرة (تحتاج قناة موثّقة). فشلها لا يلغي الرفع."""
        try:
            service.thumbnails().set(
                videoId=video_id, media_body=MediaFileUpload(thumbnail_path, mimetype="image/jpeg")
            ).execute()
            Logger.success("Custom thumbnail uploaded")
        except Exception as e:
            Logger.warning(f"Thumbnail upload skipped (channel may need verification): {e}")
