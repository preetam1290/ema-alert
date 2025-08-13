"""
Railway Deployment Main Entry Point for EMA Alert System
Optimized for cloud deployment with environment variables and continuous monitoring.
"""

import os
import schedule
import time
import logging
from datetime import datetime
import pytz
from ema_alert_system import EMAAlertSystem, Config

# Configure logging for Railway
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]  # Railway captures stdout
)

# Set UTF-8 encoding for Windows compatibility
import sys
if sys.platform.startswith('win'):
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer)
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer)
logger = logging.getLogger(__name__)

class RailwayConfig(Config):
    """Configuration optimized for Railway deployment with environment variables."""
    
    def __init__(self):
        # Use environment variables for sensitive data
        self.TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN', "8459911523:AAHXBnaNywpvSNU59MhD6G0RqJn993VKhUU")
        self.CHAT_ID = os.getenv('CHAT_ID', "6080078099")
        
        # Market symbols (can be customized via environment variables)
        self.INDIAN_STOCKS = self._get_list_from_env('INDIAN_STOCKS', [
            "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK",
            "SBIN", "HINDUNILVR", "ITC", "BHARTIARTL", "ASIANPAINT"
        ])
        
        self.CRYPTO_PAIRS = self._get_list_from_env('CRYPTO_PAIRS', [
            "BTC/USDT", "ETH/USDT", "BNB/USDT", "XRP/USDT", "ADA/USDT",
            "DOGE/USDT", "SOL/USDT", "TRX/USDT", "MATIC/USDT", "DOT/USDT"
        ])
        
        self.COMMODITIES = self._get_list_from_env('COMMODITIES', ["GC=F"])
        
        # EMA parameters
        self.EMA_FAST = int(os.getenv('EMA_FAST', 50))
        self.EMA_SLOW = int(os.getenv('EMA_SLOW', 200))
        
        # Chart settings
        self.CHART_PERIODS = int(os.getenv('CHART_PERIODS', 100))
        self.CHART_DPI = int(os.getenv('CHART_DPI', 100))
        
        # Scan frequency (minutes)
        self.SCAN_FREQUENCY = int(os.getenv('SCAN_FREQUENCY', 15))
    
    def _get_list_from_env(self, key: str, default_list: list) -> list:
        """Get list from environment variable, fallback to default."""
        env_value = os.getenv(key)
        if env_value:
            return [item.strip() for item in env_value.split(',')]
        return default_list

def is_market_hours():
    """Check if current time is during market hours."""
    ist = pytz.timezone("Asia/Kolkata")
    now = datetime.now(ist)
    
    # Skip weekends
    if now.weekday() >= 5:
        return False
    
    # Indian market hours: 9:15 AM - 3:30 PM IST
    market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)
    
    return market_open <= now <= market_close

def is_crypto_hours():
    """Crypto markets are 24/7, but let's avoid excessive scanning during low volume hours."""
    ist = pytz.timezone("Asia/Kolkata")
    now = datetime.now(ist)
    
    # Avoid 2 AM - 6 AM IST (low volume period)
    if 2 <= now.hour < 6:
        return False
    
    return True

def run_stock_scan():
    """Run scan for stocks and commodities during market hours."""
    if not is_market_hours():
        logger.info("Outside stock market hours - skipping stock scan")
        return
    
    try:
        logger.info("Starting scheduled stock market scan...")
        config = RailwayConfig()
        alert_system = EMAAlertSystem(config)
        
        # Scan only stocks and commodities
        results = {'processed': 0, 'errors': 0, 'signals': 0}
        
        # Scan Indian stocks
        for stock in config.INDIAN_STOCKS:
            try:
                signal_data = alert_system.analyze_symbol(stock, "Indian Stock", is_crypto=False)
                if signal_data:
                    df_15m = alert_system.data_provider.fetch_stock_data(stock, "15m")
                    if alert_system.process_signal(signal_data, df_15m):
                        results["signals"] += 1
                results["processed"] += 1
                time.sleep(1)  # Rate limiting
            except Exception as e:
                logger.error(f"Error processing stock {stock}: {e}")
                results["errors"] += 1
        
        # Scan commodities
        for commodity in config.COMMODITIES:
            try:
                signal_data = alert_system.analyze_symbol(commodity, "Commodity", is_crypto=False)
                if signal_data:
                    df_15m = alert_system.data_provider.fetch_stock_data(commodity, "15m")
                    if alert_system.process_signal(signal_data, df_15m):
                        results["signals"] += 1
                results["processed"] += 1
                time.sleep(1)
            except Exception as e:
                logger.error(f"Error processing commodity {commodity}: {e}")
                results["errors"] += 1
        
        logger.info(f"Stock scan completed: {results}")
        
        # Send summary only if there are signals or errors
        if results['signals'] > 0 or results['errors'] > 0:
            alert_system.notifier.send_scan_summary(results)
            
    except Exception as e:
        logger.error(f"Error in stock scan: {e}")

def run_crypto_scan():
    """Run scan for cryptocurrencies (24/7 with some restrictions)."""
    if not is_crypto_hours():
        logger.info("Low volume crypto hours - skipping crypto scan")
        return
    
    try:
        logger.info("Starting scheduled crypto scan...")
        config = RailwayConfig()
        alert_system = EMAAlertSystem(config)
        
        results = {'processed': 0, 'errors': 0, 'signals': 0}
        
        # Scan cryptocurrencies
        for crypto in config.CRYPTO_PAIRS:
            try:
                signal_data = alert_system.analyze_symbol(crypto, "Cryptocurrency", is_crypto=True)
                if signal_data:
                    df_15m = alert_system.data_provider.fetch_crypto_data(crypto, "15m")
                    if alert_system.process_signal(signal_data, df_15m):
                        results["signals"] += 1
                results["processed"] += 1
                time.sleep(1)  # Rate limiting
            except Exception as e:
                logger.error(f"Error processing crypto {crypto}: {e}")
                results["errors"] += 1
        
        logger.info(f"Crypto scan completed: {results}")
        
        # Send summary only if there are signals or errors
        if results['signals'] > 0 or results['errors'] > 0:
            alert_system.notifier.send_scan_summary(results)
            
    except Exception as e:
        logger.error(f"Error in crypto scan: {e}")

def send_daily_status():
    """Send daily status update."""
    try:
        config = RailwayConfig()
        alert_system = EMAAlertSystem(config)
        
        ist_time = datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S")
        message = (
            "🌅 **Daily Status Update**\n\n"
            f"📊 **Monitoring:** {len(config.INDIAN_STOCKS)} stocks, "
            f"{len(config.CRYPTO_PAIRS)} cryptos, {len(config.COMMODITIES)} commodities\n"
            f"⚙️ **EMA Settings:** {config.EMA_FAST}/{config.EMA_SLOW}\n"
            f"🕒 **Status Time:** {ist_time} IST\n\n"
            "✅ **System Status:** Online & Monitoring"
        )
        
        alert_system.notifier.send_message(message)
        logger.info("Daily status update sent")
        
    except Exception as e:
        logger.error(f"Error sending daily status: {e}")

def main():
    """Main function for Railway deployment."""
    logger.info("🚂 Starting EMA Alert System on Railway...")
    
    try:
        # Send startup notification
        config = RailwayConfig()
        alert_system = EMAAlertSystem(config)
        
        startup_message = (
            "🚂 **Railway Deployment Started**\n\n"
            f"📊 **Monitoring Markets:**\n"
            f"• Indian Stocks: {len(config.INDIAN_STOCKS)} symbols\n"
            f"• Cryptocurrencies: {len(config.CRYPTO_PAIRS)} pairs\n"
            f"• Commodities: {len(config.COMMODITIES)} symbols\n\n"
            f"⚙️ **Settings:**\n"
            f"• EMA Fast/Slow: {config.EMA_FAST}/{config.EMA_SLOW}\n"
            f"• Scan Frequency: {config.SCAN_FREQUENCY} minutes\n\n"
            "🌐 **Cloud Status:** Online & Ready!"
        )
        
        alert_system.notifier.send_message(startup_message)
        logger.info("Startup notification sent successfully")
        
        # Schedule tasks
        frequency = config.SCAN_FREQUENCY
        
        # Stock market scans during market hours
        schedule.every(frequency).minutes.do(run_stock_scan)
        
        # Crypto scans more frequently (but still respecting low-volume hours)
        schedule.every(10).minutes.do(run_crypto_scan)
        
        # Daily status update at 9:00 AM IST
        schedule.every().day.at("09:00").do(send_daily_status)
        
        logger.info(f"📅 Scheduler configured:")
        logger.info(f"   • Stock scans: Every {frequency} minutes during market hours")
        logger.info(f"   • Crypto scans: Every 10 minutes (24/7 with restrictions)")
        logger.info(f"   • Daily status: 9:00 AM IST")
        logger.info("🚀 System is now running on Railway!")
        
        # Keep the application running
        while True:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
            
    except KeyboardInterrupt:
        logger.info("System stopped by user")
    except Exception as e:
        logger.error(f"Critical error: {e}")
        # Try to send error notification
        try:
            config = RailwayConfig()
            alert_system = EMAAlertSystem(config)
            error_message = f"🚨 **Railway System Error**\n\nError: {str(e)}\n\nSystem may need restart."
            alert_system.notifier.send_message(error_message)
        except:
            pass
        raise

if __name__ == "__main__":
    main()
