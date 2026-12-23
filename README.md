# Time Capsule ⏳

Write a message today. It opens on the date you choose.

**Live Demo:** https://time-capsule-o8jt.onrender.com

A digital time capsule web application: write a message for the future, lock it with a date and time, and nobody — not even you — can read it until that moment arrives.

## Features
- Register / Login / Logout with hashed passwords
- Create a time capsule with a title, message and unlock date-time
- Real date lock: the locked message is never sent from the server to the browser before the unlock time, so it cannot be read early through browser tools
- Live countdown timer for every locked capsule
- "My Time Capsules" list
- Delete a capsule
- Responsive design — works on mobile and laptop

## Tech Stack
- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python (Flask)
- **Database:** SQLite

## How to Run
```bash
# Python 3.9+ required
python -m venv venv

# Windows:   venv\Scripts\activate
# Mac/Linux: source venv/bin/activate

pip install -r requirements.txt
python app.py
```
Then open http://127.0.0.1:5000 in your browser. The SQLite database (`capsule.db`) is created automatically.

## Project Structure
- `app.py` — Flask backend + SQLite database
- `templates/` — HTML pages
- `static/style.css` — design
- `static/app.js` — countdown timer + form validation

## Future Scope
- Email reminders when a capsule unlocks
- Sharing a capsule with another person
- Photo attachments

## Author
Tushar — B.Tech CSE (Artificial Intelligence & Data Science), 3rd Year
KIIT College of Engineering, Maruti Kunj, Gurugram, Haryana
