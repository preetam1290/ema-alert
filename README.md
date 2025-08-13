# EMA Alert System - Railway Deployment

A sophisticated technical analysis alert system that monitors multiple financial markets for EMA (Exponential Moving Average) crossover signals and sends real-time alerts via Telegram.

## 🚀 Features

- **Multi-Market Monitoring**: Indian stocks, cryptocurrencies, and commodities
- **Advanced Technical Analysis**: EMA 50/200 crossover with multi-timeframe confirmation
- **Real-time Alerts**: Telegram notifications with charts
- **Cloud Deployment**: Optimized for Railway platform
- **24/7 Monitoring**: Intelligent scheduling for different market hours

## 📊 Monitored Markets

### Indian Stocks (NSE)
- RELIANCE, TCS, INFY, HDFCBANK, ICICIBANK
- SBIN, HINDUNILVR, ITC, BHARTIARTL, ASIANPAINT

### Cryptocurrencies (24/7)
- BTC/USDT, ETH/USDT, BNB/USDT, XRP/USDT, ADA/USDT
- DOGE/USDT, SOL/USDT, TRX/USDT, MATIC/USDT, DOT/USDT

### Commodities
- Gold Futures (GC=F)

## 🔧 Railway Deployment

### Environment Variables (Optional)

Set these in Railway dashboard for customization:

```bash
# Telegram Configuration (Required)
TELEGRAM_TOKEN=your_bot_token
CHAT_ID=your_chat_id

# EMA Settings
EMA_FAST=50
EMA_SLOW=200

# Monitoring Frequency
SCAN_FREQUENCY=15

# Custom Symbol Lists (comma-separated)
INDIAN_STOCKS=RELIANCE,TCS,INFY
CRYPTO_PAIRS=BTC/USDT,ETH/USDT,BNB/USDT
COMMODITIES=GC=F

# Chart Settings
CHART_PERIODS=100
CHART_DPI=100
```

### Deployment Steps

1. **Create Railway Project**
   - Go to [railway.app](https://railway.app)
   - Create new project from GitHub repository

2. **Environment Variables**
   - Set `TELEGRAM_TOKEN` and `CHAT_ID`
   - Other variables are optional with sensible defaults

3. **Deploy**
   - Railway will automatically detect Python app
   - Uses `Procfile` to start worker process
   - Installs dependencies from `requirements.txt`

## 📈 How It Works

1. **Signal Detection**: Monitors 15-minute timeframe for EMA crossovers
2. **Trend Confirmation**: Validates signals against 1-hour and daily timeframes
3. **Alert Generation**: Creates charts and sends Telegram notifications
4. **Intelligent Scheduling**: 
   - Stock scans during Indian market hours (9:15 AM - 3:30 PM IST)
   - Crypto scans 24/7 (avoiding low-volume periods 2-6 AM IST)
   - Daily status updates at 9:00 AM IST

## 🔔 Alert Types

- **🚀 Bullish Crossover**: EMA 50 crosses above EMA 200
- **📉 Bearish Crossover**: EMA 50 crosses below EMA 200

Each alert includes:
- Market type and symbol
- Signal type and price
- EMA values
- Timestamp in IST
- Technical analysis chart

## 🛠️ Technical Stack

- **Python 3.11+**
- **Data Sources**: Yahoo Finance, Binance API
- **Libraries**: ccxt, yfinance, pandas, mplfinance
- **Deployment**: Railway (Cloud Platform)
- **Notifications**: Telegram Bot API

## 📝 Logs

The system provides comprehensive logging:
- Startup notifications
- Scan progress and results
- Error handling and recovery
- Daily status updates

## 🔒 Security

- Telegram tokens managed via environment variables
- No sensitive data in source code
- Secure API connections with rate limiting

## 📞 Support

For issues or customization requests, monitor the Telegram alerts for system status updates.

---

**Powered by Railway** 🚂
