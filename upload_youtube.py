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
    
    # قراءة البيانات من المتغيرات
    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")
    client_id = os.environ.get("YOUTUBE_CLIENT_ID")
    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
    
    # التحقق من وجود البيانات
    if not refresh_token:
        raise ValueError("❌ YOUTUBE_REFRESH_TOKEN غير موجود")
    if not client_id:
        raise ValueError("❌ YOUTUBE_CLIENT_ID غير موجود")
    if not client_secret:
        raise ValueError("❌ YOUTUBE_CLIENT_SECRET غير موجود")
    
    print(f"✅ Client ID: {client_id[:15]}...")
    print(f"✅ Refresh Token: موجود")
    
    # إنشاء الاعتماديات
    creds = Credentials(
        None,
        refresh_token=refresh_token,
        client_id=client_id,
        client_secret=client_secret,
        token_uri="https://oauth2.googleapis.com/token",
    )
    
    # إنشاء الخدمة
    service = googleapiclient.discovery.build("youtube", "v3", credentials=creds)
    print("✅ تم المصادقة بنجاح")
    
    # اختبار المصادقة
    try:
        request = service.channels().list(part="snippet", mine=True)
        response = request.execute()
        if response.get("items"):
            channel_name = response["items"][0]["snippet"]["title"]
            print(f"✅ القناة: {channel_name}")
        else:
            print("⚠️ لم يتم العثور على قناة")
    except Exception as e:
        print(f"⚠️ تحذير: {e}")
    
    return service


def upload_video(file_path, title, description):
    """رفع الفيديو إلى YouTube"""
    
    print("="*50)
    print("📤 بدء رفع الفيديو")
    print("="*50)
    
    # 1. التحقق من وجود الفيديو
    if not os.path.exists(file_path):
        print(f"❌ الملف غير موجود: {file_path}")
        print("\n📂 الملفات الموجودة:")
        if os.path.exists("output"):
            for f in os.listdir("output"):
                size = os.path.getsize(f"output/{f}") / 1024
                print(f"  - {f} ({size:.1f} KB)")
        else:
            print("  - مجلد output غير موجود")
        raise FileNotFoundError(f"الملف {file_path} غير موجود")
    
    # 2. معلومات الملف
    file_size = os.path.getsize(file_path) / (1024 * 1024)
    print(f"📁 حجم الملف: {file_size:.2f} MB")
    
    # 3. التحقق من حجم الملف
    if file_size > 256:
        print(f"⚠️ حجم الملف كبير جداً ({file_size:.2f} MB)، الحد الأقصى 256 MB")
        raise ValueError("الملف كبير جداً")
    
    # 4. إنشاء الخدمة
    youtube = get_authenticated_service()
    
    # 5. تحضير بيانات الفيديو
    body = {
        "snippet": {
            "title": title[:95] if title else "فيديو قصير",
            "description": description[:5000] if description else "فيديو قصير",
            "tags": ["shorts", "حقائق", "معلومات", "ثقافة", "تعليم"],
            "categoryId": "22",  # People & Blogs
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }
    
    print(f"📋 العنوان: {body['snippet']['title']}")
    print(f"📋 الوصف: {body['snippet']['description'][:50]}...")
    print(f"📋 الخصوصية: {body['status']['privacyStatus']}")
    
    # 6. رفع الفيديو
    print("\n⏳ جاري الرفع...")
    
    media = googleapiclient.http.MediaFileUpload(
        file_path,
        chunksize=10*1024*1024,  # 10MB
        resumable=True,
        mimetype="video/mp4"
    )
    
    request = youtube.videos().insert(
        part=",".join(body.keys()),
        body=body,
        media_body=media
    )
    
    # 7. متابعة الرفع
    response = None
    last_progress = 0
    
    while response is None:
        status, response = request.next_chunk()
        if status:
            progress = int(status.progress() * 100)
            if progress > last_progress:
                print(f"📤 الرفع: {progress}%")
                last_progress = progress
    
    # 8. النتيجة
    print("\n" + "="*50)
    print("✅ تم الرفع بنجاح!")
    print(f"🆔 Video ID: {response['id']}")
    print(f"🔗 الرابط: https://youtube.com/shorts/{response['id']}")
    print("="*50)
    
    # 9. حفظ السجل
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
        print(f"📂 المجلد الحالي: {os.getcwd()}")
        
        # قراءة العنوان
        try:
            with open("output/title.txt", "r", encoding="utf-8") as f:
                title = f.read().strip()
        except:
            title = "فيديو قصير - حقائق مذهلة"
            print("⚠️ استخدام عنوان افتراضي")
        
        # قراءة الوصف
        try:
            with open("output/description.txt", "r", encoding="utf-8") as f:
                description = f.read().strip()
        except:
            description = "فيديو قصير عن حقائق مذهلة\n#shorts #حقائق #معلومات"
            print("⚠️ استخدام وصف افتراضي")
        
        # رفع الفيديو
        video_path = "output/final_video.mp4"
        video_id = upload_video(video_path, title, description)
        
        # حفظ الـ Video ID
        with open("output/video_id.txt", "w", encoding="utf-8") as f:
            f.write(video_id)
        
        print("\n✅ اكتملت العملية بنجاح!")
        
    except Exception as e:
        print(f"\n❌ خطأ: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
