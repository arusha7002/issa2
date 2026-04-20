const video = document.getElementById("video");
const canvas = document.getElementById("canvas");
const stat = document.getElementById("status");
const loginbtn = document.getElementById("loginbtn");

navigator.mediaDevices.getUserMedia({video: true})
.then(stream => { video.srcObject = stream; })
.catch(err => { stat.textContent = "Camera error: " + err.message; });

loginbtn.addEventListener("click", capture)

async function capture()
{
    canvas.getContext("2d").drawImage(video, 0, 0, 400, 300);
    const imgdata = canvas.toDataURL("image/jpeg").split(",")[1];
    stat.textContent = "Verifying face ID..."; 
    try 
    {
        const response = await fetch("http://localhost:8000/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ image: imgdata })
        });

        const data = await response.json();

        if (data.success) {
            sessionStorage.setItem("uid", data.uid);
            sessionStorage.setItem("name", data.name);
            stat.textContent = `Welcome, ${data.name}!`;
            window.location.href = "lobby.html";
        } else {
            stat.textContent = "Face ID not recognised. Try again.";
        }

    } 

    catch (err)
    {
        stat.textContent = "Could not reach server: " + err.message;
    }
}
