import os
from pymongo import MongoClient
from dotenv import load_dotenv
import mysql.connector as ms
import uuid

load_dotenv()

def get_mysql(with_db=True):
    config = dict(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD")
    )
    if with_db:
        config["database"] = os.getenv("MYSQL_DB")
    return ms.connect(**config)

def init_db():
    conn = get_mysql(with_db=False)
    cursor = conn.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS arena")
    cursor.execute("USE arena")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            uid VARCHAR(50) PRIMARY KEY,
            name VARCHAR(100),
            elo_rating INT DEFAULT 1200,
            is_online BOOLEAN DEFAULT FALSE
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS matches (
            match_id VARCHAR(36) PRIMARY KEY,
            player1_uid VARCHAR(50),
            player2_uid VARCHAR(50),
            status ENUM('ongoing', 'completed', 'forfeited') DEFAULT 'ongoing',
            winner_uid VARCHAR(50) DEFAULT NULL,
            started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (player1_uid) REFERENCES users(uid),
            FOREIGN KEY (player2_uid) REFERENCES users(uid)
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()

mongo_client = MongoClient(os.getenv("MONGO_URI"))
mongo_db = mongo_client["arena"]
images_collection = mongo_db["profile_images"]

def get_online_users_from_db():
    conn = get_mysql()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT uid, name, elo_rating FROM users WHERE is_online = TRUE")
    users = cursor.fetchall()
    cursor.close()
    conn.close()
    return users

def update_elo(winner_uid : str, loser_uid : str, draw: bool):
    conn = get_mysql()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("SELECT uid, elo_rating FROM users WHERE uid IN (%s, %s)", (winner_uid, loser_uid))
    ratings = {}
    for user in cursor.fetchall():
        uid = user["uid"]
        elo = user["elo_rating"]
        ratings[uid] = elo
    
    winprob_winner = 1 / (1 + 10 ** ((ratings[loser_uid] - ratings[winner_uid]) / 400))
    winprob_loser = 1 / (1 + 10 ** ((ratings[winner_uid] - ratings[loser_uid]) / 400))

    if draw is True:
        s_winner, s_loser = 0.5, 0.5
    else:
        s_winner, s_loser = 1.0, 0.0

    new_winner = round(ratings[winner_uid] + 32 * (s_winner - winprob_winner))
    new_loser = round(ratings[loser_uid] + 32 * (s_loser - winprob_loser))

    cursor.execute("UPDATE users SET elo_rating = %s WHERE uid = %s", (new_winner, winner_uid))
    cursor.execute("UPDATE users SET elo_rating = %s WHERE uid = %s", (new_loser, loser_uid))

    conn.commit()
    cursor.close()
    conn.close()

def create_match(player1_uid: str, player2_uid: str) -> str:
    match_id = str(uuid.uuid4())
    conn = get_mysql()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO matches (match_id, player1_uid, player2_uid) VALUES (%s, %s, %s)",
        (match_id, player1_uid, player2_uid)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return match_id

def complete_match(match_id: str, winner_uid: str, forfeited: bool = False):
    conn = get_mysql()
    cursor = conn.cursor()
    status = 'forfeited' if forfeited else 'completed'
    cursor.execute(
        "UPDATE matches SET status = %s, winner_uid = %s WHERE match_id = %s",
        (status, winner_uid, match_id)
    )
    conn.commit()
    cursor.close()
    conn.close()

def get_match(match_id: str) -> dict | None:
    conn = get_mysql()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM matches WHERE match_id = %s", (match_id,))
    match = cursor.fetchone()
    cursor.close()
    conn.close()
    return match

def set_user_offline(uid: str):
    conn = get_mysql()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_online = FALSE WHERE uid = %s", (uid,))
    conn.commit()
    cursor.close()
    conn.close()

def get_elo_ratings(uid1: str, uid2: str) -> tuple[int, int]:
    """Returns (elo1, elo2) for the two players."""
    conn = get_mysql()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT uid, elo_rating FROM users WHERE uid IN (%s, %s)",
        (uid1, uid2)
    )
    rows = {r["uid"]: r["elo_rating"] for r in cursor.fetchall()}
    cursor.close()
    conn.close()
    return rows[uid1], rows[uid2]

def update_elo_ratings(uid1: str, uid2: str, new_elo1: int, new_elo2: int):
    conn = get_mysql()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET elo_rating = %s WHERE uid = %s", (new_elo1, uid1))
    cursor.execute("UPDATE users SET elo_rating = %s WHERE uid = %s", (new_elo2, uid2))
    conn.commit()
    cursor.close()
    conn.close()

def calculate_and_apply_elo(player1_uid: str, player2_uid: str, winner_uid: str | None):
    """
    Pass winner_uid=None for a draw.
    Uses starting ratings for BOTH calculations (spec requirement).
    """
    K = 32
    r1, r2 = get_elo_ratings(player1_uid, player2_uid)

    # Expected scores — computed from ORIGINAL ratings before any update
    E1 = 1 / (1 + 10 ** ((r2 - r1) / 400))
    E2 = 1 / (1 + 10 ** ((r1 - r2) / 400))

    if winner_uid is None:          # draw
        S1, S2 = 0.5, 0.5
    elif winner_uid == player1_uid:  # player1 wins
        S1, S2 = 1.0, 0.0
    else:                            # player2 wins
        S1, S2 = 0.0, 1.0

    new_r1 = round(r1 + K * (S1 - E1))
    new_r2 = round(r2 + K * (S2 - E2))

    update_elo_ratings(player1_uid, player2_uid, new_r1, new_r2)

def get_leaderboard() -> list[dict]:
    conn = get_mysql()
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT uid, name, elo_rating FROM users ORDER BY elo_rating DESC"
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows