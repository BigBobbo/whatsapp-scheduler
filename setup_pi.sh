#!/bin/bash
#
# Automated Setup Script for WhatsApp Reminder on Raspberry Pi
# This script installs all dependencies and configures the service
#

set -e  # Exit on any error

echo "============================================================"
echo "WhatsApp Reminder - Raspberry Pi Setup Script"
echo "============================================================"
echo ""

# Check if running on Raspberry Pi
if [ ! -f /proc/device-tree/model ] || ! grep -q "Raspberry Pi" /proc/device-tree/model; then
    echo "⚠️  Warning: This doesn't appear to be a Raspberry Pi"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "Project directory: $SCRIPT_DIR"
echo ""

# Step 1: Update system
echo "Step 1: Updating system packages..."
sudo apt update
echo "✓ Package lists updated"
echo ""

# Step 2: Install dependencies
echo "Step 2: Installing required packages..."
sudo apt install -y python3 python3-pip python3-venv chromium-browser chromium-chromedriver
echo "✓ Dependencies installed"
echo ""

# Step 3: Verify installations
echo "Step 3: Verifying installations..."
python3 --version
chromium-browser --version
chromedriver --version
echo "✓ Installations verified"
echo ""

# Step 4: Create virtual environment
echo "Step 4: Creating Python virtual environment..."
if [ -d "venv" ]; then
    echo "Virtual environment already exists, skipping..."
else
    python3 -m venv venv
    echo "✓ Virtual environment created"
fi
echo ""

# Step 5: Install Python packages
echo "Step 5: Installing Python packages..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Python packages installed"
echo ""

# Step 6: Check if .env exists
echo "Step 6: Checking configuration..."
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found. Creating template..."
    cat > .env << 'EOF'
# WhatsApp Reminder Configuration

# Your message content (use \n for newlines)
MESSAGE=🔔 Weekly Reminder\n\nThis is your Monday morning reminder!\n\nHave a great week!

# Recipients (separate multiple with semicolons)
# Use exact names as they appear in WhatsApp
RECIPIENTS=Contact Name;Group Name;Another Contact

# Chrome profile directory (stores login session)
CHROME_PROFILE_PATH=./chrome_profile
EOF
    echo "✓ Template .env file created"
    echo ""
    echo "⚠️  IMPORTANT: You must edit .env with your actual recipients and message!"
    echo "   Run: nano .env"
else
    echo "✓ .env file exists"
fi
echo ""

# Step 7: Make scripts executable
echo "Step 7: Making scripts executable..."
chmod +x whatsapp_reminder.py
chmod +x whatsapp_reminder_pi.py
chmod +x test_reminder.py
chmod +x monitor.py
chmod +x run_reminder.sh
echo "✓ Scripts are now executable"
echo ""

# Step 8: Setup systemd service (optional)
echo "Step 8: Would you like to set up automatic scheduling?"
echo "This will run the reminder every Monday at 9:00 AM"
read -p "Setup systemd timer? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Setting up systemd service..."

    # Update service file with current user and path
    CURRENT_USER=$(whoami)
    sed "s|User=pi|User=$CURRENT_USER|g" whatsapp-reminder.service > /tmp/whatsapp-reminder.service.tmp
    sed "s|/home/pi/whatsapp_scheduler|$SCRIPT_DIR|g" /tmp/whatsapp-reminder.service.tmp > /tmp/whatsapp-reminder.service

    # Copy service files
    sudo cp /tmp/whatsapp-reminder.service /etc/systemd/system/
    sudo cp whatsapp-reminder.timer /etc/systemd/system/

    # Reload systemd
    sudo systemctl daemon-reload

    # Enable and start timer
    sudo systemctl enable whatsapp-reminder.timer
    sudo systemctl start whatsapp-reminder.timer

    echo "✓ Systemd timer configured and started"
    echo ""
    echo "Check timer status with: sudo systemctl status whatsapp-reminder.timer"
else
    echo "Skipping systemd setup"
fi
echo ""

# Step 9: Final instructions
echo "============================================================"
echo "Setup Complete! 🎉"
echo "============================================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Edit your configuration:"
echo "   nano .env"
echo ""
echo "2. Update recipients and message in .env file"
echo ""
echo "3. Run a test:"
echo "   source venv/bin/activate"
echo "   python test_reminder.py"
echo ""
echo "4. On first run, you'll need to scan QR code with your phone"
echo ""
echo "5. After scanning once, the login will persist"
echo ""
echo "6. Check status anytime with:"
echo "   source venv/bin/activate"
echo "   python monitor.py"
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "7. The reminder will run automatically every Monday at 9:00 AM"
    echo ""
    echo "Manage the service:"
    echo "   sudo systemctl status whatsapp-reminder.timer   # Check status"
    echo "   sudo systemctl stop whatsapp-reminder.timer     # Stop automatic runs"
    echo "   sudo systemctl start whatsapp-reminder.timer    # Start automatic runs"
    echo "   sudo systemctl start whatsapp-reminder.service  # Run immediately"
fi
echo ""
echo "For detailed help, see: RASPBERRY_PI_SETUP_GUIDE.md"
echo "============================================================"