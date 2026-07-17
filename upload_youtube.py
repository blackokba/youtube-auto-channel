import os
import time
import json
import sys
from datetime import datetime
import googleapiclient.discovery
import googleapiclient.http
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_authenticated_service():
    """إنشاء خدمة YouTube"""
    print("🔑 جاري المصادقة مع YouTube...")
    
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")
    client_id = os.environ.get("YOUTUBE_CLIENT_ID")
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
    
    if not refresh_token:
        raise ValueError("❌ YOUTUBE_REFRESH_TOKEN غير موجود")
    if not client_id:
        raise ValueError("❌ YOUTUBE_CLIENT_ID غير موجود")
    if not client_secret:
        raise ValueError("❌ YOUTUBE_CLIENT_SECRET غير موجود")
    
    creds = Credentials(
        None,
        refresh_token=refresh_token,
        client_id=client_id,
        client_secret=client_secret,
        token_uri="https://oauth2.googleapis.com/token",
    )
    
    return googleapiclient.discovery.build("youtube", "v3", credentials=creds)


def upload_video(file_path, title, description):
    """رفع الفيديو إلى YouTube"""
    print("="*50)
    print("📤 بدء رفع الفيديو")
    print("="*50)
    
    if not os.path.exists(file_path):
        print(f"❌ الملف غير موجود: {file_path}")
        raise FileNotFoundError(f"الملف {file_path} غير موجود")
    
    file_size = os.path.getsize(file_path) / (1024 * 1024)
    print(f"📁 حجم الملف: {file_size:.2f} MB")
    
    youtube = get_authenticated_service()
    
    body = {
        "snippet": {
            "title": title[:95] if title else "فيديو جديد",
            "description": description[:5000] if description else "",
            "tags": ["شورتس", "حقائق", "معلومات", "قصة", "كرتون", "رسوم_متحركة"],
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
        file_path,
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
    print(f"🔗 الرابط: https://youtube.com/shorts/{response['id']}")
    print("="*50)
    
    log_data = {
        "last_upload": datetime.now().isoformat(),
        "video_id": response["id"],
        "title": title,
        "url": f"https://youtube.com/shorts/{response['id']}"
    }
    
    with open("output/upload_log.json", "w", encoding="utf-8") as f:
        json.dump(log_data, f, ensure_ascii=False, indent=2)
    
    return response["id"]


def main():
    try:
        print("🚀 بدء عملية رفع الفيديو")
        
        with open("output/title.txt", "r", encoding="utf-8") as f:
            title = f.read().strip()
        with open("output/description.txt", "r", encoding="utf-8") as f:
            description = f.read().strip()
        
        video_id = upload_video("output/final_video.mp4", title, description)
        
        with open("output/video_id.txt", "w", encoding="utf-8") as f:
            f.write(video_id)
        
        print("✅ اكتملت العملية بنجاح!")
        
    except Exception as e:
        print(f"❌ خطأ: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
