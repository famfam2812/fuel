# ⛽ Fuel Tracker Web App

A beautiful, fast web application for tracking fuel taken from a trailer. Runs locally on your computer with all data stored in a SQLite database.

## Features

- 🔐 User authentication (login/register)
- 📊 Dashboard with fuel statistics
- ➕ Add fuel logs with amount, unit, and notes
- 📝 View complete fuel log history
- 🗑️ Delete fuel log entries
- 💾 All data stored locally in SQLite database
- 🎨 Beautiful, modern UI with Tailwind CSS

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the Application

```bash
python app.py
```

### 3. Access the App

Open your browser and go to: **http://127.0.0.1:5002**

## Usage

1. **Create an Account**: Click "Sign up here" on the login page to create a new account
2. **Log In**: Use your username and password to log in
3. **Add Fuel Logs**: Enter the amount of fuel taken, select the unit (gallons/liters), add optional notes, and click "Add Log"
4. **View History**: See all your fuel logs in the table below
5. **View Statistics**: Check your total fuel logged, number of entries, and average per entry at the top of the dashboard

## Database

The app uses SQLite and automatically creates a database file (`fuel_tracker.db`) in the project directory. All data is stored locally on your computer.

## Technology Stack

- **Backend**: Python + Flask
- **Database**: SQLite
- **Frontend**: HTML + Tailwind CSS (via CDN)
- **Authentication**: Werkzeug password hashing

## Notes

- The app runs on `127.0.0.1:5002` by default (localhost only)
- All data is stored in `fuel_tracker.db` in the project directory
- The secret key is randomly generated on each run (for production, set a fixed secret key in `app.py`)

