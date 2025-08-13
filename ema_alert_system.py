
"""
Advanced EMA Crossover Alert System

This script monitors multiple financial markets (Indian stocks, cryptocurrencies, gold)
for EMA 50/200 crossover signals and sends alerts via Telegram with charts.

Features:
- Multi-timeframe analysis (15m, 1h, 1d)
- Telegram notifications with charts
- Support for stocks, crypto, and commodities
- Robust error handling and logging
"""

import ccxt
import yfinance as yf
import pandas as pd
import numpy as np
import mplfinance as mpf
import io
import requests
import logging
import time
from datetime import datetime, timedelta
import pytz
from typing import Optional, Dict, List, Tuple
from dataclasses import dataclass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ema_alerts.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class Config:
    """Configuration class for the EMA alert system."""
    TELEGRAM_TOKEN: str = "8459911523:AAHXBnaNywpvSNU59MhD6G0RqJn993VKhUU"
    CHAT_ID: str = "6080078099"
    
    # Market symbols
    INDIAN_STOCKS: List[str] = None
    CRYPTO_PAIRS: List[str] = None
    COMMODITIES: List[str] = None
    
    # EMA parameters
    EMA_FAST: int = 50
    EMA_SLOW: int = 200
    
    # Chart settings
    CHART_PERIODS: int = 100
    CHART_DPI: int = 100
    
    def __post_init__(self):
        if self.INDIAN_STOCKS is None:
            self.INDIAN_STOCKS = [
                "RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK",
                "SBIN", "HINDUNILVR", "ITC", "BHARTIARTL", "ASIANPAINT"
            ]
        
        if self.CRYPTO_PAIRS is None:
            self.CRYPTO_PAIRS = [
                "BTC/USDT", "ETH/USDT", "BNB/USDT", "XRP/USDT", "ADA/USDT",
                "DOGE/USDT", "SOL/USDT", "TRX/USDT", "MATIC/USDT", "DOT/USDT"
            ]
        
        if self.COMMODITIES is None:
            self.COMMODITIES = ["GC=F"]  # Gold futures

@dataclass
class SignalData:
    """Data class for storing signal information."""
    symbol: str
    market_type: str
    signal_type: str  # "Bullish" or "Bearish"
    timestamp: str
    price: float
    ema_fast: float
    ema_slow: float

class DataProvider:
    """Handles data fetching from different sources."""
    
    def __init__(self, config: Config):
        self.config = config
        self.binance = ccxt.binance()
        self.ist_tz = pytz.timezone("Asia/Kolkata")
    
    def fetch_crypto_data(self, symbol: str, timeframe: str, limit: int = 300) -> pd.DataFrame:
        """Fetch cryptocurrency data from Binance."""
        try:
            data = self.binance.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
            df = pd.DataFrame(data, columns=["timestamp", "open", "high", "low", "close", "volume"])
            df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
            df.set_index("timestamp", inplace=True)
            return df
        except Exception as e:
            logger.error(f"Error fetching crypto data for {symbol}: {e}")
            raise
    
    def fetch_stock_data(self, symbol: str, timeframe: str) -> pd.DataFrame:
        """Fetch stock/commodity data from Yahoo Finance."""
        # Set appropriate period based on timeframe
        period_map = {
            "15m": "60d",  # 15m data only available for last 60 days
            "1h": "2y",    # 1h data available for 2 years
            "1d": "5y"     # Daily data available for 5 years
        }
        
        period = period_map.get(timeframe, "1y")
        
        # Add .NS suffix for Indian stocks
        yf_symbol = f"{symbol}.NS" if symbol in self.config.INDIAN_STOCKS else symbol
        
        try:
            ticker = yf.Ticker(yf_symbol)
            data = ticker.history(period=period, interval=timeframe)
            
            if data.empty:
                raise Exception(f"No data found for {symbol}")
            
            # Standardize column names
            data.columns = data.columns.str.lower()
            if "adj close" in data.columns:
                data = data.rename(columns={"adj close": "close"})
            
            return data[["open", "high", "low", "close", "volume"]]
        
        except Exception as e:
            logger.error(f"Error fetching stock data for {symbol}: {e}")
            raise

class TechnicalAnalyzer:
    """Handles technical analysis calculations."""
    
    @staticmethod
    def calculate_ema(df: pd.DataFrame, span: int) -> pd.Series:
        """Calculate Exponential Moving Average."""
        return df['close'].ewm(span=span).mean()
    
    @staticmethod
    def detect_crossover(ema_fast: pd.Series, ema_slow: pd.Series) -> Optional[str]:
        """Detect EMA crossover signals."""
        if len(ema_fast) < 2 or len(ema_slow) < 2:
            return None
        
        prev_diff = ema_fast.iloc[-2] - ema_slow.iloc[-2]
        current_diff = ema_fast.iloc[-1] - ema_slow.iloc[-1]
        
        if prev_diff < 0 and current_diff > 0:
            return "Bullish"
        elif prev_diff > 0 and current_diff < 0:
            return "Bearish"
        
        return None
    
    @staticmethod
    def confirm_trend(ema_fast_1h: pd.Series, ema_slow_1h: pd.Series,
                     ema_fast_1d: pd.Series, ema_slow_1d: pd.Series,
                     signal: str) -> bool:
        """Confirm trend direction across higher timeframes."""
        if signal == "Bullish":
            return (ema_fast_1h.iloc[-1] > ema_slow_1h.iloc[-1] and
                   ema_fast_1d.iloc[-1] > ema_slow_1d.iloc[-1])
        elif signal == "Bearish":
            return (ema_fast_1h.iloc[-1] < ema_slow_1h.iloc[-1] and
                   ema_fast_1d.iloc[-1] < ema_slow_1d.iloc[-1])
        
        return False

class ChartGenerator:
    """Generates trading charts with EMA overlays."""
    
    def __init__(self, config: Config):
        self.config = config
    
    def generate_chart(self, df: pd.DataFrame, signal_data: SignalData) -> io.BytesIO:
        """Generate a candlestick chart with EMAs and signal marker."""
        try:
            df_plot = df.tail(self.config.CHART_PERIODS).copy()
            
            # Calculate EMAs for plotting
            df_plot[f"EMA{self.config.EMA_FAST}"] = TechnicalAnalyzer.calculate_ema(
                df_plot, self.config.EMA_FAST
            )
            df_plot[f"EMA{self.config.EMA_SLOW}"] = TechnicalAnalyzer.calculate_ema(
                df_plot, self.config.EMA_SLOW
            )
            
            # Create signal marker
            marker_color = 'g' if signal_data.signal_type == "Bullish" else 'r'
            markers = [None] * len(df_plot)
            markers[-1] = df_plot["close"].iloc[-1]
            
            # Additional plots
            apds = [
                mpf.make_addplot(df_plot[f"EMA{self.config.EMA_FAST}"], color='cyan', width=2),
                mpf.make_addplot(df_plot[f"EMA{self.config.EMA_SLOW}"], color='orange', width=2),
                mpf.make_addplot(markers, type='scatter', color=marker_color, 
                               markersize=150, marker='^' if signal_data.signal_type == "Bullish" else 'v')
            ]
            
            # Generate chart
            buf = io.BytesIO()
            mpf.plot(
                df_plot,
                type='candle',
                style='charles',
                addplot=apds,
                title=f"{signal_data.market_type} - {signal_data.symbol} ({signal_data.signal_type} Crossover)",
                ylabel="Price",
                volume=True,
                savefig=dict(fname=buf, dpi=self.config.CHART_DPI, bbox_inches="tight")
            )
            buf.seek(0)
            return buf
        
        except Exception as e:
            logger.error(f"Error generating chart for {signal_data.symbol}: {e}")
            raise

class TelegramNotifier:
    """Handles Telegram notifications."""
    
    def __init__(self, config: Config):
        self.config = config
        self.base_url = f"https://api.telegram.org/bot{self.config.TELEGRAM_TOKEN}"
    
    def send_message(self, message: str) -> bool:
        """Send a text message to Telegram."""
        try:
            data = {
                "chat_id": self.config.CHAT_ID,
                "text": message,
                "parse_mode": "Markdown"
            }
            
            response = requests.post(
                f"{self.base_url}/sendMessage",
                data=data,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info("Message sent successfully to Telegram")
                return True
            else:
                logger.error(f"Failed to send message: {response.text}")
                return False
        
        except Exception as e:
            logger.error(f"Error sending Telegram message: {e}")
            return False
    
    def send_startup_alert(self) -> bool:
        """Send system startup notification."""
        ist_time = datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S")
        message = (
            "🤖 **EMA Alert System Started**\n\n"
            "📊 **Monitoring Markets:**\n"
            f"• Indian Stocks: {len(self.config.INDIAN_STOCKS)} symbols\n"
            f"• Cryptocurrencies: {len(self.config.CRYPTO_PAIRS)} pairs\n"
            f"• Commodities: {len(self.config.COMMODITIES)} symbols\n\n"
            f"⚙️ **Settings:**\n"
            f"• EMA Fast: {self.config.EMA_FAST}\n"
            f"• EMA Slow: {self.config.EMA_SLOW}\n"
            f"• Timeframe: 15m (confirmed by 1h & 1d)\n\n"
            f"🕒 **Started at:** {ist_time} IST\n\n"
            "✅ System is now actively monitoring for EMA crossover signals!"
        )
        
        return self.send_message(message)
    
    def send_scan_summary(self, results: Dict[str, int]) -> bool:
        """Send scan completion summary."""
        ist_time = datetime.now(pytz.timezone("Asia/Kolkata")).strftime("%Y-%m-%d %H:%M:%S")
        
        if results["signals"] > 0:
            emoji = "🚨"
            status = "SIGNALS DETECTED!"
        else:
            emoji = "✅"
            status = "Scan Complete - No Signals"
        
        message = (
            f"{emoji} **Market Scan Summary**\n\n"
            f"📈 **Status:** {status}\n"
            f"📊 **Processed:** {results['processed']} symbols\n"
            f"🎯 **Signals Found:** {results['signals']}\n"
            f"❌ **Errors:** {results['errors']}\n"
            f"🕒 **Completed at:** {ist_time} IST"
        )
        
        return self.send_message(message)
    
    def test_connection(self) -> bool:
        """Test Telegram bot connection."""
        test_message = (
            "🔧 **Connection Test**\n\n"
            "This is a test message to verify that the Telegram bot is working correctly.\n\n"
            "If you receive this message, the connection is successful! ✅"
        )
        
        return self.send_message(test_message)
    
    def send_alert(self, signal_data: SignalData, chart_buf: io.BytesIO) -> bool:
        """Send alert message with chart to Telegram."""
        try:
            # Prepare message
            emoji = "🚀" if signal_data.signal_type == "Bullish" else "📉"
            message = (
                f"{emoji} **{signal_data.market_type} Alert**\n"
                f"📊 Symbol: {signal_data.symbol}\n"
                f"💡 Signal: {signal_data.signal_type} EMA {self.config.EMA_FAST}/{self.config.EMA_SLOW} Crossover\n"
                f"💰 Price: ${signal_data.price:.4f}\n"
                f"📈 EMA {self.config.EMA_FAST}: ${signal_data.ema_fast:.4f}\n"
                f"📉 EMA {self.config.EMA_SLOW}: ${signal_data.ema_slow:.4f}\n"
                f"🕒 Time: {signal_data.timestamp} IST"
            )
            
            # Send photo with caption
            files = {"photo": ("chart.png", chart_buf, "image/png")}
            data = {
                "chat_id": self.config.CHAT_ID,
                "caption": message,
                "parse_mode": "Markdown"
            }
            
            response = requests.post(
                f"{self.base_url}/sendPhoto",
                data=data,
                files=files,
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"Alert sent successfully for {signal_data.symbol}")
                return True
            else:
                logger.error(f"Failed to send alert: {response.text}")
                return False
        
        except Exception as e:
            logger.error(f"Error sending Telegram alert: {e}")
            return False

class EMAAlertSystem:
    """Main class that orchestrates the EMA alert system."""
    
    def __init__(self, config: Config = None):
        self.config = config or Config()
        self.data_provider = DataProvider(self.config)
        self.analyzer = TechnicalAnalyzer()
        self.chart_generator = ChartGenerator(self.config)
        self.notifier = TelegramNotifier(self.config)
    
    def analyze_symbol(self, symbol: str, market_type: str, is_crypto: bool = False) -> Optional[SignalData]:
        """Analyze a single symbol for EMA crossover signals."""
        try:
            logger.info(f"Analyzing {symbol} ({market_type})")
            
            # Fetch data for multiple timeframes
            if is_crypto:
                df_15m = self.data_provider.fetch_crypto_data(symbol, "15m")
                df_1h = self.data_provider.fetch_crypto_data(symbol, "1h")
                df_1d = self.data_provider.fetch_crypto_data(symbol, "1d")
            else:
                df_15m = self.data_provider.fetch_stock_data(symbol, "15m")
                df_1h = self.data_provider.fetch_stock_data(symbol, "1h")
                df_1d = self.data_provider.fetch_stock_data(symbol, "1d")
            
            # Calculate EMAs for all timeframes
            ema_fast_15m = self.analyzer.calculate_ema(df_15m, self.config.EMA_FAST)
            ema_slow_15m = self.analyzer.calculate_ema(df_15m, self.config.EMA_SLOW)
            ema_fast_1h = self.analyzer.calculate_ema(df_1h, self.config.EMA_FAST)
            ema_slow_1h = self.analyzer.calculate_ema(df_1h, self.config.EMA_SLOW)
            ema_fast_1d = self.analyzer.calculate_ema(df_1d, self.config.EMA_FAST)
            ema_slow_1d = self.analyzer.calculate_ema(df_1d, self.config.EMA_SLOW)
            
            # Detect crossover on 15m timeframe
            signal = self.analyzer.detect_crossover(ema_fast_15m, ema_slow_15m)
            
            if not signal:
                return None
            
            # Confirm trend on higher timeframes
            if not self.analyzer.confirm_trend(ema_fast_1h, ema_slow_1h, ema_fast_1d, ema_slow_1d, signal):
                logger.info(f"Signal for {symbol} not confirmed by higher timeframes")
                return None
            
            # Create signal data
            current_time = datetime.now(self.data_provider.ist_tz).strftime("%Y-%m-%d %H:%M:%S")
            signal_data = SignalData(
                symbol=symbol,
                market_type=market_type,
                signal_type=signal,
                timestamp=current_time,
                price=df_15m["close"].iloc[-1],
                ema_fast=ema_fast_15m.iloc[-1],
                ema_slow=ema_slow_15m.iloc[-1]
            )
            
            logger.info(f"Confirmed {signal} signal for {symbol}")
            return signal_data
        
        except Exception as e:
            logger.error(f"Error analyzing {symbol}: {e}")
            return None
    
    def process_signal(self, signal_data: SignalData, df_15m: pd.DataFrame) -> bool:
        """Process a confirmed signal by generating chart and sending alert."""
        try:
            # Generate chart
            chart_buf = self.chart_generator.generate_chart(df_15m, signal_data)
            
            # Send alert
            success = self.notifier.send_alert(signal_data, chart_buf)
            
            if success:
                logger.info(f"Successfully processed signal for {signal_data.symbol}")
            
            return success
        
        except Exception as e:
            logger.error(f"Error processing signal for {signal_data.symbol}: {e}")
            return False
    
    def scan_markets(self) -> Dict[str, int]:
        """Scan all configured markets for signals."""
        results = {"processed": 0, "errors": 0, "signals": 0}
        
        logger.info("Starting market scan...")
        
        # Scan Indian stocks
        for stock in self.config.INDIAN_STOCKS:
            try:
                signal_data = self.analyze_symbol(stock, "Indian Stock", is_crypto=False)
                if signal_data:
                    df_15m = self.data_provider.fetch_stock_data(stock, "15m")
                    if self.process_signal(signal_data, df_15m):
                        results["signals"] += 1
                results["processed"] += 1
                time.sleep(1)  # Rate limiting
            except Exception as e:
                logger.error(f"Error processing stock {stock}: {e}")
                results["errors"] += 1
        
        # Scan cryptocurrencies
        for crypto in self.config.CRYPTO_PAIRS:
            try:
                signal_data = self.analyze_symbol(crypto, "Cryptocurrency", is_crypto=True)
                if signal_data:
                    df_15m = self.data_provider.fetch_crypto_data(crypto, "15m")
                    if self.process_signal(signal_data, df_15m):
                        results["signals"] += 1
                results["processed"] += 1
                time.sleep(1)  # Rate limiting
            except Exception as e:
                logger.error(f"Error processing crypto {crypto}: {e}")
                results["errors"] += 1
        
        # Scan commodities
        for commodity in self.config.COMMODITIES:
            try:
                signal_data = self.analyze_symbol(commodity, "Commodity", is_crypto=False)
                if signal_data:
                    df_15m = self.data_provider.fetch_stock_data(commodity, "15m")
                    if self.process_signal(signal_data, df_15m):
                        results["signals"] += 1
                results["processed"] += 1
                time.sleep(1)  # Rate limiting
            except Exception as e:
                logger.error(f"Error processing commodity {commodity}: {e}")
                results["errors"] += 1
        
        logger.info(f"Market scan completed. Processed: {results['processed']}, "
                   f"Signals: {results['signals']}, Errors: {results['errors']}")
        
        return results

def main():
    """Main execution function."""
    try:
        logger.info("Starting EMA Alert System...")
        
        # Initialize system
        config = Config()
        alert_system = EMAAlertSystem(config)
        
        # Send startup notification
        logger.info("Sending startup notification...")
        if alert_system.notifier.send_startup_alert():
            logger.info("Startup notification sent successfully")
        else:
            logger.warning("Failed to send startup notification")
        
        # Run market scan
        results = alert_system.scan_markets()
        
        # Send scan summary
        logger.info("Sending scan summary...")
        if alert_system.notifier.send_scan_summary(results):
            logger.info("Scan summary sent successfully")
        else:
            logger.warning("Failed to send scan summary")
        
        logger.info(f"Scan completed successfully: {results}")
        
    except KeyboardInterrupt:
        logger.info("Scan interrupted by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise

def test_telegram():
    """Test Telegram connection independently."""
    try:
        logger.info("Testing Telegram connection...")
        config = Config()
        notifier = TelegramNotifier(config)
        
        if notifier.test_connection():
            logger.info("Telegram connection test successful!")
            return True
        else:
            logger.error("Telegram connection test failed!")
            return False
    except Exception as e:
        logger.error(f"Error testing Telegram connection: {e}")
        return False

if __name__ == "__main__":
    main()
