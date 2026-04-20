const cells = document.querySelectorAll(".cell");
const turninfo = document.getElementById("turninfo");
const uid = sessionStorage.getItem("uid");
const roomid = sessionStorage.getItem("room_id");
const opponent = sessionStorage.getItem("opponent");
const wintune = new Audio("audio/win.mp3");
const losetune = new Audio("audio/lose.mp3");
const drawtune = new Audio("audio/draw.mp3");
const gameover  = document.getElementById("gameover");
const gameovertext = document.getElementById("gameovertext");
const board = document.getElementById("board");


const winmsgs = [
    "W FOUND!",
    "AURAMAXXING!",
    "WINNER WINNER",
    "BADA-BING! BADA-BOOM!"
];

const losemsgs = [
    "L ACQUIRED",
    "COPE MODE ACTIVATED",
    "MINUS AURA",
    "OUTPLAYED"
];

const drawmsgs = [
    "AWKWARD...",
    "ERROR: WINNER NOT FOUND",
    "MID",
    "NOBODY LIKED THAT"
];

function msggenerator(arr){
    const i = Math.floor(Math.random()*arr.length);
    return arr[i];

}

if (!uid) {
    console.error("UID is missing!");
    window.location.href = "login.html";
    throw new Error("UID missing");
}

if(!uid || !roomid)
{
    window.location.href = "lobby.html";
}

let wsReady = false;

const websock = new WebSocket(`ws://localhost:8000/ws/${uid}`);
// websock.onopen = () => {
//     console.log("connected to game room", roomid);
//     wsReady = true;
// };
websock.onopen = () => {
    console.log("connected to game room", roomid);
    wsReady = true;
    // request current board state from server
    websock.send(JSON.stringify({
        type: "rejoin",
        room_id: roomid
    }));
};

websock.onmessage = (event) =>{
    const msg = JSON.parse(event.data);

    console.log("WS MSG:", msg);

    if(msg.type == "game_state")
    {
        updateboard(msg.board);

        turninfo.textContent = msg.current_turn === uid ? "Your turn" : `${opponent}'s turn`;

    }
    
    if (msg.type === "move_rejected") {
        console.log("Move rejected:", msg.message);
        }

    if(msg.type === "game_over"){


        board.style.display = "none";
        

        gameover.classList.add("active");

        if(msg.winner === uid)
        {
            turninfo.textContent = msggenerator(winmsgs);
            wintune.pause();
            wintune.currentTime = 0;
            wintune.volume=0.7;
            wintune.play();
        }
        else if (msg.result === "draw")
        {
            turninfo.textContent =  msggenerator(drawmsgs);
            drawtune.pause();
            drawtune.currentTime = 0;
            drawtune.volume=0.7;
            drawtune.play()
        }
        else
        {
            turninfo.textContent = msggenerator(losemsgs);
            losetune.pause();
            losetune.currentTime = 0;
            losetune.volume=0.7;
            losetune.play()
        }

        cells.forEach(cell => cell.disabled = true);
        gameovertext.textContent = turninfo.textContent;
    }
};


document.querySelectorAll(".cell").forEach(cell =>{
    cell.addEventListener("click", () =>{
        const index = parseInt(cell.dataset.index);
        move(index);
    });
});

function move(cellidx)
{
    console.log("clicked cell:", cellidx);

    if (!wsReady) {
        console.log("WebSocket not ready yet");
        return;
    }

    websock.send(JSON.stringify({
        type: "move",
        room_id: roomid,
        cell: parseInt(cellidx)
    }));
}

function updateboard(board)
{
    cells.forEach((cell, i) =>  {

        cell.classList.remove("x", "o");
        cell.textContent = board[i] || "";

        if(board[i] === "X")
        {
            cell.classList.add("x");
            cell.classList.remove("o");
        }
        else if(board[i]==="O")
        {
            cell.classList.add("o");
            cell.classList.remove("x");
        }
    });
}


// TODO Day 5: connect to game room WebSocket
// const ws = new WebSocket('ws://localhost:8000/ws/game/ROOM_ID')
// ws.onmessage = (event) => { update board from server state }
