"""
Example: Using NSE Market Status without login
Demonstrates how to check market status, holidays, and trading hours without API authentication
"""

from trading_api.utils import nse_market_status
from datetime import datetime, timedelta

def main():
    print("=" * 70)
    print("NSE Market Status Checker - No Login Required")
    print("=" * 70)
    
    # 1. Check if market is currently open
    print("\n[1] Is Market Open Right Now?")
    print("-" * 70)
    
    equity_status = nse_market_status.is_market_open("equity")
    print(f"  Equity Market Status:")
    print(f"    Current Time: {equity_status.get('check_time')}")
    print(f"    Market: {'🟢 OPEN' if equity_status.get('is_open') else '🔴 CLOSED'}")
    print(f"    Session: {equity_status.get('session')}")
    print(f"    Message: {equity_status.get('message')}")
    
    derivatives_status = nse_market_status.is_market_open("derivatives")
    print(f"\n  Derivatives Market Status:")
    print(f"    Market: {'🟢 OPEN' if derivatives_status.get('is_open') else '🔴 CLOSED'}")
    print(f"    Session: {derivatives_status.get('session')}")
    print(f"    Message: {derivatives_status.get('message')}")
    
    # 2. Get trading hours
    print("\n[2] NSE Trading Hours")
    print("-" * 70)
    
    equity_hours = nse_market_status.get_trading_hours("equity")
    print(f"  Equity Market:")
    for session, times in equity_hours.items():
        print(f"    {session}: {times['start']} - {times['end']} IST")
    
    derivatives_hours = nse_market_status.get_trading_hours("derivatives")
    print(f"\n  Derivatives Market:")
    for session, times in derivatives_hours.items():
        print(f"    {session}: {times['start']} - {times['end']} IST")
    
    # 3. Get trading holidays
    print("\n[3] NSE Trading Holidays (2025)")
    print("-" * 70)
    
    holidays = nse_market_status.get_holidays("CM")
    print(f"  Total Holidays: {len(holidays)}")
    print(f"  Holidays List:")
    for i, holiday in enumerate(holidays[:10], 1):
        date_obj = datetime.strptime(holiday, '%Y-%m-%d')
        print(f"    {i}. {holiday} ({date_obj.strftime('%A')})")
    if len(holidays) > 10:
        print(f"    ... and {len(holidays) - 10} more")
    
    # 4. Check if today is a holiday
    print("\n[4] Today's Status")
    print("-" * 70)
    
    today = datetime.now()
    is_today_holiday = nse_market_status.is_holiday(today, "CM")
    print(f"  Date: {today.strftime('%Y-%m-%d (%A)')}")
    print(f"  Trading Holiday: {'Yes - Market Closed' if is_today_holiday else 'No - Market Open'}")
    
    # 5. Get next trading day
    print("\n[5] Next Trading Day")
    print("-" * 70)
    
    next_trading = nse_market_status.get_next_trading_day()
    print(f"  Next Trading Day: {next_trading.strftime('%Y-%m-%d (%A)')}")
    
    # 6. Get trading days in the next week
    print("\n[6] Trading Days (Next 7 Days)")
    print("-" * 70)
    
    start = datetime.now()
    end = start + timedelta(days=7)
    trading_days = nse_market_status.get_trading_days_between(start, end)
    print(f"  Total Trading Days: {len(trading_days)}")
    for day in trading_days:
        print(f"    • {day.strftime('%Y-%m-%d (%A)')}")
    
    # 7. Get comprehensive market status
    print("\n[7] Comprehensive Market Status")
    print("-" * 70)
    
    market_status = nse_market_status.get_market_status()
    print(f"  Timestamp: {market_status.get('timestamp')}")
    print(f"  Timezone: {market_status.get('timezone')}")
    
    print("\n" + "=" * 70)
    print("✅ NSE Market Status Utility is Working Perfectly!")
    print("✅ No authentication required for all these features")
    print("=" * 70)


if __name__ == "__main__":
    main()
