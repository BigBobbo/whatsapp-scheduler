# Raspberry Pi Quick Start Guide
## Get Running in 10 Minutes

---

## Prerequisites

- Raspberry Pi (3B+ or newer) with Raspberry Pi OS installed
- Internet connection
- WhatsApp on your phone

---

## Quick Setup (Copy and Paste These Commands)

### 1. Transfer Files to Raspberry Pi

Copy the entire `whatsapp_scheduler` folder to your Raspberry Pi's home directory:
```bash
/home/pi/whatsapp_scheduler
```

### 2. Run the Automated Setup Script

Open Terminal on your Raspberry Pi and run:

```bash
cd ~/whatsapp_scheduler
bash setup_pi.sh
```

This script will:
- ✅ Install all required packages (Python, Chromium, ChromeDriver)
- ✅ Create virtual environment
- ✅ Install Python dependencies
- ✅ Make scripts executable
- ✅ Set up systemd timer (if you choose)
- ✅ Create template .env file

**The script will ask if you want automatic scheduling - say YES**

---

### 3. Configure Your Settings

Edit the configuration file:

```bash
nano ~/.env
```

Or:

```bash
nano ~/whatsapp_scheduler/.env
```

Change these lines:
```env
MESSAGE=Your custom message here\n\nWith line breaks
RECIPIENTS=John Smith;Mary Johnson;Team Group
```

**Use exact names as they appear in WhatsApp!**

Press `Ctrl+O` to save, `Enter` to confirm, `Ctrl+X` to exit.

---

### 4. First Test Run

```bash
cd ~/whatsapp_scheduler
source venv/bin/activate
python test_reminder.py
```

**What happens:**
1. Chromium browser opens
2. Shows WhatsApp Web QR code
3. Scan with your phone (WhatsApp → Settings → Linked Devices)
4. Message sends automatically
5. Browser closes

**You only need to scan QR code ONCE!**

---

### 5. Test with All Recipients

```bash
python whatsapp_reminder.py
```

Check your phone - all recipients should have received the message.

---

### 6. Verify Automatic Scheduling

Check if the timer is running:

```bash
sudo systemctl status whatsapp-reminder.timer
```

You should see:
- **Active: active (waiting)**
- Next run time: Next Monday at 9:00 AM

---

## That's It! You're Done! 🎉

The system will now:
- ✅ Send messages every Monday at 9:00 AM
- ✅ Track delivery status
- ✅ Retry failed messages
- ✅ Run completely automatically

---

## Key Differences from Mac/Windows

| Feature | Mac/Windows | Raspberry Pi |
|---------|-------------|--------------|
| Browser | Chrome | Chromium |
| Driver | webdriver-manager | System chromedriver |
| Scheduling | Task Scheduler/launchd | systemd |
| Always-on | No | Yes (24/7) |
| Power usage | 50-300W | ~5W |
| Cost to run | $5-30/month | ~$0.50/month |

---

## Useful Commands

### Check if it's scheduled:
```bash
sudo systemctl status whatsapp-reminder.timer
```

### Check last run:
```bash
sudo systemctl status whatsapp-reminder.service
```

### View logs:
```bash
tail -f ~/whatsapp_scheduler/whatsapp_reminder.log
```

### Check delivery status:
```bash
cd ~/whatsapp_scheduler
source venv/bin/activate
python monitor.py
```

### Run immediately (for testing):
```bash
sudo systemctl start whatsapp-reminder.service
```

### Stop automatic runs:
```bash
sudo systemctl stop whatsapp-reminder.timer
sudo systemctl disable whatsapp-reminder.timer
```

### Start automatic runs again:
```bash
sudo systemctl enable whatsapp-reminder.timer
sudo systemctl start whatsapp-reminder.timer
```

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'selenium'"
```bash
cd ~/whatsapp_scheduler
source venv/bin/activate
pip install -r requirements.txt
```

### "Failed to initialize Chromium WebDriver"
```bash
sudo apt install chromium-browser chromium-chromedriver
```

### QR Code appears every time
The `chrome_profile` folder is being deleted. Make sure:
```bash
ls -la ~/whatsapp_scheduler/chrome_profile
```
If it doesn't exist, run the program again and scan QR code.

### Messages not sending
1. Check internet connection
2. Check WhatsApp is linked:
   - On phone: WhatsApp → Settings → Linked Devices
   - Should show your Raspberry Pi
3. Check logs: `tail ~/whatsapp_scheduler/whatsapp_reminder.log`

### Browser doesn't open when scheduled
If running headless (no monitor), enable headless mode:
```bash
nano ~/whatsapp_scheduler/whatsapp_reminder.py
```

Find and uncomment this line (around line 177):
```python
chrome_options.add_argument("--headless=new")
```

---

## Files You Received

```
whatsapp_scheduler/
├── whatsapp_reminder.py          # Mac/Windows version
├── whatsapp_reminder_pi.py       # Raspberry Pi version (use this!)
├── test_reminder.py              # Test script
├── monitor.py                    # Check delivery status
├── .env                          # Your configuration
├── requirements.txt              # Mac/Windows dependencies
├── requirements_pi.txt           # Raspberry Pi dependencies
├── run_reminder.sh               # Runner script
├── setup_pi.sh                   # Automated setup
├── whatsapp-reminder.service     # Systemd service file
├── whatsapp-reminder.timer       # Systemd timer file
├── RASPBERRY_PI_SETUP_GUIDE.md   # Detailed guide
└── RASPBERRY_PI_QUICK_START.md   # This file
```

---

## What to Use

**Use `whatsapp_reminder_pi.py` on Raspberry Pi** (or rename it to `whatsapp_reminder.py`)

The Pi version:
- ✅ Uses Chromium instead of Chrome
- ✅ Uses system chromedriver
- ✅ Optimized for ARM architecture
- ✅ Lower memory usage

---

## Remote Access (Optional)

### Via SSH:
```bash
ssh pi@raspberrypi.local
```

Then run commands remotely!

### Via VNC:
1. Enable VNC: `sudo raspi-config` → Interface Options → VNC → Yes
2. Download VNC Viewer on your computer
3. Connect to: `raspberrypi.local`

---

## Support

For detailed troubleshooting and advanced configuration, see:
- `RASPBERRY_PI_SETUP_GUIDE.md` - Complete detailed guide
- `CLAUDE.md` - Project overview and architecture

---

**Happy Scheduling! Your Raspberry Pi will now send WhatsApp reminders every Monday at 9 AM! 📅📱**