import os
import pickle
import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.http
from google.oauth2.credentials import Credentials

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def get_authenticated_service():
    creds = Credentials(
        None,
        refresh_token=os.environ["YOUTUBE_REFRESH_TOKEN"],
        client_id=os.environ["YOUTUBE_CLIENT_ID"],
        client_secret=os.environ["YOUTUBE_CLIENT_SECRET"],
        token_uri="https://oauth2.googleapis.com/token",
    )
    return googleapiclient.discovery.build("youtube", "v3", credentials=creds)


def upload_video(file_path, title, description):
    youtube = get_authenticated_service()

    body = {
        "snippet": {
            "title": title[:95],
            "description": description,
            "tags": ["shorts", "حقائق", "معلومات"],
            "categoryId": "24",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }

    media = googleapiclient.http.MediaFileUpload(
        file_path, chunksize=-1, resumable=True, mimetype="video/mp4"
    )

    request = youtube.videos().insert(
        part=",".join(body.keys()), body=body, media_body=media
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"تم رفع {int(status.progress() * 100)}%")

    print("تم الرفع بنجاح! Video ID:", response["id"])
    return response["id"]


if __name__ == "__main__":
    with open("output/title.txt", "r", encoding="utf-8") as f:
        title = f.read().strip()
    with open("output/description.txt", "r", encoding="utf-8") as f:
        description = f.read().strip()

    upload_video("output/final_video.mp4", title, description)
