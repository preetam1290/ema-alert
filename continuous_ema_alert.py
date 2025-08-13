"""
Continuous EMA Alert System
Runs the EMA alert system on a scheduled interval during market hours.
"""

import schedule
import time
import logging
from datetime import datetime
import pytz
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
exec(open('ema alert.py').read())

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('continuous_ema_alerts.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def is_market_hours():
    """Check if current time is during market hours (Indian market: 9:15 AM - 3:30 PM IST)"""
    ist = pytz.timezone("Asia/Kolkata")
    now = datetime.now(ist)
    
    # Market is open Monday to Friday, 9:15 AM to 3:30 PM IST
    if now.weekday() >= 5:  # Saturday (5) or Sunday (6)
        return False
    
    market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)
    
    return market_open <= now <= market_close

def run_scan():
    """Run the EMA alert scan"""
    try:
        if not is_market_hours():
            logger.info("Outside market hours - skipping scan")
            return
        
        logger.info("Starting scheduled market scan...")
        
        # Initialize system
        config = Config()
        alert_system = EMAAlertSystem(config)
        
        # Run market scan
        results = alert_system.scan_markets()
        
        # Send scan summary only if there are signals or errors
        if results['signals'] > 0 or results['errors'] > 0:
            alert_system.notifier.send_scan_summary(results)
        
        logger.info(f"Scheduled scan completed: {results}")
        
    except Exception as e:
        logger.error(f"Error in scheduled scan: {e}")

def main():
    """Main continuous monitoring function"""
    logger.info("Starting Continuous EMA Alert System...")
    
    # Send initial startup notification
    try:
        config = Config()
        alert_system = EMAAlertSystem(config)
        alert_system.notifier.send_startup_alert()
        logger.info("Startup notification sent")
    except Exception as e:
        logger.error(f"Failed to send startup notification: {e}")
    
    # Schedule scans every 15 minutes during market hours
    schedule.every(15).minutes.do(run_scan)
    
    logger.info("Scheduler started - monitoring every 15 minutes during market hours")
    logger.info("Press Ctrl+C to stop")
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        logger.info("Continuous monitoring stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error in continuous monitoring: {e}")

if __name__ == "__main__":
    main()
