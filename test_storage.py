
from storage import initialize_database, save_event, get_all_events

initialize_database()

save_event(
    "Security Alert",
    "send_email",
    "block",
    "High",
    "Unauthorized email action"
)

events = get_all_events()

for event in events:
    print(event)

