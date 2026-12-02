
# ⚽ Football Hub – Player Management System

A web-based Football Club and Player Management System developed using Python, Streamlit, SQLite and MySQL.

## Project Overview

Football Hub provides an interactive interface to manage football player records. Users can select between SQLite and MySQL databases and perform Create, Read, Update and Delete (CRUD) operations.

## Features

- Switch between SQLite and MySQL.
- Add new football player records.
- View all player records.
- Search players by name.
- Filter players by playing position.
- Update existing player details.
- Delete records with confirmation.
- View player and club information using SQL JOIN.
- Dashboard displaying player, club, goal and assist statistics.
- Automatic table refresh after CRUD operations.

## Technologies Used

- Python
- Streamlit
- SQLite
- MySQL
- Pandas
- MySQL Connector

## Database Structure

### Clubs Table

| Column | Description |
|---|---|
| club_id | Primary Key |
| club_name | Name of club |
| country | Country |
| stadium | Home stadium |
| founded_year | Year founded |

### Players Table

| Column | Description |
|---|---|
| player_id | Primary Key |
| player_name | Player name |
| age | Player age |
| position | Playing position |
| matches | Matches played |
| goals | Goals scored |
| assists | Assists |
| club_id | Foreign Key referencing Clubs |

## Installation

Clone the repository:

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## Database Configuration

SQLite uses the included `football.db` file.

MySQL connection credentials are configured using Streamlit secrets.

For local development, create:

`.streamlit/secrets.toml`

Example:

```toml
[mysql]
host = "127.0.0.1"
port = 3306
user = "root"
password = "YOUR_MYSQL_PASSWORD"
database = "football_db"
```

Do not upload this file to GitHub.

## Run the Application

```bash
streamlit run app.py
```

The application will open in your web browser.

## Deployment

The application can be deployed using Streamlit Community Cloud by connecting the GitHub repository and configuring MySQL credentials through Streamlit secrets.
