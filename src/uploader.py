import os
import json
import sys
import time
from datetime import datetime
import googleapiclient.discovery
import googleapiclient.http
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


class YouTubeUploader:
    def __init__(self):
        self.client_id = os.environ.get("YOUTUBE_CLIENT_ID")
        self.client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
        self.refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")
        
        if not all([self.client_id, self.client_secret, self.refresh_token]):
            print("⚠️ بيانات YouTube غير مكتملة")

    def get_authenticated_service(self):
        """إنشاء خدمة YouTube"""
        if not all([self.client_id, self.client_secret, self.refresh_token]):
            raise ValueError("❌ بيانات YouTube غير مكتملة")
        
        creds = Credentials(
            None,
            refresh_token=self.refresh_token,
            client_id=self.client_id,
            client_secret=self.client_secret,
            token_uri="https://oauth2.googleapis.com/token",
        )
        
        return googleapiclient.discovery.build("youtube", "v3", credentials=creds)

    def upload_video(self, video_path, title, description):
        """رفع الفيديو إلى YouTube"""
        try:
            print("="*50)
            print("📤 رفع الفيديو إلى YouTube")
            print("="*50)
            
            if not os.path.exists(video_path):
                raise FileNotFoundError(f"الملف {video_path} غير موجود")
            
            file_size = os.path.getsize(video_path) / (1024 * 1024)
            print(f"📁 حجم الملف: {file_size:.2f} MB")
            
            youtube = self.get_authenticated_service()
            
            body = {
                "snippet": {
                    "title": title[:95] if title else "فيديو جديد",
                    "description": description[:5000] if description else "",
                    "tags": ["شورتس", "حقائق", "معلومات"],
                    "categoryId": "22",
                },
                "status": {
                    "privacyStatus": "public",
                    "selfDeclaredMadeForKids": False,
                },
            }
            
            print(f"📋 العنوان: {body['snippet']['title']}")
            print(f"📋 الخصوصية: {body['status']['privacyStatus']}")
            
            media = googleapiclient.http.MediaFileUpload(
                video_path,
                chunksize=10*1024*1024,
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
                        print(f"📤 الرفع: {progress}%")
                        last_progress = progress
            
            print("\n" + "="*50)
            print("✅ تم الرفع بنجاح!")
            print(f"🆔 Video ID: {response['id']}")
            print(f"🔗 https://youtube.com/shorts/{response['id']}")
            print("="*50)
            
            return response["id"]
            
        except Exception as e:
            print(f"❌ خطأ في الرفع: {e}")
            return None
