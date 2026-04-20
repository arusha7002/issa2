# Project: Identity-Authenticated Multiplayer Tic-Tac-Toe Arena

This project is a secure, biometric-authenticated multiplayer gaming platform featuring real-time Tic-Tac-Toe, an ELO-based ranking system, and facial recognition login.

## 1. Database Schemas & Initialization
The project utilizes a polyglot persistence strategy using MySQL for relational metadata and MongoDB for binary asset storage. The system uses a normalized relational schema within the "arena" database -

* **table "users"**: 
    * uid (VARCHAR, Primary Key)
    * name (VARCHAR)
    * elo_rating (INT, Default: 1200)
    * is_online (BOOLEAN, Default: FALSE)

* **table "matches"**:
    * match_id (VARCHAR, Primary Key)
    * player1_uid (FK -> users.uid)
    * player2_uid (FK -> users.uid)
    * status (ENUM: 'ongoing', 'completed', 'forfeited')
    * winner_uid (VARCHAR, Nullable)

As for the MongoDB schemaa, we use a "user_images" collection, where binary profile images keyed by uid are stored.

### Initialization Instructions
1.  Ensure you have a running MySQL server and MongoDB instance.
2.  Configure your credentials in a .env file (required keys: MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB, MONGO_URI).
3.  The backend "lifespan" event automatically runs init_db() upon server start, which provisions the necessary tables in MySQL.

## 2. Starting the Services
To run the project, ensure your environment is initialized via uv.

1.  **Start the Backend (API & WebSockets):**
    In bash, run -
    
    uvicorn backend.main:app --reload

2.  **Start the Frontend Server:**
    To enable webcam access (required for the HTML5 Navigator API), serve your frontend files using a local server on a DIFFERENT TERMINAL apart from the one being used for the Backend (do not open via file://), by running this command:

    python3 -m http.server 8080

3.  **Access the Application:**
    Navigate to http://localhost:8080/login.html in your browser.

## 3. Development Assumptions

* **Image Format:** The system assumes profile pictures are accessible at <iiith_personal_website_url>/images/pfp.jpg. For those whose images weren't stored at said location, the scraper.py file was unable to access them for facial authentication, thus, this might trigger errors.
* **Facial Recognition:** The facial_recognition_module.py is treated as a black-box utility. We assume a confidence threshold of 0.7 is sufficient for the provided dataset.
* **Network:** WebSocket connections are assumed to be stable; however, grace periods are managed via the handle_disconnect logic to trigger forfeits upon connection loss.
* **Elo Calculation:** The K-factor is set to 32, and calculations are performed using the pre-match ratings for both players to ensure parity.

## 4. Module Overview

Thus, the 4 major phases of the project have been implemented as shown above -

* **The Polyglot Harvester (scraper.py)**: Handles the initial population of MySQL and MongoDB from the provided CSV.
* **Authentication Gateway (auth.py)**: Manages the biometric verification flow, interfacing with the facial recognition module to establish server-side sessions.
* **Synchronized Arena (main.py, game.js)**: Manages real-time game state via WebSockets, ensuring server-side move validation to prevent client-side cheating.
* **Ranking Engine (database.py, leaderboard.py)**: Calculates ELO updates and renders the global leaderboard.