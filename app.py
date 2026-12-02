import streamlit as st
import pandas as pd
import sqlite3
import mysql.connector
from pathlib import Path


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Football Hub",
    page_icon="⚽",
    layout="wide"
)

# Store operation messages across reruns
if "operation_message" not in st.session_state:
    st.session_state.operation_message = None

if "operation_status" not in st.session_state:
    st.session_state.operation_status = None

# ==================================================
# 2. DATABASE PATH
# ==================================================

# football.db must be inside the Lab10 folder
DB_PATH = Path(__file__).parent / "football.db"


# ==================================================
# 3. CUSTOM CSS
# ==================================================

st.markdown("""
<style>

.stApp {
    background-color: #F5F8F6;
    color: #172B24;
}

.main .block-container {
    max-width: 100%;
    padding: 1.2rem 2rem 2rem 2rem;
}

section[data-testid="stSidebar"] {
    background-color: #E9F1EC;
}

h1, h2, h3, h4 {
    color: #172B24;
}

.main-title {
    background: linear-gradient(120deg, #102A43, #176B55);
    padding: 24px 30px;
    border-radius: 15px;
    margin-bottom: 20px;
    box-shadow: 0 4px 12px rgba(16, 42, 67, 0.10);
}

.main-title h1 {
    color: white !important;
    font-size: 34px;
    margin: 0;
}

.main-title p {
    color: #D9EAE2 !important;
    font-size: 15px;
    margin: 5px 0 0 0;
}

div[data-testid="stMetric"] {
    background-color: white;
    padding: 14px 18px;
    border-radius: 12px;
    border: 1px solid #DCE8E0;
    box-shadow: 0 2px 8px rgba(20, 50, 35, 0.04);
}

div[data-testid="stMetricLabel"] {
    color: #52665B;
}

div[data-testid="stMetricValue"] {
    color: #176B55;
}

[data-testid="stForm"] {
    background-color: white;
    border: 1px solid #DCE8E0;
    border-radius: 12px;
    padding: 18px;
}

.stTextInput input,
.stNumberInput input {
    border-radius: 8px;
}

.stButton button,
.stFormSubmitButton button {
    border-radius: 8px;
    font-weight: 600;
}

[data-testid="stDataFrame"] {
    width: 100%;
    border: 1px solid #DCE8E0;
    border-radius: 9px;
}

[data-testid="stAlert"] {
    border-radius: 9px;
}

hr {
    border-color: #DCE8E0;
}

footer {
    visibility: hidden;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 4. DATABASE CONNECTION
# ==================================================

def get_connection(database):

    if database == "SQLite":

        conn = sqlite3.connect(
            DB_PATH,
            timeout=30
        )

        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")

        return conn

    elif database == "MySQL":

        config = st.secrets["mysql"]

        conn = mysql.connector.connect(
            host=config["host"],
            port=config.get("port", 3306),
            user=config["user"],
            password=config["password"],
            database=config["database"]
        )

        return conn


# ==================================================
# 5. CREATE TABLES
# ==================================================

def create_tables(database):

    conn = None
    cur = None

    try:

        conn = get_connection(database)
        cur = conn.cursor()

        if database == "SQLite":

            cur.execute("""
                CREATE TABLE IF NOT EXISTS Clubs (
                    club_id INTEGER PRIMARY KEY,
                    club_name TEXT NOT NULL,
                    country TEXT,
                    stadium TEXT,
                    founded_year INTEGER
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS Players (
                    player_id INTEGER PRIMARY KEY,
                    player_name TEXT NOT NULL,
                    age INTEGER,
                    position TEXT,
                    matches INTEGER,
                    goals INTEGER,
                    assists INTEGER,
                    club_id INTEGER,
                    FOREIGN KEY (club_id)
                    REFERENCES Clubs(club_id)
                )
            """)

        else:

            cur.execute("""
                CREATE TABLE IF NOT EXISTS Clubs (
                    club_id INT PRIMARY KEY,
                    club_name VARCHAR(100) NOT NULL,
                    country VARCHAR(50),
                    stadium VARCHAR(100),
                    founded_year INT
                )
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS Players (
                    player_id INT PRIMARY KEY,
                    player_name VARCHAR(100) NOT NULL,
                    age INT,
                    position VARCHAR(50),
                    matches INT,
                    goals INT,
                    assists INT,
                    club_id INT,
                    FOREIGN KEY (club_id)
                    REFERENCES Clubs(club_id)
                )
            """)

        conn.commit()

        return True, "Database tables are ready."

    except Exception as e:

        if conn:
            conn.rollback()

        return False, str(e)

    finally:

        if cur:
            cur.close()

        if conn:
            conn.close()


# ==================================================
# 6. INITIAL MYSQL DATA TRANSFER
# ==================================================

def sync_mysql_from_sqlite():

    sqlite_conn = None
    mysql_conn = None
    sqlite_cur = None
    mysql_cur = None

    try:

        # Read records from SQLite
        sqlite_conn = sqlite3.connect(DB_PATH)
        sqlite_cur = sqlite_conn.cursor()

        sqlite_cur.execute("SELECT * FROM Clubs")
        clubs = sqlite_cur.fetchall()

        sqlite_cur.execute("SELECT * FROM Players")
        players = sqlite_cur.fetchall()

        # Connect to MySQL
        mysql_conn = get_connection("MySQL")
        mysql_cur = mysql_conn.cursor()

        mysql_cur.execute("SELECT COUNT(*) FROM Players")
        player_count = mysql_cur.fetchone()[0]

        mysql_cur.execute("SELECT COUNT(*) FROM Clubs")
        club_count = mysql_cur.fetchone()[0]

        # Copy only when both MySQL tables are empty
        if player_count == 0 and club_count == 0:

            mysql_cur.executemany("""
                INSERT INTO Clubs
                VALUES (%s, %s, %s, %s, %s)
            """, clubs)

            mysql_cur.executemany("""
                INSERT INTO Players
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, players)

            mysql_conn.commit()

            return True, "Football records copied into MySQL."

        return True, "MySQL already contains records. No copy needed."

    except Exception as e:

        if mysql_conn:
            mysql_conn.rollback()

        return False, str(e)

    finally:

        if sqlite_cur:
            sqlite_cur.close()

        if sqlite_conn:
            sqlite_conn.close()

        if mysql_cur:
            mysql_cur.close()

        if mysql_conn:
            mysql_conn.close()


# ==================================================
# 7. GET CLUBS
# ==================================================

def get_clubs(database):

    conn = None
    cur = None

    try:

        conn = get_connection(database)

        if database == "MySQL":
            cur = conn.cursor(dictionary=True)
        else:
            cur = conn.cursor()

        cur.execute("""
            SELECT club_id, club_name
            FROM Clubs
            ORDER BY club_name
        """)

        records = cur.fetchall()

        if database == "SQLite":
            records = [dict(row) for row in records]

        return records

    finally:

        if cur:
            cur.close()

        if conn:
            conn.close()


# ==================================================
# 8. GET PLAYER RECORDS USING JOIN
# ==================================================

def get_players(database, search="", position="All"):

    conn = None
    cur = None

    try:

        conn = get_connection(database)

        if database == "MySQL":
            cur = conn.cursor(dictionary=True)
            placeholder = "%s"
        else:
            cur = conn.cursor()
            placeholder = "?"

        query = """
            SELECT
                Players.player_id,
                Players.player_name,
                Players.age,
                Players.position,
                Players.matches,
                Players.goals,
                Players.assists,
                Clubs.club_name
            FROM Players
            INNER JOIN Clubs
            ON Players.club_id = Clubs.club_id
            WHERE Players.player_name LIKE
        """ + placeholder

        params = ["%" + search + "%"]

        if position != "All":

            query += " AND Players.position = " + placeholder
            params.append(position)

        query += " ORDER BY Players.player_id"

        cur.execute(query, tuple(params))

        records = cur.fetchall()

        if database == "SQLite":
            records = [dict(row) for row in records]

        return records

    finally:

        if cur:
            cur.close()

        if conn:
            conn.close()


# ==================================================
# 9. GET ONE PLAYER
# ==================================================

def get_player(database, player_id):

    conn = None
    cur = None

    try:

        conn = get_connection(database)

        if database == "MySQL":
            cur = conn.cursor(dictionary=True)
            placeholder = "%s"
        else:
            cur = conn.cursor()
            placeholder = "?"

        cur.execute(
            "SELECT * FROM Players WHERE player_id = " + placeholder,
            (player_id,)
        )

        record = cur.fetchone()

        if database == "SQLite" and record:
            record = dict(record)

        return record

    finally:

        if cur:
            cur.close()

        if conn:
            conn.close()


# ==================================================
# 10. GET OR CREATE CLUB
# ==================================================

# This function uses the existing connection and cursor.
# It does not open another database connection.

def get_or_create_club(cur, database, club_name):

    if database == "SQLite":
        placeholder = "?"
    else:
        placeholder = "%s"

    # Check whether the club already exists
    cur.execute(
        "SELECT club_id FROM Clubs WHERE LOWER(club_name) = LOWER(" + placeholder + ")",
        (club_name,)
    )

    result = cur.fetchone()

    if result:
        return result[0]

    # Generate a new club ID
    cur.execute("SELECT MAX(club_id) FROM Clubs")
    max_id = cur.fetchone()[0]

    new_club_id = 1 if max_id is None else max_id + 1

    # Insert the new club
    query = """
        INSERT INTO Clubs
        (club_id, club_name, country, stadium, founded_year)
        VALUES ({}, {}, {}, {}, {})
    """.format(*([placeholder] * 5))

    cur.execute(
        query,
        (
            new_club_id,
            club_name,
            "Unknown",
            "Not specified",
            None
        )
    )

    return new_club_id


# ==================================================
# 11. DISPLAY CURRENT PLAYER TABLE
# ==================================================

def show_player_table(database):

    st.markdown("### ⚽ Current Player Records")

    records = get_players(database)

    if records:

        df = pd.DataFrame(records)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        st.caption("Total records: " + str(len(records)))

    else:

        st.info("No player records available in this database.")


# ==================================================
# 12. CREATE PLAYER
# ==================================================

def create_player(database, player, club_name):

    conn = None
    cur = None

    try:

        conn = get_connection(database)
        cur = conn.cursor()

        # Find existing club or create a new one
        club_id = get_or_create_club(
            cur,
            database,
            club_name
        )

        if database == "SQLite":
            placeholder = "?"
        else:
            placeholder = "%s"

        query = """
            INSERT INTO Players
            (player_id, player_name, age, position,
             matches, goals, assists, club_id)
            VALUES ({}, {}, {}, {}, {}, {}, {}, {})
        """.format(*([placeholder] * 8))

        values = (
            player[0],
            player[1],
            player[2],
            player[3],
            player[4],
            player[5],
            player[6],
            club_id
        )

        cur.execute(query, values)

        conn.commit()

        return True, "Player added successfully!"

    except Exception as e:

        if conn:
            conn.rollback()

        return False, str(e)

    finally:

        if cur:
            cur.close()

        if conn:
            conn.close()


# ==================================================
# 13. UPDATE PLAYER
# ==================================================

def update_player(database, player, club_name):

    conn = None
    cur = None

    try:

        conn = get_connection(database)
        cur = conn.cursor()

        # Find existing club or create a new one
        club_id = get_or_create_club(
            cur,
            database,
            club_name
        )

        if database == "SQLite":
            placeholder = "?"
        else:
            placeholder = "%s"

        query = """
            UPDATE Players
            SET player_name = {},
                age = {},
                position = {},
                matches = {},
                goals = {},
                assists = {},
                club_id = {}
            WHERE player_id = {}
        """.format(*([placeholder] * 8))

        values = (
            player["player_name"],
            player["age"],
            player["position"],
            player["matches"],
            player["goals"],
            player["assists"],
            club_id,
            player["player_id"]
        )

        cur.execute(query, values)

        conn.commit()

        if cur.rowcount > 0:
            return True, "Player updated successfully!"

        return False, "No changes made or player not found."

    except Exception as e:

        if conn:
            conn.rollback()

        return False, str(e)

    finally:

        if cur:
            cur.close()

        if conn:
            conn.close()


# ==================================================
# 14. DELETE PLAYER
# ==================================================

def delete_player(database, player_id):

    conn = None
    cur = None

    try:

        conn = get_connection(database)
        cur = conn.cursor()

        if database == "SQLite":
            placeholder = "?"
        else:
            placeholder = "%s"

        cur.execute(
            "DELETE FROM Players WHERE player_id = " + placeholder,
            (player_id,)
        )

        conn.commit()

        if cur.rowcount > 0:
            return True, "Player deleted successfully!"

        return False, "Player ID not found."

    except Exception as e:

        if conn:
            conn.rollback()

        return False, str(e)

    finally:

        if cur:
            cur.close()

        if conn:
            conn.close()


# ==================================================
# 15. APPLICATION HEADER
# ==================================================

st.markdown("""
<div class="main-title">
    <h1>⚽ FOOTBALL HUB</h1>
    <p>Football Club & Player Management System</p>
</div>
""", unsafe_allow_html=True)

# ==================================================
# 16. DATABASE SELECTION
# ==================================================

st.sidebar.title("⚽ Football Hub")
st.sidebar.subheader("Database Selection")

database = st.sidebar.radio(
    "Choose Database",
    ["SQLite", "MySQL"]
)

st.sidebar.caption(
    "Select the database you want to manage."
)


# ==================================================
# 17. DATABASE INITIALIZATION
# ==================================================

try:

    success, message = create_tables(database)

    if not success:
        st.sidebar.error("Connection failed")
        st.error(message)
        st.stop()

    if database == "MySQL":

        success, message = sync_mysql_from_sqlite()

        if not success:
            st.sidebar.error("MySQL synchronization failed")
            st.error(message)
            st.stop()

    st.sidebar.success(database + " Connected")

except Exception as e:

    st.sidebar.error("Connection failed")
    st.error(str(e))
    st.stop()


# ==================================================
# 18. NAVIGATION
# ==================================================

st.sidebar.divider()

operation = st.sidebar.radio(
    "Navigation",
    [
        "🏠 Dashboard",
        "➕ Create",
        "📋 Read",
        "✏️ Update",
        "🗑️ Delete"
    ]
)


# ==================================================
# 19. DASHBOARD
# ==================================================

if operation == "🏠 Dashboard":

    st.markdown("## Welcome to Football Hub ⚽")

    st.write(
        "Manage your football players, clubs and performance records."
    )

    records = get_players(database)
    clubs = get_clubs(database)

    total_players = len(records)
    total_clubs = len(clubs)

    total_goals = sum(row["goals"] or 0 for row in records)
    total_assists = sum(row["assists"] or 0 for row in records)

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Players", total_players)
    col2.metric("Total Clubs", total_clubs)
    col3.metric("Total Goals", total_goals)
    col4.metric("Total Assists", total_assists)

    st.divider()

    show_player_table(database)


# ==================================================
# 20. CREATE PAGE
# ==================================================

elif operation == "➕ Create":

    st.subheader("➕ Add New Player")

    show_player_table(database)

    st.divider()

    st.markdown("### Enter Player Details")

    with st.form("create_player_form"):

        col1, col2 = st.columns(2)

        with col1:

            player_id = st.number_input(
                "Player ID",
                min_value=1,
                step=1
            )

            player_name = st.text_input(
                "Player Name",
                placeholder="Enter player name"
            )

            age = st.number_input(
                "Age",
                min_value=15,
                max_value=50,
                value=25
            )

            position = st.selectbox(
                "Position",
                [
                    "Forward",
                    "Midfielder",
                    "Defender",
                    "Goalkeeper",
                    "Winger"
                ]
            )

        with col2:

            matches = st.number_input(
                "Matches Played",
                min_value=0,
                value=0
            )

            goals = st.number_input(
                "Goals",
                min_value=0,
                value=0
            )

            assists = st.number_input(
                "Assists",
                min_value=0,
                value=0
            )

            club_name = st.text_input(
                "Club",
                placeholder="Enter club name"
            )

        submitted = st.form_submit_button(
            "⚽ Insert Player",
            type="primary",
            use_container_width=True
        )

        if submitted:

            if not player_name.strip():

                st.error("Please enter the player name.")

            elif not club_name.strip():

                st.error("Please enter the club name.")

            else:

                player = (
                    int(player_id),
                    player_name.strip(),
                    int(age),
                    position,
                    int(matches),
                    int(goals),
                    int(assists)
                )

                success, message = create_player(
                    database,
                    player,
                    club_name.strip()
                )

                if success:
                    st.session_state.operation_message = message
                    st.session_state.operation_status = "success"
                    st.rerun()
                else:
                    st.session_state.operation_message = message
                    st.session_state.operation_status = "error"
                    st.rerun()

    # Display operation message below the Create form
    if st.session_state.operation_message:
        if st.session_state.operation_status == "success":
            st.success(st.session_state.operation_message)
        elif st.session_state.operation_status == "error":
            st.error(st.session_state.operation_message)

        st.session_state.operation_message = None
        st.session_state.operation_status = None


# ==================================================
# 21. READ PAGE
# ==================================================

elif operation == "📋 Read":

    st.subheader("📋 View Player Records")

    col1, col2 = st.columns(2)

    with col1:

        search = st.text_input(
            "🔍 Search Player",
            placeholder="Enter player name"
        )

    with col2:

        position_filter = st.selectbox(
            "Filter by Position",
            [
                "All",
                "Forward",
                "Midfielder",
                "Defender",
                "Goalkeeper",
                "Winger"
            ]
        )

    records = get_players(
        database,
        search,
        position_filter
    )

    st.write("Records found:", len(records))

    if records:

        st.dataframe(
            pd.DataFrame(records),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No matching player records found.")


# ==================================================
# 22. UPDATE PAGE
# ==================================================

elif operation == "✏️ Update":

    st.subheader("✏️ Update Player Details")

    show_player_table(database)

    st.divider()

    records = get_players(database)

    if not records:

        st.info("No players available to update.")

    else:

        player_options = {
            str(row["player_id"]) + " - " + row["player_name"]:
            row["player_id"]
            for row in records
        }

        selected_player = st.selectbox(
            "Select Player",
            list(player_options.keys())
        )

        player_id = player_options[selected_player]

        player = get_player(database, player_id)

        clubs = get_clubs(database)

        club_names = {
            club["club_id"]: club["club_name"]
            for club in clubs
        }

        current_club = club_names.get(player["club_id"], "")

        positions = [
            "Forward",
            "Midfielder",
            "Defender",
            "Goalkeeper",
            "Winger"
        ]

        with st.form("update_player_form"):

            col1, col2 = st.columns(2)

            with col1:

                player_name = st.text_input(
                    "Player Name",
                    value=player["player_name"]
                )

                age = st.number_input(
                    "Age",
                    min_value=15,
                    max_value=50,
                    value=int(player["age"])
                )

                position = st.selectbox(
                    "Position",
                    positions,
                    index=(
                        positions.index(player["position"])
                        if player["position"] in positions else 0
                    )
                )

                club_name = st.text_input(
                    "Club",
                    value=current_club,
                    help="Enter an existing club or a new club name."
                )

            with col2:

                matches = st.number_input(
                    "Matches",
                    min_value=0,
                    value=int(player["matches"])
                )

                goals = st.number_input(
                    "Goals",
                    min_value=0,
                    value=int(player["goals"])
                )

                assists = st.number_input(
                    "Assists",
                    min_value=0,
                    value=int(player["assists"])
                )

            submitted = st.form_submit_button(
                "✏️ Update Player",
                type="primary",
                use_container_width=True
            )

            if submitted:

                if not player_name.strip():

                    st.error("Player name cannot be empty.")

                elif not club_name.strip():

                    st.error("Club name cannot be empty.")

                else:

                    updated_player = {
                        "player_id": player_id,
                        "player_name": player_name.strip(),
                        "age": int(age),
                        "position": position,
                        "matches": int(matches),
                        "goals": int(goals),
                        "assists": int(assists)
                    }

                    success, message = update_player(
                        database,
                        updated_player,
                        club_name.strip()
                    )

                    if success:
                        st.session_state.operation_message = message
                        st.session_state.operation_status = "success"
                        st.rerun()
                    else:
                        st.session_state.operation_message = message
                        st.session_state.operation_status = "error"
                        st.rerun()

    # Display operation message below the Update form
    if st.session_state.operation_message:
        if st.session_state.operation_status == "success":
            st.success(st.session_state.operation_message)
        elif st.session_state.operation_status == "error":
            st.error(st.session_state.operation_message)

        st.session_state.operation_message = None
        st.session_state.operation_status = None


# ==================================================
# 23. DELETE PAGE
# ==================================================

elif operation == "🗑️ Delete":

    st.subheader("🗑️ Delete Player Record")

    show_player_table(database)

    st.divider()

    records = get_players(database)

    if not records:

        st.info("No players available to delete.")

    else:

        player_options = {
            str(row["player_id"]) + " - " + row["player_name"]:
            row["player_id"]
            for row in records
        }

        selected_player = st.selectbox(
            "Select Player to Delete",
            list(player_options.keys())
        )

        player_id = player_options[selected_player]

        player = get_player(database, player_id)

        st.warning(
            "You are about to delete the following player record."
        )

        col1, col2, col3 = st.columns(3)

        col1.write("**Player:** " + player["player_name"])
        col2.write("**Position:** " + player["position"])
        col3.write("**Player ID:** " + str(player["player_id"]))

        confirm = st.checkbox(
            "I confirm that I want to delete this record."
        )

        if st.button(
            "🗑️ Delete Player",
            type="primary",
            disabled=not confirm
        ):

            success, message = delete_player(
                database,
                player_id
            )

            if success:
                st.session_state.operation_message = message
                st.session_state.operation_status = "success"
                st.rerun()
            else:
                st.session_state.operation_message = message
                st.session_state.operation_status = "error"
                st.rerun()

    # Display operation message below the Delete section
    if st.session_state.operation_message:
        if st.session_state.operation_status == "success":
            st.success(st.session_state.operation_message)
        elif st.session_state.operation_status == "error":
            st.error(st.session_state.operation_message)

        st.session_state.operation_message = None
        st.session_state.operation_status = None


# ==================================================
# 24. FOOTER
# ==================================================

st.divider()

st.caption(
    "⚽ Football Hub | Football Club & Player Management System"
)

st.caption(
    "Built using Python, Streamlit, SQLite and MySQL."
)
