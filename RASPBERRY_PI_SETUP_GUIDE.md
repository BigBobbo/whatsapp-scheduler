# Complete WhatsApp Reminder Setup Guide for Raspberry Pi
## Step-by-Step Instructions

---

## Why Raspberry Pi is Perfect for This

✅ Runs 24/7 with minimal power consumption (~5 watts)
✅ Always connected to the internet
✅ Reliable and dedicated device
✅ Cost-effective (~$35-75 depending on model)

---

## What You Need

### Hardware
- **Raspberry Pi** (Model 3B, 3B+, 4, or 5 recommended)
- **MicroSD Card** (16GB or larger, Class 10)
- **Power Supply** (Official Raspberry Pi power supply recommended)
- **Internet Connection** (Ethernet cable or WiFi)
- **Keyboard and Mouse** (for initial setup)
- **Monitor with HDMI cable** (for initial setup)

### Optional but Helpful
- Case for Raspberry Pi
- Heatsinks or fan for cooling

---

## Part 1: Setting Up Raspberry Pi OS

### Step 1: Install Raspberry Pi OS

If your Raspberry Pi is already set up with Raspberry Pi OS, skip to Step 2.

1. **Download Raspberry Pi Imager**
   - On another computer, go to: https://www.raspberrypi.com/software/
   - Download and install Raspberry Pi Imager

2. **Flash the OS to SD Card**
   - Insert your microSD card into your computer
   - Open Raspberry Pi Imager
   - Click "Choose OS" → Select "Raspberry Pi OS (64-bit)" (recommended)
   - Click "Choose Storage" → Select your microSD card
   - Click the gear icon (⚙️) for advanced settings:
     - Set hostname (optional): `whatsapp-reminder`
     - Enable SSH (optional but useful for remote access)
     - Set username and password
     - Configure WiFi if not using Ethernet
   - Click "Write" and wait for it to complete

3. **Boot Your Raspberry Pi**
   - Insert the microSD card into your Raspberry Pi
   - Connect keyboard, mouse, and monitor
   - Connect power supply
   - Wait for it to boot (first boot takes 2-3 minutes)

4. **Complete Initial Setup**
   - Follow the on-screen setup wizard
   - Set country, language, and timezone
   - Update software when prompted (this takes 10-20 minutes)
   - Reboot when done

---

## Part 2: Install Required Software

### Step 2: Update Your System

1. **Open Terminal**
   - Click the terminal icon in the top menu bar
   - Or: Menu → Accessories → Terminal

2. **Update package lists and upgrade**
   ```bash
   sudo apt update
   sudo apt upgrade -y
   ```
   - This may take 10-30 minutes depending on how many updates are available
   - Press Enter if asked to confirm

3. **Reboot if kernel was updated**
   ```bash
   sudo reboot
   ```

---

### Step 3: Install Python and Dependencies

Raspberry Pi OS comes with Python, but let's make sure we have everything we need.

1. **Open Terminal again**

2. **Install Python and required system packages**
   ```bash
   sudo apt install -y python3 python3-pip python3-venv chromium-chromedriver
   ```

3. **Verify installations**
   ```bash
   python3 --version
   chromium-browser --version
   ```
   - You should see version numbers for both

---

### Step 4: Transfer Project Files to Raspberry Pi

You have several options:

**Option A: Using USB Drive**
1. Copy the `whatsapp_scheduler` folder to a USB drive on your computer
2. Insert USB drive into Raspberry Pi
3. Open File Manager
4. Copy folder from USB to `/home/pi/` (or your home directory)

**Option B: Using SCP (if SSH is enabled)**
On your Mac/Linux computer:
```bash
scp -r /Users/robertocallaghan/Documents/claude/whatsapp_scheduler pi@raspberrypi.local:/home/pi/
```

**Option C: Clone from Git (if you have it in a repository)**
```bash
cd ~
git clone <your-repository-url>
```

**Option D: Create files manually**
1. Create the directory:
   ```bash
   mkdir -p ~/whatsapp_scheduler
   cd ~/whatsapp_scheduler
   ```

2. Create each file using nano editor (I'll provide the commands below)

For this guide, we'll assume the folder is at: `/home/pi/whatsapp_scheduler`

---

## Part 3: Modify the Script for Raspberry Pi

### Step 5: Update the WhatsApp Reminder Script for Chromium

Raspberry Pi uses Chromium instead of Chrome. We need to update the script.

1. **Navigate to your project folder**
   ```bash
   cd ~/whatsapp_scheduler
   ```

2. **Edit the main script**
   ```bash
   nano whatsapp_reminder.py
   ```

3. **Find the `setup_driver` method** (around line 157)

4. **Replace the entire `setup_driver` method** with this Raspberry Pi version:

   **OLD CODE** (around lines 157-212):
   ```python
   def setup_driver(self):
       """Initialize Chrome WebDriver with appropriate options"""
       logger.info("Setting up Chrome WebDriver...")
       # ... rest of the old code
   ```

   **NEW CODE for Raspberry Pi:**
   ```python
   def setup_driver(self):
       """Initialize Chrome WebDriver with appropriate options"""
       logger.info("Setting up Chromium WebDriver for Raspberry Pi...")

       chrome_options = Options()

       # Ensure profile directory exists
       Path(Config.CHROME_PROFILE_PATH).mkdir(parents=True, exist_ok=True)

       # Use persistent profile to stay logged in
       chrome_options.add_argument(f"user-data-dir={Config.CHROME_PROFILE_PATH}")

       # Raspberry Pi specific options
       chrome_options.add_argument("--disable-gpu")
       chrome_options.add_argument("--no-sandbox")
       chrome_options.add_argument("--disable-dev-shm-usage")
       chrome_options.add_argument("--disable-blink-features=AutomationControlled")
       chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
       chrome_options.add_experimental_option('useAutomationExtension', False)

       # Set window size for consistency
       chrome_options.add_argument("--window-size=1280,800")

       # Reduce memory usage on Raspberry Pi
       chrome_options.add_argument("--disable-extensions")
       chrome_options.add_argument("--disable-plugins")

       # Optional: Run headless after initial setup (saves resources)
       # chrome_options.add_argument("--headless=new")

       try:
           # Use system chromedriver (installed via apt)
           service = Service('/usr/bin/chromedriver')

           # Use system chromium browser
           chrome_options.binary_location = '/usr/bin/chromium-browser'

           self.driver = webdriver.Chrome(service=service, options=chrome_options)
           self.wait = WebDriverWait(self.driver, Config.ELEMENT_WAIT_TIMEOUT)
           logger.info("Chromium WebDriver initialized successfully")
           return True
       except Exception as e:
           logger.error(f"Failed to initialize Chromium WebDriver: {e}")
           return False
   ```

5. **Save and exit**
   - Press `Ctrl + O` (WriteOut) to save
   - Press `Enter` to confirm
   - Press `Ctrl + X` to exit

---

### Step 6: Update Requirements for Raspberry Pi

The `webdriver-manager` package isn't needed on Raspberry Pi since we use the system chromedriver.

1. **Edit requirements.txt**
   ```bash
   nano requirements.txt
   ```

2. **Remove or comment out the webdriver-manager line**

   **OLD:**
   ```
   selenium==4.15.2
   webdriver-manager==4.0.1
   python-dotenv==1.0.0
   schedule==1.2.0
   ```

   **NEW:**
   ```
   selenium==4.15.2
   python-dotenv==1.0.0
   schedule==1.2.0
   ```

3. **Save and exit** (Ctrl + O, Enter, Ctrl + X)

---

## Part 4: Install and Test

### Step 7: Set Up Virtual Environment

1. **Make sure you're in the project directory**
   ```bash
   cd ~/whatsapp_scheduler
   ```

2. **Create virtual environment**
   ```bash
   python3 -m venv venv
   ```

3. **Activate virtual environment**
   ```bash
   source venv/bin/activate
   ```
   - You should see `(venv)` at the start of your command line

4. **Install Python packages**
   ```bash
   pip install -r requirements.txt
   ```

---

### Step 8: Configure Your Settings

1. **Edit the .env file**
   ```bash
   nano .env
   ```

2. **Update with your settings**
   ```env
   # Your message content (use \n for newlines)
   MESSAGE=🔔 Weekly Reminder\n\nThis is your Monday morning reminder!\n\nHave a great week!

   # Recipients (separate multiple with semicolons)
   # Use exact names as they appear in WhatsApp
   RECIPIENTS=John Smith;Project Team;Family Group

   # Chrome profile directory (stores login session)
   CHROME_PROFILE_PATH=./chrome_profile
   ```

3. **Save and exit** (Ctrl + O, Enter, Ctrl + X)

---

### Step 9: First Test Run

1. **Make sure you're still in the virtual environment**
   ```bash
   source venv/bin/activate
   ```

2. **Edit test_reminder.py with a test contact**
   ```bash
   nano test_reminder.py
   ```

   Change the line:
   ```python
   os.environ['RECIPIENTS'] = 'Your Real Contact Name'
   ```

3. **Run the test**
   ```bash
   python test_reminder.py
   ```

4. **What happens:**
   - Chromium will open on your Raspberry Pi screen
   - WhatsApp Web will load
   - **First time:** You'll see a QR code - scan it with your phone
   - The message will be sent
   - Browser closes
   - You should see "Test successful!"

---

## Part 5: Set Up Automatic Scheduling

### Step 10: Create Shell Script

1. **Create a run script**
   ```bash
   nano ~/whatsapp_scheduler/run_reminder.sh
   ```

2. **Add this content:**
   ```bash
   #!/bin/bash

   # Navigate to project directory
   cd /home/pi/whatsapp_scheduler

   # Activate virtual environment
   source venv/bin/activate

   # Run the reminder script
   python3 whatsapp_reminder.py

   # Exit code handling
   exit $?
   ```

3. **Save and exit** (Ctrl + O, Enter, Ctrl + X)

4. **Make it executable**
   ```bash
   chmod +x ~/whatsapp_scheduler/run_reminder.sh
   ```

---

### Step 11: Set Up Systemd Service (Recommended Method)

Systemd is the modern way to schedule tasks on Raspberry Pi.

1. **Create service file**
   ```bash
   sudo nano /etc/systemd/system/whatsapp-reminder.service
   ```

2. **Add this content** (replace `pi` with your username if different):
   ```ini
   [Unit]
   Description=WhatsApp Weekly Reminder
   After=network-online.target
   Wants=network-online.target

   [Service]
   Type=oneshot
   User=pi
   WorkingDirectory=/home/pi/whatsapp_scheduler
   Environment="DISPLAY=:0"
   Environment="XAUTHORITY=/home/pi/.Xauthority"
   ExecStart=/home/pi/whatsapp_scheduler/run_reminder.sh
   StandardOutput=append:/home/pi/whatsapp_scheduler/systemd.log
   StandardError=append:/home/pi/whatsapp_scheduler/systemd-error.log

   [Install]
   WantedBy=multi-user.target
   ```

3. **Save and exit** (Ctrl + O, Enter, Ctrl + X)

4. **Create timer file**
   ```bash
   sudo nano /etc/systemd/system/whatsapp-reminder.timer
   ```

5. **Add this content:**
   ```ini
   [Unit]
   Description=Run WhatsApp reminder every Monday at 9 AM
   Requires=whatsapp-reminder.service

   [Timer]
   OnCalendar=Mon *-*-* 09:00:00
   Persistent=true

   [Install]
   WantedBy=timers.target
   ```

6. **Save and exit** (Ctrl + O, Enter, Ctrl + X)

7. **Reload systemd and enable the timer**
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable whatsapp-reminder.timer
   sudo systemctl start whatsapp-reminder.timer
   ```

8. **Check timer status**
   ```bash
   sudo systemctl status whatsapp-reminder.timer
   ```
   - You should see "active (waiting)"
   - It will show when it will run next

---

### Step 12: Test the Service

1. **Run the service manually**
   ```bash
   sudo systemctl start whatsapp-reminder.service
   ```

2. **Check if it worked**
   ```bash
   sudo systemctl status whatsapp-reminder.service
   ```

3. **Check the logs**
   ```bash
   cat ~/whatsapp_scheduler/systemd.log
   ```

4. **Verify on your phone** that the message was sent

---

## Part 6: Alternative - Using Cron (Simpler but Less Reliable)

If you prefer cron over systemd:

1. **Edit crontab**
   ```bash
   crontab -e
   ```
   - Choose nano as editor if asked (usually option 1)

2. **Add this line at the end:**
   ```
   0 9 * * 1 DISPLAY=:0 /home/pi/whatsapp_scheduler/run_reminder.sh >> /home/pi/whatsapp_scheduler/cron.log 2>&1
   ```
   - This runs every Monday at 9:00 AM

3. **Save and exit** (Ctrl + O, Enter, Ctrl + X)

---

## Part 7: Running Headless (Save Resources)

Once you've confirmed everything works, you can run Chromium in headless mode to save memory.

1. **Edit whatsapp_reminder.py**
   ```bash
   nano ~/whatsapp_scheduler/whatsapp_reminder.py
   ```

2. **Find this line** (around line 177):
   ```python
   # Optional: Run headless after initial setup (saves resources)
   # chrome_options.add_argument("--headless=new")
   ```

3. **Uncomment it** (remove the #):
   ```python
   # Optional: Run headless after initial setup (saves resources)
   chrome_options.add_argument("--headless=new")
   ```

4. **Save and exit**

**Note:** In headless mode, you won't see the browser window. This is fine after initial setup, but you'll need to disable headless if you ever need to scan the QR code again.

---

## Monitoring and Maintenance

### Check Service Status
```bash
sudo systemctl status whatsapp-reminder.timer
sudo systemctl status whatsapp-reminder.service
```

### View Logs
```bash
# Service logs
cat ~/whatsapp_scheduler/systemd.log

# Error logs
cat ~/whatsapp_scheduler/systemd-error.log

# Application logs
cat ~/whatsapp_scheduler/whatsapp_reminder.log
```

### Check Delivery Status
```bash
cd ~/whatsapp_scheduler
source venv/bin/activate
python monitor.py
```

### Manual Test Run
```bash
cd ~/whatsapp_scheduler
source venv/bin/activate
python test_reminder.py
```

---

## Troubleshooting

### Problem: "Failed to initialize Chromium WebDriver"

**Fix:**
```bash
sudo apt install chromium-browser chromium-chromedriver
```

Verify installation:
```bash
which chromium-browser
which chromedriver
```

---

### Problem: QR Code Timeout

**Fix:**
1. Make sure you're not running in headless mode during first setup
2. Increase timeout in whatsapp_reminder.py:
   ```python
   QR_SCAN_TIMEOUT = 120  # Change from 60 to 120 seconds
   ```

---

### Problem: Browser doesn't open when scheduled

**Fix:**
1. Check the DISPLAY environment variable in service file
2. Make sure X server is running:
   ```bash
   echo $DISPLAY
   ```
3. If Raspberry Pi is headless (no monitor), you'll need to run in headless mode

---

### Problem: Out of Memory Errors

**Fix:**
1. Increase swap size:
   ```bash
   sudo nano /etc/dphys-swapfile
   ```
   Change `CONF_SWAPSIZE=100` to `CONF_SWAPSIZE=1024`
   ```bash
   sudo systemctl restart dphys-swapfile
   ```

2. Run in headless mode (see Part 7)

3. Close other applications

---

### Problem: WhatsApp Web Session Expires

**Fix:**
1. Make sure `chrome_profile` directory isn't being deleted
2. Check permissions:
   ```bash
   ls -la ~/whatsapp_scheduler/chrome_profile
   ```
3. If needed, fix permissions:
   ```bash
   chmod -R 755 ~/whatsapp_scheduler/chrome_profile
   ```

---

## Remote Access to Raspberry Pi

### Enable SSH (if not already enabled)
```bash
sudo raspi-config
```
- Select "Interface Options"
- Select "SSH"
- Select "Yes"

### Access from your computer
```bash
ssh pi@raspberrypi.local
```
Or use the IP address:
```bash
ssh pi@192.168.1.XXX
```

### Use VNC for graphical access
```bash
sudo raspi-config
```
- Select "Interface Options"
- Select "VNC"
- Select "Yes"

Download VNC Viewer on your computer from: https://www.realvnc.com/download/viewer/

---

## Power Management

### Keep Raspberry Pi Running 24/7

1. **Disable screen blanking** (if using a monitor):
   ```bash
   sudo nano /etc/lightdm/lightdm.conf
   ```
   Add under `[Seat:*]`:
   ```
   xserver-command=X -s 0 -dpms
   ```

2. **Prevent sleep:**
   ```bash
   sudo nano /etc/xdg/lxsession/LXDE-pi/autostart
   ```
   Add:
   ```
   @xset s noblank
   @xset s off
   @xset -dpms
   ```

3. **Reboot:**
   ```bash
   sudo reboot
   ```

---

## Complete Setup Summary

### Key Differences from Mac/Windows:

1. **Browser:** Uses Chromium instead of Chrome
2. **Driver:** Uses system chromedriver (`/usr/bin/chromedriver`) instead of webdriver-manager
3. **Scheduling:** Uses systemd timer instead of Task Scheduler/launchd
4. **Always-on:** Raspberry Pi can run 24/7 reliably
5. **Power consumption:** Very low (~5W)

### Files Created on Raspberry Pi:

```
/home/pi/whatsapp_scheduler/
├── venv/                               # Virtual environment
├── chrome_profile/                     # WhatsApp session data
├── whatsapp_reminder.py                # Main script (modified for Chromium)
├── test_reminder.py                    # Test script
├── monitor.py                          # Status monitor
├── .env                                # Your configuration
├── requirements.txt                    # Python dependencies (modified)
├── run_reminder.sh                     # Shell script to run program
├── whatsapp_reminder.log              # Application log
├── systemd.log                        # Systemd output log
└── systemd-error.log                  # Systemd error log

/etc/systemd/system/
├── whatsapp-reminder.service          # Service definition
└── whatsapp-reminder.timer            # Timer schedule
```

---

## Quick Command Reference

**Navigate to project:**
```bash
cd ~/whatsapp_scheduler
```

**Activate virtual environment:**
```bash
source venv/bin/activate
```

**Run test:**
```bash
python test_reminder.py
```

**Run main program:**
```bash
python whatsapp_reminder.py
```

**Check status:**
```bash
python monitor.py
```

**View timer status:**
```bash
sudo systemctl status whatsapp-reminder.timer
```

**View service status:**
```bash
sudo systemctl status whatsapp-reminder.service
```

**View logs:**
```bash
tail -f ~/whatsapp_scheduler/whatsapp_reminder.log
```

**Manually trigger service:**
```bash
sudo systemctl start whatsapp-reminder.service
```

**Restart timer:**
```bash
sudo systemctl restart whatsapp-reminder.timer
```

**Disable automatic runs:**
```bash
sudo systemctl stop whatsapp-reminder.timer
sudo systemctl disable whatsapp-reminder.timer
```

**Enable automatic runs:**
```bash
sudo systemctl enable whatsapp-reminder.timer
sudo systemctl start whatsapp-reminder.timer
```

---

## Advantages of Raspberry Pi Setup

✅ **Always Available:** Runs 24/7 without interruption
✅ **Low Power:** Costs about $2-5 per year in electricity
✅ **Reliable:** Linux-based, very stable
✅ **Dedicated:** Won't interfere with other computer work
✅ **Silent:** No noise or heat
✅ **Headless Capable:** Can run without monitor after setup
✅ **Remote Management:** Access via SSH from anywhere on your network

---

**Your Raspberry Pi is now set up to send WhatsApp reminders every Monday at 9:00 AM automatically!**