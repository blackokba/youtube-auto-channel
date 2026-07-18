import os
import time
import googleapiclient.discovery
import googleapiclient.http
from google.oauth2.credentials import Credentials

from .config import Config
from .logger import Logger

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
MAX_RETRIES = 3


class YouTubeUploader:
    def __init__(self):
        self.client_id = Config.YOUTUBE_CLIENT_ID
        self.client_secret = Config.YOUTUBE_CLIENT_SECRET
        self.refresh_token = Config.YOUTUBE_REFRESH_TOKEN

        if not all([self.client_id, self.client_secret, self.refresh_token]):
            Logger.warning("YouTube credentials incomplete")

    def get_authenticated_service(self):
        if not all([self.client_id, self.client_secret, self.refresh_token]):
            raise ValueError("YouTube credentials not configured")

        creds = Credentials(
            None,
            refresh_token=self.refresh_token,
            client_id=self.client_id,
            client_secret=self.client_secret,
            token_uri="https://oauth2.googleapis.com/token",
        )

        return googleapiclient.discovery.build("youtube", "v3", credentials=creds)

    def _do_upload(self, video_path, title, description):
        file_size = os.path.getsize(video_path) / (1024 * 1024)
        Logger.info(f"File size: {file_size:.2f} MB")

        youtube = self.get_authenticated_service()

        body = {
            "snippet": {
                "title": title[:95] if title else "New Video",
                "description": description[:5000] if description else "",
                "tags": ["شورتس", "حقائق", "معلومات"],
                "categoryId": "22",
            },
            "status": {
                # Previously hardcoded to "public"/False regardless of .env settings
                "privacyStatus": Config.PRIVACY_STATUS,
                "selfDeclaredMadeForKids": Config.MAKE_FOR_KIDS,
            },
        }

        Logger.info(f"Title: {body['snippet']['title']}")
        Logger.info(f"Privacy: {body['status']['privacyStatus']}")

        media = googleapiclient.http.MediaFileUpload(
            video_path,
            chunksize=10 * 1024 * 1024,
            resumable=True,
            mimetype="video/mp4"
        )

        request = youtube.videos().insert(
            part=",".join(body.keys()),
            body=body,
            media_body=media
        )

        response = None
        last_progress = 0

        while response is None:
            status, response = request.next_chunk()
            if status:
                progress = int(status.progress() * 100)
                if progress > last_progress:
                    Logger.info(f"Upload progress: {progress}%")
                    last_progress = progress

        Logger.success("Upload successful!")
        Logger.info(f"Video ID: {response['id']}")
        Logger.info(f"https://youtube.com/shorts/{response['id']}")

        return response["id"]

    def upload_video(self, video_path, title, description):
        if not os.path.exists(video_path):
            Logger.error(f"File {video_path} not found")
            return None

        # Retry mechanism for failed uploads (previously missing entirely)
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                Logger.info(f"Uploading to YouTube (attempt {attempt}/{MAX_RETRIES})...")
                return self._do_upload(video_path, title, description)
            except Exception as e:
                Logger.error(f"Upload attempt {attempt} failed: {e}")
                if attempt < MAX_RETRIES:
                    wait = 5 * attempt
                    Logger.info(f"Retrying in {wait}s...")
                    time.sleep(wait)

        Logger.error("All upload attempts failed")
        return None
