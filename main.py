import json
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from backend.database import get_online_users_from_db, init_db, get_mysql, update_elo
from backend.routers.auth import router as auth_router, build_cache
from backend.routers.leaderboard import router as leaderboard_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    build_cache()
    yield

app = FastAPI(lifespan=lifespan)

app.add_middleware(SessionMiddleware, secret_key=os.getenv("SECRET_KEY", "fallback-secret"))
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/auth")
app.include_router(leaderboard_router)

connected_users: dict[str, WebSocket] = {}

class GameRoom:
    def __init__(self, room_id: str, uid1: str, uid2: str):
        self.room_id = room_id
        self.players = [uid1, uid2]
        self.board = [None] * 9
        self.current_turn = uid1
        self.game_over = False


    def make_move(self, uid: str, cell: int):
        if self.game_over is True:
            return False, "Game over"
        if uid!=self.current_turn:
            return False, "Opponent's turn"

        if not isinstance(cell, int) or not (0 <= cell <= 8):
            return False, "Invalid cell"
        
        if self.board[cell] is not None:
            return False, "Choose an empty cell"
        
        # symbol = "X"
        # self.current_turn = self.players[1]
        # if (uid == self.players[1]):
        #     symbol = "O"
        #     self.current_turn = self.players[0]

        if uid == self.players[0]:
            symbol = "X"
            self.current_turn = self.players[1]
        else:
            symbol = "O"
            self.current_turn = self.players[0]


        self.board[cell] = symbol
        return True, None


    def check_win(self):
        win_lines = [
            [0, 1, 2], [3, 4, 5], [6, 7, 8],  
            [0, 3, 6], [1, 4, 7], [2, 5, 8],  
            [0, 4, 8], [2, 4, 6]               
        ]

        for line in win_lines:
            if (self.board[line[0]]!=None and self.board[line[0]]==self.board[line[1]]==self.board[line[2]]):
                winner_uid = self.players[0]
                if (self.board[line[0]]=="O"):
                    winner_uid = self.players[1]
                self.game_over = True
                return winner_uid
        
        if all(cell is not None for cell in self.board):
            self.game_over = True
            return "draw"
        
        return None
   
    def state_message(self, event="game_state", extra=None):
        msg = {
            "type": event,
            "room_id": self.room_id,
            "board": self.board,
            "current_turn": self.current_turn,
            "players": {
                "X": self.players[0],
                "O": self.players[1]
            }
        }
        if extra:
            msg.update(extra)
        return json.dumps(msg)

active_rooms: dict[str, "GameRoom"] = {}

async def get_online_users():
    return get_online_users_from_db()

async def broadcast_lobby_update():
    users = await get_online_users()
    message = json.dumps({
        "type": "lobby_update",
        "users": users
    })

    dead_users = []

    for uid, ws in connected_users.items():
        try:
            await ws.send_text(message)
        except:
            dead_users.append(uid)

    for uid in dead_users:
        connected_users.pop(uid, None)

@app.websocket("/ws/{uid}")
async def websocket_endpoint(websocket: WebSocket, uid: str):
    if uid == "null":
        await websocket.close()
        return

    await websocket.accept()
    connected_users[uid] = websocket
    print(f"[CONNECT] {uid}. Online: {list(connected_users.keys())}")

    await broadcast_lobby_update()

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            print(f"[MSG from {uid}]: {message}")

            if message["type"] == "challenge_request":
                await handle_challenge_request(uid, message)
            elif message["type"] == "challenge_response":
                await handle_challenge_response(uid, message)
            elif message["type"] == "move":
                await handle_move(uid, message)
            elif message["type"] == "rejoin":
                room_id = message.get("room_id")
                if room_id in active_rooms:
                    try:
                        await websocket.send_text(active_rooms[room_id].state_message(event="game_state"))
                    except:
                        connected_users.pop(uid, None)
                else:
                    try:
                        await websocket.send_text(json.dumps({
                            "type": "error",
                            "message": "Room not found"
                        }))
                    except:
                        connected_users.pop(uid, None)

    except WebSocketDisconnect:
        conn = get_mysql()
        cursor = conn.cursor()
        cursor.execute("UPDATE users SET is_online = FALSE WHERE uid = %s", (uid,))
        conn.commit()
        cursor.close()
        conn.close()
        await handle_disconnect(uid)

async def handle_challenge_request(sender_uid: str, message: dict):
    target_uid = message["to"]
    if target_uid not in connected_users:
        try:
            await connected_users[sender_uid].send_text(json.dumps({
                "type": "challenge_error",
                "message": f"{target_uid} is not available"
            }))
        except:
            connected_users.pop(sender_uid, None)
        return

    try:
        await connected_users[target_uid].send_text(json.dumps({
            "type": "challenge_request",
            "from": sender_uid
        }))
    except:
        connected_users.pop(target_uid, None)

async def handle_challenge_response(sender_uid: str, message: dict):
    challenger_uid = message["to"]
    accepted = message["accepted"]
    if challenger_uid not in connected_users:
        return
    if not accepted:
        try:
            await connected_users[challenger_uid].send_text(json.dumps({
                "type": "challenge_declined",
                "from": sender_uid
            }))
        except:
            connected_users.pop(challenger_uid, None)
        return
    
    room_id = f"room_{challenger_uid}_{sender_uid}"
    room = GameRoom(room_id, challenger_uid, sender_uid)
    active_rooms[room_id] = room
    print(f"[ROOM CREATED] {room_id}")

    for uid in [challenger_uid, sender_uid]:
        if uid in connected_users:
            try:
                await connected_users[uid].send_text(room.state_message(
                    event="game_state",
                    extra={"opponent": sender_uid if uid == challenger_uid else challenger_uid}
                ))
            except:
                connected_users.pop(uid, None)

async def notify_match_result(winner_uid: str, loser_uid: str, draw: bool):
   update_elo(winner_uid, loser_uid, draw)

async def handle_move(uid: str, message: dict):
   
    room_id = message.get("room_id")
    cell = message.get("cell")

    print("ACTIVE ROOMS:", list(active_rooms.keys()))
    print("REQUESTED ROOM:", room_id)

    if room_id not in active_rooms:
        try:
            await connected_users[uid].send_text(json.dumps({
               "type": "error",
               "message": "Room not found"
            }))
        except:
            connected_users.pop(uid, None)
        return

    room = active_rooms[room_id]

    success, error = room.make_move(uid, cell)

    if not success:
        try:
            await connected_users[uid].send_text(json.dumps({
                "type": "move_rejected",
                "message": error
            }))
        except:
            connected_users.pop(uid, None)
        return

    result = room.check_win()

    if result is None:
        for player_uid in room.players:
            if player_uid in connected_users:
                try:
                    await connected_users[player_uid].send_text(
                        room.state_message()
                    )
                except:
                    connected_users.pop(player_uid, None)
    elif result == "draw":
        for player_uid in room.players:
            if player_uid in connected_users:
                try:
                    await connected_users[player_uid].send_text(
                        room.state_message(event="game_over", extra={"result": "draw"})
                    )
                except:
                    connected_users.pop(player_uid, None)
        await notify_match_result(room.players[0], room.players[1], draw=True)
        del active_rooms[room_id]
    else:
       
        loser_uid = room.players[0] 
        if result == room.players[0]:
            loser_uid = room.players[1]

        for player_uid in room.players:
            if player_uid in connected_users:
                try:
                    await connected_users[player_uid].send_text(
                        room.state_message(event="game_over", extra={"winner": result})
                    )
                except:
                    connected_users.pop(player_uid, None)
        await notify_match_result(result, loser_uid, draw=False)
        del active_rooms[room_id]

async def handle_disconnect(uid: str):
    connected_users.pop(uid, None)
    print(f"[DISCONNECT] {uid}")
    await broadcast_lobby_update()

