# Complete WhatsApp Reminder Setup Guide for Windows
## For Non-Programmers - Step by Step

---

## What This Program Does

This program automatically sends WhatsApp messages to your contacts every Monday at 9:00 AM. It uses your computer and your WhatsApp account through WhatsApp Web (the browser version of WhatsApp).

⚠️ **Important Requirements:**
- Your computer must be turned on and connected to the internet at 9:00 AM every Monday
- You need a smartphone with WhatsApp installed
- This may violate WhatsApp's Terms of Service (use at your own risk)

---

## Part 1: Installing Required Software

### Step 1: Install Python

1. **Open your web browser** (Chrome, Edge, Firefox, etc.)

2. **Go to this website:** https://www.python.org/downloads/

3. **Click the yellow button** that says "Download Python 3.x.x"
   - The exact version number doesn't matter, as long as it's 3.8 or higher

4. **Wait for the download to complete**
   - The file will be named something like `python-3.12.0-amd64.exe`
   - It will usually download to your "Downloads" folder

5. **Find the downloaded file**
   - Open File Explorer (the folder icon in your taskbar)
   - Click on "Downloads" in the left sidebar
   - Look for a file that starts with "python-3"

6. **Double-click the file to run it**

7. **VERY IMPORTANT:** Before clicking "Install Now"
   - Look at the bottom of the window
   - Find the checkbox that says **"Add Python to PATH"**
   - **Click this checkbox to enable it** ✓
   - This step is critical! The program won't work without it.

8. **Click "Install Now"**
   - Wait for the installation to complete (2-5 minutes)
   - Click "Close" when it's done

9. **Verify Python is installed:**
   - Press the **Windows key** + **R** on your keyboard
   - Type `cmd` and press Enter
   - A black window will appear (this is called "Command Prompt")
   - Type: `python --version`
   - Press Enter
   - You should see something like "Python 3.12.0"
   - Type `exit` and press Enter to close the window

---

### Step 2: Install Google Chrome

1. **If you already have Google Chrome installed, skip to Step 3**

2. **Go to this website:** https://www.google.com/chrome/

3. **Click "Download Chrome"**

4. **Run the downloaded file** and follow the installation steps

5. **Open Chrome** to make sure it works

---

### Step 3: Download the WhatsApp Reminder Program

You need to get the program files from the person who shared them with you. They should provide you with a folder containing these files:

**Required Files:**
- `whatsapp_reminder.py` (the main program)
- `test_reminder.py` (for testing)
- `monitor.py` (to check if messages were sent)
- `requirements.txt` (list of needed components)
- `.env` (configuration file)
- `.gitignore` (ignore this file)

**How to get the files:**

**Option A: If you received a ZIP file:**
1. Right-click the ZIP file
2. Click "Extract All"
3. Choose where to save it (Desktop is fine)
4. Click "Extract"

**Option B: If you received a folder:**
1. Copy the entire folder to your Desktop or Documents folder

For this guide, we'll assume the folder is on your Desktop and called `whatsapp_scheduler`

---

## Part 2: Setting Up the Program

### Step 4: Set Up the Virtual Environment

A "virtual environment" is like a private workspace for this program. It keeps everything organized.

1. **Open File Explorer**
   - Click the folder icon in your taskbar

2. **Navigate to the program folder**
   - Go to Desktop (or wherever you saved the folder)
   - Find the `whatsapp_scheduler` folder
   - Click inside the address bar at the top (where it shows the folder path)
   - The path will be highlighted in blue
   - Press **Ctrl + C** to copy it
   - Example path: `C:\Users\YourName\Desktop\whatsapp_scheduler`

3. **Open Command Prompt in this folder**
   - Press **Windows key** + **R**
   - Type `cmd` and press Enter
   - In the black window that appears, type: `cd ` (that's "cd" followed by a space)
   - Press **Ctrl + V** to paste the folder path
   - Press Enter
   - You should now see your folder path in the command prompt

4. **Create the virtual environment**
   - Type this exactly: `python -m venv venv`
   - Press Enter
   - Wait 30-60 seconds (you won't see much happening)
   - When you see the path again, it's done

5. **Activate the virtual environment**
   - Type this exactly: `venv\Scripts\activate`
   - Press Enter
   - You should now see `(venv)` at the beginning of the line
   - This means the virtual environment is active

---

### Step 5: Install Required Components

These are extra pieces of software the program needs to work.

1. **Make sure your virtual environment is still active**
   - You should see `(venv)` at the start of the command line
   - If not, type `venv\Scripts\activate` and press Enter

2. **Install the components**
   - Type this exactly: `pip install -r requirements.txt`
   - Press Enter
   - You'll see lots of text scrolling by - this is normal
   - Wait for it to finish (1-3 minutes)
   - When you see the path again, it's done

---

### Step 6: Configure Your Settings

Now you need to tell the program who to send messages to and what to say.

1. **Open the `.env` file**
   - Go back to File Explorer
   - Open your `whatsapp_scheduler` folder
   - Find the file named `.env`
   - **Note:** If you can't see files starting with a dot (.), you need to show hidden files:
     - In File Explorer, click "View" at the top
     - Check the box "Hidden items"
   - Right-click the `.env` file
   - Choose "Open with"
   - Select "Notepad"

2. **Edit the configuration**

You'll see something like this:
```
# WhatsApp Reminder Configuration

# Your message content (use \n for newlines)
MESSAGE=🔔 Weekly Reminder\n\nThis is your Monday morning reminder!\n\nHave a great week!

# Recipients (separate multiple with semicolons)
# Use exact names as they appear in WhatsApp
RECIPIENTS=Contact Name;Group Name;Another Contact

# Chrome profile directory (stores login session)
CHROME_PROFILE_PATH=./chrome_profile
```

3. **Change the MESSAGE**
   - Find the line that starts with `MESSAGE=`
   - After the equals sign, type your message
   - Use `\n` when you want a line break
   - Example: `MESSAGE=Hello team!\n\nDon't forget our meeting today!\n\nThanks!`

4. **Change the RECIPIENTS**
   - Find the line that starts with `RECIPIENTS=`
   - After the equals sign, type the names of your contacts
   - Use **exact names as they appear in WhatsApp**
   - Separate multiple recipients with semicolons (`;`)
   - Examples:
     - Single person: `RECIPIENTS=John Smith`
     - Multiple people: `RECIPIENTS=John Smith;Mary Johnson;Project Team`
     - Groups work too: `RECIPIENTS=Family Group;Work Team`

5. **Save the file**
   - Click "File" → "Save" in Notepad
   - Close Notepad

---

## Part 3: Testing the Program

### Step 7: First Test Run

Before setting up automatic messages, let's make sure everything works.

1. **Go back to Command Prompt**
   - The window should still be open from Step 5
   - If you closed it:
     - Press **Windows key** + **R**
     - Type `cmd` and press Enter
     - Type `cd ` then paste your folder path
     - Type `venv\Scripts\activate`

2. **Make sure you're in the right folder and virtual environment is active**
   - You should see `(venv)` at the start
   - You should see your folder path

3. **Edit the test file first**
   - Go to File Explorer
   - Open the `whatsapp_scheduler` folder
   - Right-click `test_reminder.py`
   - Open with Notepad
   - Find the line that says: `os.environ['RECIPIENTS'] = 'Your Test Contact'`
   - Change `'Your Test Contact'` to the name of ONE real WhatsApp contact
   - Example: `os.environ['RECIPIENTS'] = 'John Smith'`
   - Save and close

4. **Run the test**
   - In Command Prompt, type: `python test_reminder.py`
   - Press Enter

5. **What happens next:**
   - Google Chrome will open automatically (don't close it!)
   - It will go to WhatsApp Web
   - **First time only:** You'll need to scan a QR code

---

### Step 8: Scanning the QR Code (First Time Only)

1. **When Chrome opens to WhatsApp Web:**
   - You'll see a large QR code on the screen
   - Don't close Chrome!

2. **On your phone:**
   - Open WhatsApp
   - **iPhone users:**
     - Tap "Settings" (bottom right)
     - Tap "Linked Devices"
     - Tap "Link a Device"
   - **Android users:**
     - Tap the three dots (top right)
     - Tap "Linked devices"
     - Tap "Link a device"

3. **Scan the QR code:**
   - Point your phone camera at the QR code on your computer screen
   - Wait for it to connect

4. **After scanning:**
   - WhatsApp Web will load on your computer
   - The program will automatically find your contact
   - It will send the test message
   - Chrome will close automatically
   - You should see "Test successful!" in the Command Prompt

5. **Check your phone:**
   - Open WhatsApp
   - You should see the test message was sent to your contact

6. **Important:** After this first time, you won't need to scan the QR code again. Your computer will remember the login.

---

### Step 9: Test with Your Real Settings

Now let's test with your actual recipients and message.

1. **In Command Prompt, type:** `python whatsapp_reminder.py`
2. **Press Enter**
3. **Chrome will open** (no QR code this time!)
4. **The program will send messages** to all recipients in your `.env` file
5. **Wait until you see:** "REMINDER PROCESS COMPLETED"
6. **Check your phone** to verify messages were sent

---

## Part 4: Check Message Status

You can check if messages were sent successfully.

1. **In Command Prompt, type:** `python monitor.py`
2. **Press Enter**
3. **You'll see a report showing:**
   - When the program last ran
   - Which messages were sent successfully
   - Any messages that failed
   - Any messages waiting to retry

---

## Part 5: Setting Up Automatic Weekly Messages

Now we'll make the program run automatically every Monday at 9:00 AM.

### Step 10: Create a Batch File

A batch file is like a shortcut that runs the program.

1. **Open Notepad**
   - Press **Windows key**
   - Type "notepad"
   - Press Enter

2. **Copy and paste this text:**

```batch
@echo off
echo Starting WhatsApp Reminder...
cd /d C:\Users\YourName\Desktop\whatsapp_scheduler
call venv\Scripts\activate
python whatsapp_reminder.py
if errorlevel 1 (
    echo Reminder script failed!
    pause
    exit /b 1
)
echo Reminder completed successfully
exit /b 0
```

3. **Edit the path:**
   - Find the line: `cd /d C:\Users\YourName\Desktop\whatsapp_scheduler`
   - Replace `C:\Users\YourName\Desktop\whatsapp_scheduler` with YOUR actual folder path
   - To get your path:
     - Open File Explorer
     - Go to your `whatsapp_scheduler` folder
     - Click in the address bar at the top
     - Copy the path (Ctrl + C)
     - Paste it in Notepad (Ctrl + V)

4. **Save the file:**
   - Click "File" → "Save As"
   - Navigate to your `whatsapp_scheduler` folder
   - In "File name", type: `run_reminder.bat`
   - In "Save as type", choose "All Files"
   - Click "Save"
   - Close Notepad

---

### Step 11: Set Up Windows Task Scheduler

Windows Task Scheduler is like an alarm clock for your computer. It will run the program at a specific time.

1. **Open Task Scheduler**
   - Press **Windows key**
   - Type "Task Scheduler"
   - Click on "Task Scheduler" when it appears

2. **Create a new task**
   - On the right side, click "Create Basic Task"
   - A wizard will open

3. **Name your task**
   - Name: Type "WhatsApp Weekly Reminder"
   - Description: Type "Sends WhatsApp messages every Monday at 9 AM"
   - Click "Next"

4. **Set the trigger (when it runs)**
   - Select "Weekly"
   - Click "Next"
   - Start date: Choose today's date (or any date)
   - Start time: Type "9:00:00 AM"
   - Check the box for "Monday"
   - Recur every: Make sure it says "1 weeks"
   - Click "Next"

5. **Set the action (what it does)**
   - Select "Start a program"
   - Click "Next"
   - Click "Browse"
   - Navigate to your `whatsapp_scheduler` folder
   - Select `run_reminder.bat`
   - Click "Open"
   - Click "Next"

6. **Review and finish**
   - Read the summary
   - Check the box "Open the Properties dialog for this task when I click Finish"
   - Click "Finish"

7. **Configure additional settings**
   - A properties window will open
   - Click the "Conditions" tab
   - **UNCHECK** "Start the task only if the computer is on AC power"
   - This ensures it runs even on battery
   - Click the "Settings" tab
   - **CHECK** "Run task as soon as possible after a scheduled start is missed"
   - This runs it if your computer was off at 9 AM
   - Click "OK"

8. **Enter your Windows password if prompted**

---

### Step 12: Test the Scheduled Task

Let's make sure the task works without waiting until Monday.

1. **In Task Scheduler:**
   - Find your task in the list (it should be in "Task Scheduler Library")
   - Click on "WhatsApp Weekly Reminder"

2. **Run it manually:**
   - On the right side, click "Run"
   - Chrome should open
   - Messages should be sent
   - Chrome should close

3. **If it works:**
   - You're all set!
   - The task will run automatically every Monday at 9:00 AM

4. **If it doesn't work:**
   - See the Troubleshooting section below

---

## Part 6: What to Expect Each Week

### How It Works

Every Monday at 9:00 AM:
1. Your computer will automatically open Chrome (you'll see the window)
2. Chrome will go to WhatsApp Web
3. The program will send your message to each recipient
4. Chrome will close
5. Done! The whole process takes 30-60 seconds per recipient

### Important Notes

✅ **Your computer must be:**
- Turned on
- Connected to the internet
- Not in sleep mode

✅ **Your phone must be:**
- Connected to the internet
- WhatsApp must be working

❌ **The program will NOT work if:**
- Your computer is off or asleep
- You're not connected to the internet
- You logged out of WhatsApp on your phone
- You unlinked the device in WhatsApp settings

---

## Troubleshooting Common Problems

### Problem 1: "Python is not recognized"

**What it means:** Windows can't find Python

**How to fix:**
1. Uninstall Python (Settings → Apps → Find Python → Uninstall)
2. Download Python again from python.org
3. When installing, CHECK the "Add Python to PATH" box
4. Try again

---

### Problem 2: QR Code Appears Every Time

**What it means:** Chrome isn't saving your WhatsApp login

**How to fix:**
1. Make sure you're not deleting the `chrome_profile` folder
2. Make sure Chrome can save data (not in Incognito mode)
3. Try scanning the QR code again

---

### Problem 3: Contact Not Found

**What it means:** The program can't find the contact name

**How to fix:**
1. Open WhatsApp on your phone
2. Check the EXACT spelling of the contact or group name
3. Copy the name exactly (including spaces and capitalization)
4. Update your `.env` file with the exact name

---

### Problem 4: Messages Don't Send

**What it means:** Something is blocking the message

**How to fix:**
1. Check your internet connection
2. Open WhatsApp on your phone - make sure it's working
3. Check if WhatsApp Web is still linked:
   - On phone: WhatsApp → Settings → Linked Devices
   - You should see "Windows" or your computer name
   - If not, run the program again and scan QR code

---

### Problem 5: Task Doesn't Run Automatically

**What it means:** Task Scheduler isn't working properly

**How to fix:**
1. Open Task Scheduler
2. Find your task
3. Right-click it and choose "Properties"
4. Check the "Conditions" tab:
   - UNCHECK "Start only if on AC power"
5. Check the "Settings" tab:
   - CHECK "Run task as soon as possible after scheduled start is missed"
6. Click "OK"
7. Try running it manually (Right-click → Run)

---

### Problem 6: Chrome Doesn't Open

**What it means:** The program can't find Chrome

**How to fix:**
1. Make sure Chrome is installed
2. Open Chrome manually to verify it works
3. Close Chrome
4. Try running the program again

---

## How to Change Settings Later

### To Change Your Message or Recipients

1. Open the `whatsapp_scheduler` folder
2. Right-click the `.env` file
3. Open with Notepad
4. Change the MESSAGE or RECIPIENTS lines
5. Save and close

That's it! Changes take effect immediately.

### To Change the Schedule

1. Open Task Scheduler
2. Find "WhatsApp Weekly Reminder"
3. Right-click → Properties
4. Click the "Triggers" tab
5. Double-click the trigger
6. Change the time or day
7. Click "OK" twice

---

## How to Stop the Program

### To Stop It Temporarily

1. Open Task Scheduler
2. Find "WhatsApp Weekly Reminder"
3. Right-click → Disable
4. To start again: Right-click → Enable

### To Remove It Completely

1. Open Task Scheduler
2. Find "WhatsApp Weekly Reminder"
3. Right-click → Delete
4. Confirm

The program won't run anymore, but the files are still on your computer.

### To Delete Everything

1. Open Task Scheduler and delete the task (see above)
2. On your phone: WhatsApp → Settings → Linked Devices → Remove the computer
3. Delete the `whatsapp_scheduler` folder from your computer

---

## Getting Help

If something isn't working:

1. **Check the log file:**
   - Open your `whatsapp_scheduler` folder
   - Find `whatsapp_reminder.log`
   - Open it with Notepad
   - The last few lines will show what went wrong

2. **Run the monitor:**
   - Open Command Prompt
   - Navigate to your folder: `cd C:\Users\YourName\Desktop\whatsapp_scheduler`
   - Activate environment: `venv\Scripts\activate`
   - Run: `python monitor.py`
   - This shows delivery status

3. **Test manually:**
   - Run `python test_reminder.py` to test with one contact
   - This helps identify if it's a setup problem or a scheduling problem

---

## Summary Checklist

Before Monday 9 AM, make sure:

- [ ] Python is installed (with PATH checked)
- [ ] Google Chrome is installed
- [ ] All program files are in one folder
- [ ] Virtual environment is created (`venv` folder exists)
- [ ] Components are installed (you ran `pip install -r requirements.txt`)
- [ ] `.env` file has your message and recipient names (exact spelling!)
- [ ] You successfully sent a test message
- [ ] QR code was scanned (first time only)
- [ ] `run_reminder.bat` file exists with correct path
- [ ] Task Scheduler task is created and enabled
- [ ] You tested the task manually and it worked
- [ ] Your computer will be on and online Monday at 9 AM

---

## Quick Reference Commands

**Open folder in Command Prompt:**
```
cd C:\Users\YourName\Desktop\whatsapp_scheduler
```

**Activate virtual environment:**
```
venv\Scripts\activate
```

**Test with one contact:**
```
python test_reminder.py
```

**Run with all recipients:**
```
python whatsapp_reminder.py
```

**Check delivery status:**
```
python monitor.py
```

---

**Congratulations!** You've set up your automatic WhatsApp reminder system. It will now send messages every Monday at 9:00 AM without you having to do anything.

Remember: Keep your computer on and connected to the internet on Monday mornings!