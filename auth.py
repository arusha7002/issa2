import base64
from fastapi import APIRouter, Request, Response
from backend.database import get_mysql, images_collection
from facial_recognition_module import find_closest_match, build_encodings_cache

router = APIRouter()

# Built once at startup — avoids re-encoding on every login
_encodings_cache: dict = {}

def build_cache():
    """Call this once at server startup."""
    global _encodings_cache
    db_images = {}
    for doc in images_collection.find():
        img = doc["image"]
        if isinstance(img, (bytes, bytearray)):
            img = base64.b64encode(img).decode()
        db_images[doc["uid"]] = img
    _encodings_cache = build_encodings_cache(db_images)
    print(f"[AUTH] Encoding cache ready: {len(_encodings_cache)} users")

@router.post("/login")
async def login(request: Request, response: Response):
    body = await request.json()
    raw_image = body.get("image")

    if raw_image and "," in raw_image:
        raw_image = raw_image.split(",")[1]

    matched_uid = find_closest_match(raw_image, _encodings_cache)

    if matched_uid is None:
        return {"success": False, "message": "Face not recognised"}

    conn = get_mysql()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE uid = %s", (matched_uid,))
    user = cursor.fetchone()

    if not user:
        cursor.close()
        conn.close()
        return {"success": False, "message": "User not found in database"}

    cursor.execute("UPDATE users SET is_online = TRUE WHERE uid = %s", (matched_uid,))
    conn.commit()
    cursor.close()
    conn.close()

    request.session["uid"] = matched_uid
    return {"success": True, "uid": matched_uid, "name": user["name"]}