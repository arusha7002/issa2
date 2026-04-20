async function loadboard()
{
    try
    {
        const response = await fetch("http://localhost:8000/leaderboard");
        const data = await response.json();
        const tablebody = document.getElementById("tablecontent");

        tablebody.innerHTML="";

        data.forEach((player, idx) => {
            let trophy = "";
            if(idx == 0)
            {
                trophy = "images/dino.gif"
            }
            if(idx == 1)
            {
                trophy = "images/silver.png"
            }
            if(idx == 2)
            {
                trophy = "images/bronze.png"
            }
            const row = document.createElement("tr");
            row.innerHTML = `
                                <td>        
                                ${trophy ? `<img src="${trophy}" class="trophy">` : ""}
                                </td>
                                <td>${player.name}</td>
                                <td>${player.elo_rating}</td>
                            `;

                            tablebody.appendChild(row);
            
        });

    }
    catch (error)
    {
        console.log("leaderboard couldnt be loaded : ", error.message);
    }
}

loadboard();