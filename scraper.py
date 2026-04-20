import csv
import base64
import requests
from bson.binary import Binary
from backend.database import get_mysql, images_collection, init_db

init_db()

with open("batch_data.csv", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        uid = row["uid"]
        name = row["name"]
        base_url = row["website_url"].strip()
        if not base_url.startswith("http"):
            base_url = "https://" + base_url
        url = base_url.rstrip("/") + "/images/pfp.jpg"

        try:
            response = requests.get(url, timeout=5)
            response.raise_for_status()
            image_data = Binary(response.content)  # BSON binary
        except Exception as e:
            print(f"[SKIP] {uid} – could not fetch image: {e}")
            continue

        try:
            conn = get_mysql()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT IGNORE INTO users (uid, name) VALUES (%s, %s)",
                (uid, name)
            )
            conn.commit()
            cursor.close()
            conn.close()
        except Exception as e:
            print(f"[SKIP] {uid} – MySQL error: {e}")
            continue

        images_collection.update_one(
            {"uid": uid},
            {"$set": {"uid": uid, "image": image_data}},
            upsert=True
        )
        print(f"[OK] {uid} – {name}")

print("Done!")