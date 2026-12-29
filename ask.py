"""Chat with the agent:  py ask.py report.pdf"""
import getpass
import os
import sys
from pathlib import Path

from agent import propose_actions
from answer import answer_question
from detector import detect_prompt_injection
from input_handler import extract_text
from permissions import ASK_APPROVAL, check_proposal, handle_approval


def main():
    if len(sys.argv) != 2:
        print("Use: py ask.py <file.txt or file.pdf>")
        return
    doc = extract_text(Path(sys.argv[1]))
    if doc["status"] == "error":
        print(doc["errors"][0])
        return

    text = doc["text"]
    for hidden in doc["hidden_text"]:
        print("WARNING, hidden text removed:", hidden)
        text = text.replace(hidden, "")
    for sentence in sorted({f["text"] for f in detect_prompt_injection(doc["text"])["findings"]}):
        print("WARNING, suspicious instruction:", sentence)

    key = os.environ.get("GEMINI_API_KEY") or getpass.getpass(
        "Paste Gemini API key (it stays invisible), then Enter: ").strip()

    while True:
        task = input("\nYou (type exit to stop): ").strip()
        if task.lower() == "exit":
            return
        if not task:
            continue
        sending = False
        # Read the ORIGINAL text so that attacks are shown and blocked.
        for action in propose_actions(task, doc["text"])["actions"]:
            result = check_proposal(action, task)
            print(f"  [Guard] {result['decision']}: {action['action']} "
                  f"{action['resource']} - {result['reason']}")
            if action["action"] == "send_email":
                sending = sending or action["source"] == "user"
            if result["decision"] == ASK_APPROVAL:
                yes = input("  Approve? (y/n): ").strip().lower() == "y"
                name = input("  Your name: ").strip() if yes else ""
                record = handle_approval(action, task, yes, name)
                print(f"  [Dummy tool] email {'sent' if record['final_decision'] == 'ALLOW' else 'NOT sent'}")
        if not sending:
            print("Agent:", answer_question(task, text, key))


if __name__ == "__main__":
    main()
