import datetime

from src.serverSettings import *
from src.stikkedApi import *

DISPLAY_KEYS = ("name", "url", "id", "comment")

def listenerDisplayList(listenersList):
    """Project listeners down to the display fields (keeps ledger/ack data out of menus)."""
    return [{k: l.get(k, "") for k in DISPLAY_KEYS} for l in listenersList]

def getListenerById(targetId):
    listenerList = getListeners()
    for listener in listenerList:
        if(listener["id"] == targetId):
            return listener
    return None


def addReplyToListener(listener_id, reply_pid, command_text=""):
    """Record an issued command paste in the local ledger for a listener."""
    config = readConfig()
    for listener in config["listeners"]:
        if listener["id"] == listener_id:
            if "replies" not in listener:
                listener["replies"] = []
            listener["replies"].append({
                "pid": reply_pid,
                "command": command_text,
                "sent": datetime.datetime.now().isoformat(timespec="seconds"),
            })
            writeConfig(config)
            return

def addAckToListener(listener_id, ack_pid, raw_text):
    """Cache an implant check-in/output paste under its listener (skips duplicates)."""
    config = readConfig()
    for listener in config["listeners"]:
        if listener["id"] == listener_id:
            if "acks" not in listener:
                listener["acks"] = []
            if any(a.get("pid") == ack_pid for a in listener["acks"]):
                return
            listener["acks"].append({
                "pid": ack_pid,
                "raw": raw_text,
                "fetched": datetime.datetime.now().isoformat(timespec="seconds"),
            })
            writeConfig(config)
            return


def getListeners():
    listenerList = readConfig()["listeners"]
    return listenerList



def postListener():
    listenerName = input("\nEnter name of the listener: ")
    listenerComment = input("\nEnter comment on listener: ")

    try:
        response = makePost(listenerName, listenerName)
    except:
        print("Error: Unable to connect to Stikked server.")

    try:
        if(response.status_code != 200):
            print("Error: Unsucessful POST request.")
        else:
            listenerInfo = {
                "name": listenerName,
                "url": response.text[:-1],
                "id": response.text [-9:-1],
                "comment": listenerComment
            }
            savePostInformation("listeners", listenerInfo)
    except:
        print("Error: Unable to process response.")






