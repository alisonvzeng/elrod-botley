import json
import logging
import os
import threading
from collections import Counter
from pathlib import Path

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

# Channel IDs (not names): private channels all report the name "privategroup".
MAIN = os.environ["MAIN_CHANNEL_ID"]
MAFIA = os.environ["MAFIA_CHANNEL_ID"]
MODS = os.environ["MODS_CHANNEL_ID"]
LOG = os.environ.get("LOG_CHANNEL_ID")  # optional, keep it mods-only

STATE_FILE = Path(os.environ.get("STATE_FILE", "data/state.json"))
LOCK = threading.Lock()


def new_state(is_day=False):
    return {"is_day": is_day, "votes": {}, "mod_votes": {}}


def load_state():
    return json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else new_state()


def save_state():
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state))
    tmp.replace(STATE_FILE)


state = load_state()
app = App(token=os.environ["SLACK_BOT_TOKEN"])


def tally():
    """Player votes plus moderator adjustments."""
    counts = Counter(state["votes"].values())
    for name, n in state["mod_votes"].items():
        counts[name] += n
    return +counts  # drops zero and negative entries


def format_tally(title):
    rows = [f"{name}: {n}" for name, n in tally().most_common()]
    return "\n".join([title] + (rows or ["No votes."]))


def phase_name():
    return "Day" if state["is_day"] else "Night"


def can_vote_in(channel):
    return channel == (MAIN if state["is_day"] else MAFIA)


def clean(text):
    return (text or "").strip().lstrip("@").lower()


def announce(client, channel, message):
    client.chat_postMessage(channel=channel, text=message)
    if LOG and LOG != channel:
        client.chat_postMessage(channel=LOG, text=message)


@app.command("/vote")
def vote(ack, command, respond, client):
    ack()
    channel, user = command["channel_id"], command["user_id"]
    target = clean(command.get("text"))
    if not target:
        return respond("Usage: /vote name")
    with LOCK:
        if channel == MODS:
            state["mod_votes"][target] = state["mod_votes"].get(target, 0) + 1
            verb = "added a vote for"
        elif can_vote_in(channel):
            previous = state["votes"].get(user)
            if previous == target:
                return respond(f"You're already voting for {target}.")
            state["votes"][user] = target
            verb = "changed their vote to" if previous else "voted for"
        else:
            return respond(f"You can't vote here right now. It is {phase_name()}.")
        save_state()
        count = tally()[target]
    announce(client, channel, f"<@{user}> {verb} {target}. Current votes: {count}")


@app.command("/removevote")
def remove_vote(ack, command, respond, client):
    ack()
    channel, user = command["channel_id"], command["user_id"]
    with LOCK:
        if channel == MODS:
            target = clean(command.get("text"))
            if tally()[target] < 1:
                return respond("That name has no votes to remove.")
            state["mod_votes"][target] = state["mod_votes"].get(target, 0) - 1
        elif can_vote_in(channel):
            target = state["votes"].pop(user, None)
            if target is None:
                return respond("You haven't voted this phase.")
        else:
            return respond(f"You can't do that here right now. It is {phase_name()}.")
        save_state()
        count = tally()[target]
    announce(client, channel, f"<@{user}> removed a vote for {target}. Current votes: {count}")


@app.command("/currentvotes")
def current_votes(ack, command, respond):
    ack()
    channel = command["channel_id"]
    with LOCK:
        if channel == MODS or can_vote_in(channel):
            respond(format_tally("The current votes are:"))
        else:
            respond(f"You can't view votes here right now. It is {phase_name()}.")


@app.command("/endphase")
def end_phase(ack, command, respond, client):
    ack()
    global state
    if command["channel_id"] != MODS:
        return respond("This is a mod command! Thanks for being a curious goose :)")
    with LOCK:
        old = phase_name()
        results = format_tally("The final votes are:")
        state = new_state(is_day=not state["is_day"])
        save_state()
        new = phase_name()
    client.chat_postMessage(channel=MODS, text=f"{results}\n\nPhase changed from {old} to {new}.")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    SocketModeHandler(app, os.environ["SLACK_APP_TOKEN"]).start()