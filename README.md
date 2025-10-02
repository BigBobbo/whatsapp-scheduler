# WhatsApp Automated Reminder System

An automated WhatsApp reminder system that sends scheduled messages every Monday at 9:00 AM using Selenium WebDriver to automate WhatsApp Web.

## Features

- 🔄 Automated weekly reminders every Monday at 9 AM
- 👥 Support for multiple recipients (individuals and groups)
- 🔁 Automatic retry logic for failed deliveries
- 📊 Delivery tracking and monitoring
- 🔐 Persistent WhatsApp Web session (scan QR code only once)
- 📝 Comprehensive logging for debugging
- 💻 Cross-platform support (Windows, macOS, Linux)

## Prerequisites

- Python 3.8 or higher
- Google Chrome browser (latest version)
- Active WhatsApp account
- Computer that will be powered on at scheduled time

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/whatsapp-scheduler.git
cd whatsapp-scheduler
```

### 2. Set Up Python Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # macOS/Linux
# OR
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Recipients and Message

Create a `.env` file in the project root:

```env
# Your reminder message (use \n for line breaks)
MESSAGE=🔔 Weekly Reminder\n\nThis is your Monday morning reminder!\n\nHave a great week!

# Recipients (separate multiple with semicolons)
# Use exact names as they appear in WhatsApp
RECIPIENTS=Contact Name;Group Name;Another Contact

# Chrome profile directory (stores WhatsApp session)
CHROME_PROFILE_PATH=./chrome_profile
```

### 4. Test the System

```bash
# Run a test with single recipient
python test_reminder.py

# Or run the main script
python whatsapp_reminder.py
```

On first run, you'll need to scan the QR code to link WhatsApp Web. The session will persist for future runs.

### 5. Set Up Automatic Scheduling

#### macOS (launchd)
```bash
# Copy the plist file and edit with your username
cp com.whatsapp.reminder.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.whatsapp.reminder.plist
```

#### Windows (Task Scheduler)
Run PowerShell as Administrator:
```powershell
.\setup_task.ps1
```

#### Linux (systemd)
```bash
sudo cp whatsapp-reminder.service /etc/systemd/system/
sudo cp whatsapp-reminder.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable whatsapp-reminder.timer
sudo systemctl start whatsapp-reminder.timer
```

## Project Structure

```
whatsapp-scheduler/
├── whatsapp_reminder.py     # Main automation script
├── test_reminder.py         # Testing script
├── monitor.py              # Delivery monitoring script
├── requirements.txt        # Python dependencies
├── .env                   # Configuration (create this)
├── .gitignore            # Git ignore rules
├── README.md             # This file
├── CLAUDE.md             # Development guidance
└── whatsapp_master_plan.md # Detailed implementation guide
```

## Monitoring

Check delivery status anytime:

```bash
python monitor.py
```

View logs:

```bash
tail -f whatsapp_reminder.log
```

## Important Notes

### ⚠️ Legal Disclaimer
This automation may violate WhatsApp's Terms of Service. Use at your own risk. WhatsApp may temporarily or permanently ban accounts that use automation.

### 🔒 Security
- Never commit `.env` file to version control
- Keep `chrome_profile/` directory secure (contains session data)
- Don't share `delivery_state.json` (contains recipient information)

### 💡 Reliability
- Computer must be powered on at scheduled time
- Requires stable internet connection
- Not suitable for mission-critical reminders
- Consider WhatsApp Business API for production use

## Troubleshooting

### QR Code Appears Every Time
- Ensure `chrome_profile/` directory has proper write permissions
- Try using absolute path for `CHROME_PROFILE_PATH` in `.env`

### Contact Not Found
- Verify exact spelling and capitalization of contact names
- Check for special characters in names
- Ensure contact/group exists in your WhatsApp

### Messages Not Sending
- Check internet connection
- Verify WhatsApp Web is not logged out on phone
- Review `whatsapp_reminder.log` for specific errors
- Try increasing timeouts in `Config` class

### Script Doesn't Run on Schedule
- Verify computer is awake at scheduled time
- Check system scheduler logs
- Test with immediate schedule first
- Ensure Python path is correct in scheduler scripts

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is provided as-is for educational purposes. Use at your own risk.

## Support

For detailed setup instructions and advanced configuration, see [whatsapp_master_plan.md](whatsapp_master_plan.md).

For issues or questions, please open an issue on GitHub.