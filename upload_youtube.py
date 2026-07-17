import os
import time
import json
from datetime import datetime
import googleapiclient.discovery
import googleapiclient.http
from google.oauth2.credentials import Credentials
from google.auth.exceptions import RefreshError

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_authenticated_service(max_retries=3):
    """إنشاء خدمة YouTube مع إعادة المحاولة"""
    for attempt in range(max_retries):
        try:
            print(f"🔑 محاولة المصادقة {attempt+1}/{max_retries}")
            
            # محاولة القراءة من متغيرات البيئة
            refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")
            client_id = os.environ.get("YOUTUBE_CLIENT_ID")
            client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
            
            # إذا لم توجد في البيئة، حاول القراءة من ملف .env
            if not all([refresh_token, client_id, client_secret]):
                try:
                    from dotenv import load_dotenv
                    load_dotenv()
                    refresh_token = os.environ.get("YOUTUBE_REFRESH_TOKEN")
                    client_id = os.environ.get("YOUTUBE_CLIENT_ID")
                    client_secret = os.environ.get("YOUTUBE_CLIENT_SECRET")
                except ImportError:
                    pass
            
            if not all([refresh_token, client_id, client_secret]):
                raise ValueError("❌ متغيرات YouTube غير موجودة في البيئة")
            
            creds = Credentials(
                None,
                refresh_token=refresh_token,
                client_id=client_id,
                client_secret=client_secret,
                token_uri="https://oauth2.googleapis.com/token",
            )
            
            service = googleapiclient.discovery.build("youtube", "v3", credentials=creds)
            print("✅ تم المصادقة بنجاح")
            return service
            
        except Exception as e:
            print(f"❌ فشل المصادقة (محاولة {attempt+1}): {e}")
            if attempt < max_retries - 1:
                time.sleep(3)
    
    raise Exception("❌ تعذر المصادقة مع YouTube بعد عدة محاولات")


def check_last_upload(hours_required=5):
    """التحقق من آخر رفع لتجنب التكرار"""
    log_file = "output/upload_log.json"
    if not os.path.exists(log_file):
        return False
    
    try:
        with open(log_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            last_upload = datetime.fromisoformat(data["last_upload"])
            hours_since = (datetime.now() - last_upload).total_seconds() / 3600
            if hours_since < hours_required:
                print(f"⏳ آخر رفع كان قبل {hours_since:.1f} ساعات، انتظر حتى {hours_required} ساعات")
                return True
    except:
        pass
    return False


def upload_video(file_path, title, description, max_retries=3):
    """رفع الفيديو مع إعادة المحاولة"""
    print(f"📤 بدء رفع الفيديو: {title}")
    
    youtube = get_authenticated_service()
    
    body = {
        "snippet": {
            "title": title[:95] if title else "فيديو قصير",
            "description": description[:5000] if description else "",
            "tags": ["shorts", "حقائق", "معلومات", "ثقافة", "تعليم", "shortsarab"],
            "categoryId": "24",  # Entertainment
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }
    
    # التحقق من وجود الملف
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"❌ الملف غير موجود: {file_path}")
    
    file_size = os.path.getsize(file_path) / (1024 * 1024)  # بالميجابايت
    print(f"📁 حجم الملف: {file_size:.2f} MB")
    
    if file_size > 256:
        print(f"⚠️ حجم الملف كبير ({file_size:.2f} MB)، قد يفشل الرفع")
    
    media = googleapiclient.http.MediaFileUpload(
        file_path, 
        chunksize=10*1024*1024,  # 10MB لكل قطعة
        resumable=True, 
        mimetype="video/mp4"
    )
    
    request = youtube.videos().insert(
        part=",".join(body.keys()), 
        body=body, 
        media_body=media
    )
    
    for attempt in range(max_retries):
        try:
            print(f"🔄 محاولة الرفع {attempt+1}/{max_retries}")
            response = None
            last_progress = 0
            
            while response is None:
                status, response = request.next_chunk()
                if status:
                    progress = int(status.progress() * 100)
                    if progress > last_progress:
                        print(f"📤 جاري الرفع: {progress}%")
                        last_progress = progress
            
            print(f"✅ تم الرفع بنجاح!")
            print(f"🆔 Video ID: {response['id']}")
            print(f"🔗 الرابط: https://youtube.com/shorts/{response['id']}")
            print(f"📺 الرابط العادي: https://youtube.com/watch?v={response['id']}")
            
            # تسجيل الرفع
            with open("output/upload_log.json", "w", encoding="utf-8") as f:
                json.dump({
                    "last_upload": datetime.now().isoformat(),
                    "video_id": response['id'],
                    "title": title
                }, f, ensure_ascii=False, indent=2)
            
            return response["id"]
            
        except Exception as e:
            print(f"❌ فشل الرفع (محاولة {attempt+1}): {e}")
            if attempt < max_retries - 1:
                print("⏳ انتظار 10 ثواني قبل إعادة المحاولة...")
                time.sleep(10)
    
    raise Exception("❌ تعذر رفع الفيديو بعد عدة محاولات")


def main():
    try:
        print("🚀 بدء عملية رفع الفيديو...")
        
        # التحقق من آخر رفع
        if check_last_upload(5):  # 5 ساعات
            print("⚠️ تم الرفع مؤخراً، تخطي")
            return
        
        # قراءة البيانات
        try:
            with open("output/title.txt", "r", encoding="utf-8") as f:
                title = f.read().strip()
        except FileNotFoundError:
            title = "فيديو قصير - حقائق مذهلة"
            print("⚠️ ملف title.txt غير موجود، استخدام عنوان افتراضي")
        
        try:
            with open("output/description.txt", "r", encoding="utf-8") as f:
                description = f.read().strip()
        except FileNotFoundError:
            description = "فيديو قصير عن حقائق مذهلة\n#shorts #حقائق #معلومات"
            print("⚠️ ملف description.txt غير موجود، استخدام وصف افتراضي")
        
        print(f"📹 عنوان الفيديو: {title}")
        print(f"📝 طول الوصف: {len(description)} حرف")
        
        # التحقق من وجود الفيديو
        if not os.path.exists("output/final_video.mp4"):
            print("❌ ملف الفيديو غير موجود: output/final_video.mp4")
            return
        
        # رفع الفيديو
        video_id = upload_video("output/final_video.mp4", title, description)
        
        # حفظ video_id
        with open("output/video_id.txt", "w", encoding="utf-8") as f:
            f.write(video_id)
        
        print("✅ اكتملت عملية الرفع بنجاح!")
        return video_id
            
    except Exception as e:
        print(f"❌ خطأ في الرفع: {e}")
        import traceback
        traceback.print_exc()
        raise


if __name__ == "__main__":
    main()
