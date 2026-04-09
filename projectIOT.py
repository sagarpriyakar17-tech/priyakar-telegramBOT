import requests
import time
from datetime import datetime

# ================================
# CONFIGURATION
# ================================

BOT_TOKEN = "8445830824:AAFz1DhdoKs2ezLvp6n3TrH5AdkG1ECfvXA"
BASE_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

REVIEWER_ID = 6752458670

DEPARTMENTS = {
    "1": ("Admin", 6172257600),
    "2": ("Infrastructure", 6844334594),

    "3": ("Academics",8477822386)
}

# ================================
# STORAGE
# ================================

user_state = {}
user_department = {}

complaints = {}
complaint_id_counter = 1

# ================================
# FUNCTIONS
# ================================

def send_message(chat_id, text, reply_markup=None):
    data = {"chat_id": chat_id, "text": text}
    if reply_markup:
        data["reply_markup"] = reply_markup

    requests.post(f"{BASE_URL}/sendMessage", json=data)


def get_updates(offset):
    return requests.get(
        f"{BASE_URL}/getUpdates",
        params={"timeout": 30, "offset": offset}
    ).json()

# ================================
# BUTTONS
# ================================

def department_buttons():
    return {
        "inline_keyboard": [
            [{"text": "Admin", "callback_data": "dept_1"}],
            [{"text": "Infrastructure", "callback_data": "dept_2"}],
            [{"text": "Academics", "callback_data": "dept_3"}]
        ]
    }

def review_view_button(cid):
    return {
        "inline_keyboard": [
            [{"text": "View Complaint", "callback_data": f"view_{cid}"}]
        ]
    }

def review_action_buttons(cid):
    return {
        "inline_keyboard": [
            [
                {"text": "Approve", "callback_data": f"approve_{cid}"},
                {"text": "Reject", "callback_data": f"reject_{cid}"}
            ]
        ]
    }

def continue_buttons():
    return {
        "inline_keyboard": [
            [
                {"text": "Continue", "callback_data": "continue"},
                {"text": "Exit", "callback_data": "exit"}
            ]
        ]
    }

# ================================
# BOT LOGIC
# ================================

def run_bot():
    global complaint_id_counter

    print("Bot Running...")
    offset = 0

    while True:
        updates = get_updates(offset)

        if not updates.get("ok"):
            time.sleep(1)
            continue

        for update in updates["result"]:
            offset = update["update_id"] + 1

            # ================================
            # BUTTON HANDLING
            # ================================

            if "callback_query" in update:
                query = update["callback_query"]
                data = query["data"]
                chat_id = query["message"]["chat"]["id"]

                # CONTINUE
                if data == "continue":
                    user_state[chat_id] = "CHOOSING"
                    send_message(
                        chat_id,
                        "You're welcome to submit another complaint.\nPlease choose a department:",
                        department_buttons()
                    )

                # EXIT
                elif data == "exit":
                    send_message(
                        chat_id,
                        "Thank you for reaching out to NHCK.\nHave a great day!"
                    )

                # SELECT DEPARTMENT
                elif data.startswith("dept_"):
                    dept_key = data.split("_")[1]
                    dept_name, _ = DEPARTMENTS[dept_key]

                    user_department[chat_id] = dept_key
                    user_state[chat_id] = "TYPING"

                    send_message(
                        chat_id,
                        f"You have selected {dept_name}.\nPlease type your complaint clearly.",
                    )

                # VIEW
                elif data.startswith("view_"):
                    cid = int(data.split("_")[1])
                    c = complaints[cid]

                    msg_text = (
                        f"Complaint ID: {cid}\n"
                        f"Department: {c['dept_name']}\n"
                        f"Message: {c['message']}\n"
                        f"Submitted on: {c['time']}\n"
                        f"Status: {c['status']}"
                    )

                    send_message(chat_id, msg_text, review_action_buttons(cid))

                # APPROVE
                elif data.startswith("approve_"):
                    cid = int(data.split("_")[1])
                    c = complaints[cid]

                    if c["status"] == "PENDING":

                        final_msg = (
                            "New Anonymous Complaint\n\n"
                            f"Department: {c['dept_name']}\n"
                            f"Message: {c['message']}\n"
                            f"Time: {c['time']}"
                        )

                        send_message(c["dept_chat_id"], final_msg)

                        # USER NOTIFIED
                        send_message(
                            c["user_id"],
                            "Your complaint has been reviewed and approved.\nIt has now been forwarded to the concerned department.",
                            continue_buttons()
                        )

                        c["status"] = "APPROVED"

                        send_message(chat_id, f"Complaint ID {cid} has been approved.")

                # REJECT
                elif data.startswith("reject_"):
                    cid = int(data.split("_")[1])
                    c = complaints[cid]

                    if c["status"] == "PENDING":

                        c["status"] = "REJECTED"

                        # USER NOTIFIED
                        send_message(
                            c["user_id"],
                            "Your complaint has been reviewed and unfortunately did not meet the requirements.\nIt has been rejected.",
                            continue_buttons()
                        )

                        send_message(chat_id, f"Complaint ID {cid} has been rejected.")

                continue

            # ================================
            # MESSAGE HANDLING
            # ================================

            if "message" not in update:
                continue

            msg = update["message"]
            chat_id = msg["chat"]["id"]
            text = msg.get("text", "").strip()

            # START
            if text == "/start":
                user_state[chat_id] = "CHOOSING"

                send_message(
                    chat_id,
                    "Greetings from NHCK.\n\nWelcome to the Anonymous Complaint System.\nPlease choose the department you would like to submit your complaint to:",
                    department_buttons()
                )
                continue

            # USER TYPES COMPLAINT
            if user_state.get(chat_id) == "TYPING":

                dept_key = user_department.get(chat_id)
                dept_name, dept_chat_id = DEPARTMENTS[dept_key]

                cid = complaint_id_counter
                complaint_id_counter += 1

                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                complaints[cid] = {
                    "user_id": chat_id,
                    "dept_name": dept_name,
                    "dept_chat_id": dept_chat_id,
                    "message": text,
                    "time": timestamp,
                    "status": "PENDING"
                }

                send_message(
                    chat_id,
                    f"Thank you. Your complaint has been successfully submitted.\nYour Complaint ID is {cid}.\nIt will now be reviewed shortly."
                )

                send_message(
                    REVIEWER_ID,
                    f"A new complaint has been submitted.\nComplaint ID: {cid}",
                    review_view_button(cid)
                )

                user_state.pop(chat_id, None)
                user_department.pop(chat_id, None)

        time.sleep(1)


# ================================
# START
# ================================

if __name__ == "__main__":
    run_bot()
