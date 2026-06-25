import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")

# Scheduling times (24h format, local timezone)
PLANNING_HOUR = 21
PLANNING_MINUTE = 0

MORNING_HOUR = 9
MORNING_MINUTE = 0

REVIEW_HOUR = 20
REVIEW_MINUTE = 30

# Checkin interval in minutes (random range)
CHECKIN_MIN_INTERVAL = 90
CHECKIN_MAX_INTERVAL = 150

# If no update for this many minutes, send pressure message
SILENCE_THRESHOLD_MINUTES = 120

# Max realistic day hours before warning
MAX_DAY_HOURS = 10
