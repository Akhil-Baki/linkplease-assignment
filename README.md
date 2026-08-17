# LinkPlease Tech Intern Assignment

A FastAPI implementation of a simplified LinkPlease Instagram automation system.

## Features

- Create keyword-based DM rules
- Receive comment webhooks
- Case-insensitive keyword matching
- Duplicate event protection
- Prevent duplicate DMs for the same user and rule
- Background DM processing
- Retry handling for temporary API failures
- Delivery status checking
- Live statistics

## Run locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload