#!/usr/bin/env python3
"""Test script for WhatsApp reminder functionality"""

import os
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Test with a single recipient first
os.environ['RECIPIENTS'] = 'PUT EXACTLY THE NAME YOU SEE IN WHATSAPP FOR ROB HERE'
os.environ['MESSAGE'] = 'This is a test message from the automated reminder system.'

# Run the main script
import whatsapp_reminder
result = whatsapp_reminder.main()

if result == 0:
    print("Test successful!")
else:
    print(f"Test failed with code: {result}")