# 天地雙劍(指天篤地)
# 单/雙針探底, 单/雙針探頂
from strategy.Strategy import Strategy
from MyTT import SMA, EMA, REF, MA, MAX, ABS, AVEDEV, CROSS, LLV, HHV, BARSLAST, WMA,MIN
from libs.MyTA import FINDHIGH, FINDLOW
from libs.MyTA import downward_pointer, upward_pointer,bar_count_golden_cross, find_max_high, find_min_low
import numpy as np

from libs.MyTA import MyTA as mta
class TDSJBullish(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        #Calculate SMA and slope
        df1 = self.YahooDf(df)
        period=15
        ma5,slope5_ma = mta.calculate_ma_slope(data=df1, ma_window=5, bar_number=4)
        ma20,slope20_ma = mta.calculate_ma_slope(data=df1, ma_window=20, bar_number=4)
        #ma21,slope21_ma = mta.calculate_ma_slope(df1, 21, 4)
        #ma55, slope55_ma = mta.calculate_ma_slope(df1, 55, 4)
        #small_delta = abs(df1['Close'].iloc[-2] - df1['Close'].iloc[-1]) < 0.005 * df1['Close'].iloc[-1]
        min_low = find_min_low(data=df1, start=1, end=period) # periodic low
        max_high = find_max_high(data=df1, start=1, end=period) # periodic high
        small_rise = max_high / min_low < 0.15 # rise amplitude < 20%
        young_bull = bar_count_golden_cross(data=df, parameter1=ma5, parameter2=ma20, start=3, end=50) < 34 #嫰牛
        #bullish = ma21.iloc[-1] > ma55.iloc[-1] and ma21.iloc[-2] > ma55.iloc[-2] and slope21_ma >= 0 and slope55_ma >= 0
        # if  mta.green_candle(df1, 1) and downward_pointer(df1,  2) and upward_pointer(df1,  3) and bullish: 
        #     return True

        if  mta.green_candle(df1, 1) and downward_pointer(df1, 2) and upward_pointer(df1,  3) and small_rise and young_bull and df1['Volume'].iloc[-3] > 1.2 * df1['Volume'].iloc[-2]: 
            return True

        return False
'''
https://discord.com/channels/898763842992095262/898763948801794048/1186995906374008832
Very good interpretation. I have amended the python program with:
1. volume contraction 
2. young bull (based on bar count after ma5 and ma20 golden cross) 
3. vibration amplitude (small_rise)
4. 剑抦靠攏
for which you can add or delete in line 161.

import pandas as pd
import datetime as dt
import yfinance as yf
import talib
import math
from pandas_datareader import data as pdr
from tkinter import Tk
from tkinter.filedialog import askopenfilename

#green candle
def green_candle(data, i): # positive i
    return (data['Close'].iloc[-i] > data['Close'].iloc[-i-1])
    
#red candle (includes pseudo green)
def red_candle(data, i): # positive i
    return (data['Close'].iloc[-i] < data['Close'].iloc[-i-1])

# Find trading Amount
def find_amount(data,i): # positive i
    return (data['Volume'].iloc[-i] * data ['Close'].iloc[-i])

#find the length of the body
def candle_body(data, i):  # positive i      
    body = abs(data['Open'].iloc[-i] - data['Close'].iloc[-i])
    return body

#find the length of upper wick
def upper_wick(data, i): # positive i
    return (data['High'].iloc[-i] - max(data['Open'].iloc[-i], data['Close'].iloc[-i]))
            
#find the length of upper wick
def lower_wick(data, i): # positive i
    return (min(data['Open'].iloc[-i], data['Close'].iloc[-i]) - data['Low'].iloc[-i])
            
# Check upward pointer (red candle)
def upward_pointer(data, i): # positive i
    up_ratio = upper_wick(data, i) / (lower_wick(data, i) + candle_body(data, i))
        
    if up_ratio >= 2.0:
        print(f"Upward, Upper_wick: {upper_wick(data, i)}, Body: {candle_body(data, i)}, lower_wick: {lower_wick(data, i)}")
        print(f"up_ratio:{up_ratio}")
        return True
    else:
        return False

# Check downward pointer (green candle)
def downward_pointer(data, i): # positive i
    down_ratio = lower_wick(data, i) / (upper_wick(data, i) + candle_body(data, i))
        
    if down_ratio >= 2.0:
        print(f"Downward, Upper_wick: {upper_wick(data, i)}, Body: {candle_body(data, i)}, lower_wick: {lower_wick(data, i)}")
        print(f"down_ratio:{down_ratio}")
        return True
    else:
        return False
    
#find mnimimum Low between [start, end]
def find_min_low(data, start, end): #positive index
    return (data['Low'][-start:-end-1:-1].min())  # find the minimum between -2 to end

#find maximum High between [start, end]
def find_max_high(data, start, end):
    return (data['High'][-start:-end-1:-1].max())  # find the maximum between -2 to end

def pin_bar(data, i): # positive i
    upper_part = upper_wick(data, i) + candle_body(data, i)
        
    if (lower_wick(data, i) / upper_part) > 2.5:
        print(f"Pin bar found")
        return True
    else:
        return False
    
def shooting_star(data, i): # positive i
    lower_part = lower_wick(data, i) + candle_body(data, i)
        
    if (upper_wick(data, i) / lower_part) > 2.5:
        print(f"Pin bar found")
        return True
    else:
        return False
    
def calculate_ma_slope(data, ma_window, bar_number):
    ma = data['Close'].rolling(ma_window).mean()
    if bar_number <= len(ma):
        ma_slope = (ma.iloc[-1] - ma.iloc[-bar_number]) / (bar_number - 1)
        return ma, ma_slope
    else:
        return None, None

# find bar number after golden cross
def bar_count_golden_cross(data, parameter1, parameter2, start, end):
    bar_count =0
    
    for i in range (-start, -end-1, -1):
        if not (parameter1.iloc[i] > parameter2.iloc[-i] and parameter1.iloc[-i-1] < parameter2.iloc[-i-1]):
            bar_count +=1
        else:
            return bar_count
    return bar_count

# Get the CSV file name from the user
root = Tk()
root.withdraw()#find the length of upper wick
        
csvfilename = askopenfilename(title="Select CSV File")
root.destroy()

# Load the stock symbols from the CSV file
stocklist = pd.read_csv(csvfilename, engine="python", encoding="ISO-8859-1")

# Set up yfinance
yf.pdr_override()
start = dt.datetime.now() - dt.timedelta(days=150)
now = dt.datetime.now()

# Initialize list of stocks that meet the criteria
period = 15
TDSJ_List = []
doublePinBar = []
singlePinBar = []
doubleTombBar = []
singleTombBar = []

# Iterate through each stock in the list
for i in range(len(stocklist)):
    stock = stocklist.iloc[i]["Symbol"]
    print(f"{i+1}/{len(stocklist)}  {stock}")
    
    # Retrieve stock data from Yahoo Finance
    try:
        df = yf.download(stock, start, now)
    except (KeyError, IndexError) as e:
        print(f"Error: {str(e)}")
        print(f"The problematic data frame is:\n{df}")        
        continue
    
    # Check for availability of Low column
    if len(df) < 80:
        #print (df)
        continue
    
    if find_amount(df, 2) < 1e7: # turn over < 10 mil
        continue
    
    #Calculate SMA and slope
    ma5,slope5_ma = calculate_ma_slope(data=df, ma_window=5, bar_number=4)
    ma20,slope20_ma = calculate_ma_slope(data=df, ma_window=20, bar_number=4)
    ma60, slope60_ma = calculate_ma_slope(data=df, ma_window=60, bar_number=4)
    small_delta = abs(df['Close'].iloc[-2] - df['Close'].iloc[-3]) < 0.005 * df['Close'].iloc[-3]
    min_low = find_min_low(data=df, start=1, end=period) # periodic low
    max_high = find_max_high(data=df, start=1, end=period) # periodic high
    small_rise = max_high / min_low < 0.15 # rise amplitude < 20%
    young_bull = bar_count_golden_cross(data=df, parameter1=ma5, parameter2=ma20, start=3, end=50) < 34 #嫰牛
    bullish = ma20.iloc[-1] > ma60.iloc[-1] and ma20.iloc[-2] > ma60.iloc[-2] and slope20_ma >= 0 and slope60_ma >= 0
    
    ########### Tian Di Shuang Jian
    if  green_candle(df, 1) and downward_pointer(df,  2) and upward_pointer(df,  3) and small_rise and young_bull and df['Volume'].iloc[-3] > 1.2 * df['Volume'].iloc[-2]: 
        print(f"upward/downward pointers exist for {stock}")
        TDSJ_List.append(stock)

    ########### Pin bar at Low relative position
    if df['Low'].iloc[-1] == min_low and pin_bar(df, 1):
        singlePinBar.append(stock)

        if 0.995 * min_low <= df['Low'].iloc[-2] <= 1.003 * min_low and pin_bar(df, 2):
             doublePinBar.append(stock)
             
    ########### Shooting star at relative high position    
    if df['High'].iloc[-1] == max_high and shooting_star(df, 1):
        singleTombBar.append(stock)

        if 0.995 * max_high <= df['High'].iloc[-2] <= 1.005 * max_high and shooting_star(df, 2):
             doubleTombBar.append(stock)
             
print("\n指天篤地(天地雙劍, 多頭排列:")
for k, stock in enumerate(TDSJ_List):
    print(f" {stock}")
    
print("\n单針探底:")
for k, stock in enumerate(singlePinBar):
    print(f" {stock}")

print("\n雙針探底:")
for k, stock in enumerate(doublePinBar):
    print(f" {stock}")

print("\n单針探頂:")
for k, stock in enumerate(singleTombBar):
    print(f" {stock}")

print("\n雙針探頂:")
for k, stock in enumerate(doubleTombBar):
    print(f" {stock}")    
    
'''