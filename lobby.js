

const usergrid = document.getElementById("usergrid");
const popup = document.getElementById("challengepopup");
const message = document.getElementById("challengemsg");
const yes = document.getElementById("acceptbtn");
const no = document.getElementById("declinebtn");
const uid = sessionStorage.getItem("uid");
const name = sessionStorage.getItem("name")

if(!uid)
{
    window.location.href = "login.html";
}

console.log("UID:", uid);

// if (!sessionStorage.getItem("uid")) {
//     sessionStorage.setItem("uid", "uid_001");
//     sessionStorage.setItem("name", "TestUser");
// }

// console.warn("fake user");

// // NOW read it
// const uid = sessionStorage.getItem("uid");
// const name = sessionStorage.getItem("name");

if (!uid) {
    console.error("UID is missing!");
    window.location.href = "login.html";
    throw new Error("UID missing");
}

window.ws = new WebSocket(`ws://localhost:8000/ws/${uid}`);

window.ws.onmessage = (event) =>{
    const msg = JSON.parse(event.data);


    if(msg.type === "lobby_update")
    {
        const others = msg.users.filter(u => u.uid !== uid);
        showusers(others);
    }

    if(msg.type === "challenge_request")
    {
        showincomingchallenge(msg.from);
    }

    if(msg.type === "game_state")
    {
        
        sessionStorage.setItem("room_id", msg.room_id);
        sessionStorage.setItem("opponent", msg.opponent); 
        if(window.ws)
        {
            window.ws.close();
        }
        setTimeout(() => {
            window.location.href = "game.html";
        }, 100);

    }

    if(msg.type==="challenge_declined")
    {
        alert(`${msg.from} declined your challenge.`);
    }

}


function showusers(users)
{
    usergrid.innerHTML = "";

    users.forEach(user => {
        const idcard = document.createElement("div");
        idcard.classList.add("usercard");
        idcard.dataset.uid = user.uid;
        idcard.textContent = user.name;
        idcard.addEventListener("click", () => challenge(user.uid, user.name)
        );
        usergrid.appendChild(idcard);
    });
}

function challenge(targetuid, targetname)
{
    message.textContent = `Challenge ${targetname} to a game?`;
    popup.classList.remove("hidden");

    yes.onclick = () =>{
        popup.classList.add("hidden");

        window.ws.send(JSON.stringify({
            type:"challenge_request",
            to: targetuid
        }));
    };
    no.onclick = () => {
        popup.classList.add("hidden");
    };
}


let incominguser = null;


function showincomingchallenge(fromuid)
{
    incominguser = fromuid;
    message.textContent = `${fromuid} challenged you!`;
    popup.classList.remove("hidden");



    yes.onclick = () => {
        popup.classList.add("hidden");
        window.ws.send(JSON.stringify({
            type: "challenge_response",
            to: incominguser,
            accepted: true
        }));
    };


    no.onclick = () => {
        popup.classList.add("hidden");
        window.ws.send(JSON.stringify({
            type: "challenge_response",
            to: incominguser,
            accepted: false
        }));
    };
}

// showusers(users);
