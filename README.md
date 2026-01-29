# To-Do Manager
A To-Do list management web application built with Flask and SQLAlchemy.
## Features
### User authentication
1. Sign up and Log in functionalities
2. Multiple To-Do lists per user
3. Lists and UI preferences persist across sessions
### Friendly and responsive interface
1. Drag-and-drop item ordering
2. Inline item creation and completion
3. Tracking list completion + individual progress bar
4. Card-based layout
## Tech Stack
1. Python / Flask
2. SQLAlchemy (ORM)
3. Jinja2 (Templating)
4. Tailwind CSS (Styling)
5. Vanilla JavaScript
## Screenshots
<img width="1206" height="848" alt="Screenshot 2026-01-29 170919" src="https://github.com/user-attachments/assets/0942b8cd-2d78-4a42-aa9e-620e6bb196e8" />
<img width="1556" height="842" alt="Screenshot 2026-01-29 171050" src="https://github.com/user-attachments/assets/1b9a1ea2-942c-4549-ae25-d367b6fb76da" />

## Local Setup

```bash 
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt
flask run

