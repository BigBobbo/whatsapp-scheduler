#!/bin/bash
#
# WhatsApp Reminder Runner Script
# This script activates the virtual environment and runs the reminder
#

# Navigate to project directory
cd "$(dirname "$0")"

# Activate virtual environment
source venv/bin/activate

# Run the reminder script
python3 whatsapp_reminder.py

# Exit with the status code from the Python script
exit $?