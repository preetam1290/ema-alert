# 🚂 Railway Deployment Guide

## ✅ Files Ready for Deployment

Your EMA Alert System is now ready for Railway deployment! Here are all the files created:

### Core Files:
- ✅ `main.py` - Railway entry point with scheduling
- ✅ `ema_alert_system.py` - Core alert system (renamed from "ema alert.py")
- ✅ `requirements.txt` - Python dependencies
- ✅ `Procfile` - Railway process configuration
- ✅ `runtime.txt` - Python version specification

### Configuration Files:
- ✅ `railway.json` - Railway platform settings
- ✅ `.gitignore` - Files to exclude from Git
- ✅ `README.md` - Documentation

## 🚀 Deployment Steps

### 1. Create Git Repository
```bash
# Initialize git repository
git init

# Add all files
git add .

# Commit files
git commit -m "Initial commit - EMA Alert System for Railway"

# Connect to GitHub (create repository on GitHub first)
git remote add origin https://github.com/yourusername/ema-alert-system.git
git branch -M main
git push -u origin main
```

### 2. Deploy to Railway

1. **Go to [railway.app](https://railway.app)**
2. **Sign up/Login** with GitHub
3. **Create New Project** → **Deploy from GitHub repo**
4. **Select your repository**
5. **Railway will auto-detect** Python app and deploy

### 3. Configure Environment Variables (Optional)

In Railway dashboard, go to **Variables** tab and add:

```bash
# Required (your current tokens are set as defaults)
TELEGRAM_TOKEN=8459911523:AAHXBnaNywpvSNU59MhD6G0RqJn993VKhUU
CHAT_ID=6080078099

# Optional Customization
EMA_FAST=50
EMA_SLOW=200
SCAN_FREQUENCY=15
CHART_PERIODS=100
CHART_DPI=100

# Custom symbols (comma-separated)
INDIAN_STOCKS=RELIANCE,TCS,INFY,HDFCBANK,ICICIBANK
CRYPTO_PAIRS=BTC/USDT,ETH/USDT,BNB/USDT
COMMODITIES=GC=F
```

## 📊 What Happens After Deployment

### Immediate:
1. Railway builds your app using `requirements.txt`
2. Starts the worker process using `Procfile`
3. Sends Telegram notification confirming deployment
4. Begins scheduled monitoring

### Ongoing Monitoring:
- **Stock Scans**: Every 15 minutes during Indian market hours (9:15 AM - 3:30 PM IST)
- **Crypto Scans**: Every 10 minutes (24/7, avoiding 2-6 AM IST)
- **Daily Status**: Every day at 9:00 AM IST
- **Error Alerts**: Immediate notifications for any issues

## 🔧 Features Optimized for Railway

### Smart Scheduling:
- ⏰ Market hours awareness
- 🌐 24/7 crypto monitoring with volume optimization
- 📱 Minimal Telegram spam (only sends summaries when needed)

### Resource Efficiency:
- 🚀 Optimized for Railway's resource limits
- 📊 Intelligent rate limiting
- 🔄 Automatic error recovery with notifications

### Monitoring:
- 📈 21 symbols across 3 markets
- 🎯 EMA 50/200 crossover detection
- 📊 Multi-timeframe confirmation (15m, 1h, 1d)
- 📸 Automatic chart generation

## 💰 Railway Pricing

- **Hobby Plan**: $5/month - Perfect for this application
- **Free Trial**: Available for testing
- **Usage-based**: Pay only for what you use

## 🛠️ Troubleshooting

### If deployment fails:
1. Check Railway logs in the dashboard
2. Verify all files are in the repository
3. Ensure `requirements.txt` has correct versions

### If no alerts:
- Market might be closed
- No EMA crossovers detected (normal)
- Check Telegram bot token in environment variables

## 📞 Support

Monitor your Telegram for:
- ✅ Startup confirmations
- 📊 Daily status updates  
- 🚨 Error notifications
- 🎯 Trading signals when detected

## 🎉 Success Indicators

You'll know deployment is successful when you receive:

1. **🚂 Railway Deployment Started** message in Telegram
2. **🌅 Daily Status Update** every morning at 9 AM IST
3. **Consistent logs** in Railway dashboard
4. **🚀/📉 Signal alerts** when EMA crossovers are detected

---

**Your EMA Alert System is now ready for 24/7 cloud operation! 🚂**
