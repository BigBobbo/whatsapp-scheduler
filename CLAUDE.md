# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a WhatsApp automated reminder system that sends scheduled messages every Monday at 9:00 AM using Selenium WebDriver to automate WhatsApp Web. The system is designed to be free and runs locally on the user's machine.

## Core Components

### Main Script Architecture
The system consists of three main classes:
- `Config`: Manages environment variables and settings loaded from `.env`
- `DeliveryTracker`: Handles message delivery state persistence and retry logic
- `WhatsAppReminder`: Core automation class that controls Chrome/Selenium and WhatsApp Web interactions

### Key Files Structure
- `whatsapp_reminder.py` - Main automation script with Selenium WebDriver logic
- `test_reminder.py` - Testing script for validating functionality
- `monitor.py` - Monitoring script to check delivery status
- `.env` - Configuration file containing message content and recipient list
- `delivery_state.json` - Persistent state tracking for message deliveries and retries
- `requirements.txt` - Python dependencies (selenium, webdriver-manager, python-dotenv, schedule)

## Development Commands

### Environment Setup
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # macOS/Linux
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### Running the Application
```bash
# Run main reminder script
python whatsapp_reminder.py

# Test with single recipient
python test_reminder.py

# Check delivery status
python monitor.py
```

### Testing & Debugging
```bash
# View logs
tail -f whatsapp_reminder.log

# Check delivery state
cat delivery_state.json | python -m json.tool

# Test scheduler immediately (macOS)
launchctl start com.whatsapp.reminder

# Test scheduler immediately (Linux)
sudo systemctl start whatsapp-reminder.service
```

## Critical Implementation Details

### WhatsApp Web Automation Strategy
- Uses persistent Chrome profile (`chrome_profile/`) to maintain WhatsApp Web login session
- Implements multiple CSS selector fallbacks for robustness against WhatsApp Web UI changes
- QR code scanning required only on first run, session persists afterward

### Delivery Tracking System
- `DeliveryTracker` class maintains state in `delivery_state.json`
- Tracks successful deliveries, failures, and retry queue
- Prevents duplicate messages within the same week
- Automatically resets weekly cycle for Monday reminders

### Error Handling & Recovery
- Max 3 retry attempts per recipient with exponential backoff
- Multiple selector strategies for finding WhatsApp Web elements
- Comprehensive logging to `whatsapp_reminder.log` for debugging
- Exit codes: 0 (success), 1 (failure), 2 (interrupted)

### Scheduler Configuration
The system uses OS-native schedulers:
- **Windows**: Task Scheduler via `run_reminder.bat`
- **macOS**: launchd via `com.whatsapp.reminder.plist`
- **Linux**: systemd timer via `whatsapp-reminder.service` and `.timer`

## Security Considerations

### Sensitive Data
- `.env` file contains recipient names and message content
- `chrome_profile/` directory contains WhatsApp Web session cookies
- `delivery_state.json` contains delivery history with recipient information
- These files should never be committed to version control

### WhatsApp Terms of Service
This automation potentially violates WhatsApp's Terms of Service and could result in account suspension. The system is designed for personal use with known contacts only.

## Common Modifications

### Changing Recipients or Message
Edit `.env` file:
```env
RECIPIENTS=Contact Name;Group Name;Another Contact
MESSAGE=Your message here\n\nWith line breaks
```

### Adjusting Timeouts
Modify constants in `Config` class in `whatsapp_reminder.py`:
- `QR_SCAN_TIMEOUT`: Time allowed for QR code scanning
- `ELEMENT_WAIT_TIMEOUT`: Max wait time for page elements
- `MESSAGE_SEND_DELAY`: Delay after sending each message

### Adding Headless Mode
Uncomment line in `setup_driver()` method:
```python
chrome_options.add_argument("--headless=new")
```
Note: QR code scanning won't work in headless mode

### Changing Schedule
Modify scheduler configuration files:
- Windows: Edit trigger in `setup_task.ps1`
- macOS: Edit `StartCalendarInterval` in `.plist` file
- Linux: Edit `OnCalendar` in `.timer` file