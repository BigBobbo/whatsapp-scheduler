#!/usr/bin/env python3
"""Monitor the status of WhatsApp reminder deliveries"""

import json
from datetime import datetime
from pathlib import Path

def check_status():
    """Check the current delivery status"""
    state_file = Path('delivery_state.json')

    if not state_file.exists():
        print("No delivery history found")
        return

    with open(state_file, 'r') as f:
        state = json.load(f)

    print("="*60)
    print("WhatsApp Reminder Delivery Status")
    print("="*60)

    if state.get('last_run'):
        print(f"Last run: {state['last_run']}")

    if state.get('successful_deliveries'):
        print(f"\nSuccessful deliveries: {len(state['successful_deliveries'])}")
        for delivery in state['successful_deliveries'][-5:]:  # Show last 5
            print(f"  - {delivery['recipient']} at {delivery['timestamp']}")

    if state.get('retry_queue'):
        print(f"\nPending retries: {len(state['retry_queue'])}")
        for item in state['retry_queue']:
            print(f"  - {item['recipient']} (attempts: {item.get('retry_count', 0)})")

    if state.get('failed_deliveries'):
        print(f"\nFailed deliveries: {len(state['failed_deliveries'])}")
        for failure in state['failed_deliveries'][-5:]:  # Show last 5
            print(f"  - {failure['recipient']}: {failure.get('error', 'Unknown error')}")

if __name__ == "__main__":
    check_status()