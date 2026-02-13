# Discord Quest Completer
### Made by Emodi

Automatically completes your Discord quests for you.

---

## What you need before starting

- **Discord desktop app** (not the browser version)
- **Python** installed on your PC → [Download here](https://www.python.org/downloads/)
  - During install, make sure to check **"Add Python to PATH"**

---

## How to use

**1.** Download and put these 2 files in the same folder:
- `quest_completer.py`
- `START.bat`

**2.** Open Discord and go to the quest you want to complete.
Click on it so it shows **0%** progress.

**3.** Double click **START.bat**

**4.** A black window will open. It will restart Discord automatically — this is normal, don't panic.

**5.** Once Discord reopens, go back to your quest and make sure it still shows **0%**.

**6.** Come back to the black window and press **Enter**.

**7.** Wait. The quest will complete on its own.

---

## It's not working / common problems

**"Python is not installed"**
→ Download Python from python.org, during install tick the box that says **Add Python to PATH**, then try again.

**"Discord is not open"**
→ Open Discord first, then run START.bat again.

**"No enrolled quests found"**
→ You forgot to click the quest in Discord first. Go click it so it shows 0%, then press Enter.

**"Something went wrong / error message"**
→ Close everything, reopen Discord normally, click your quest to get it to 0%, then run START.bat again.

---

## Notes

- Works on **Windows only**
- The script restarts Discord once in the background with a special flag — this is required and completely normal
- Only works on quests you have already enrolled in (showing 0%)
- `PLAY_ON_DESKTOP` and `STREAM_ON_DESKTOP` quests complete automatically but take a few minutes
