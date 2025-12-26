# Select stock with 底分型 and 4S buy/sell models
# Author:K.K.Cheung
# 4S buy: 0,1,2 is top shape
# 3 & 4 high < 1 body
# buy when 5 is green
#               1
#           0        2
#                        3
#                          4
#                             5
import pandas as pd
import datetime as dt
import yfinance as yf
import talib
from pandas_datareader import data as pdr
from tkinter import Tk
from tkinter.filedialog import askopenfilename
import numpy as np
from libs.MyTA import MyTA as mta
from MyTT import SMA, EMA, REF, MA, MAX, ABS, AVEDEV, CROSS, LLV, HHV, BARSLAST, BARSSINCEN, BARSLASTCOUNT
from libs.MyTA import FINDLOW

from strategy.Strategy import Strategy

# Define 4S Buy Model at day [-i]
def fourS_buy(data, i):
    if i < 5:
        return False
    max1 = max(data['Open'].iloc[-i], data['Close'].iloc[-i])
    max2 = max(data['High'].iloc[-i+2], data['High'].iloc[-i+3])
    if max1 > max2 and mta.red_candle(data, -i+3) and \
        min(data['Open'].iloc[-i+2], data['Close'].iloc[-i+2]) > min(data['Open'].iloc[-i+3], data['Close'].iloc[-i+3]) :
        #print(f"High's of bar 3,4 < max(Open, Close) of bar 1")
        return True
    
# Define 4S Sell Model at day [-i]
def fourS_sell(data, i):
    if i < 5:
        return False
    min1 = min(data['Open'].iloc[-i], data['Close'].iloc[-i])
    min2 = min(data['Low'].iloc[-i+2], data['Low'].iloc[-i+3])
    if  min1 < min2 and mta.green_candle(data, -i+3) and \
        max(data['Open'].iloc[-i+2], data['Close'].iloc[-i+2]) < max(data['Open'].iloc[-i+3], data['Close'].iloc[-i+3]):
        return True

class FourS(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        C=df.CLOSE
        O=df.OPEN
        H=df.HIGH
        L=df.LOW
        CON0=C>REF(C,1)
        CON1=C>REF(L,1)
        C4=REF(C,4)
        O4=REF(O,4)
        CON2=REF(H,1)<MAX(C4, O4)
        CON3=REF(H,2)<MAX(C4, O4)
        H4=REF(H,4)
        CON5=H4>REF(H,3)
        CON6=H4>REF(H,5)

        CON=CON0 & CON1 & CON2 & CON3 & CON5 & CON6
        if CON.iloc[-1]:
            return True

        # df1 = df.rename(columns=str.capitalize)
        # ma60, slope_ma60 = mta.calculate_ma_slope(df1, 60, 6)
        # # Check if bearish trend, bottom pattern, and Undertake Candles
        # if mta.green_candle(df1, 1) and slope_ma60 > 0 and mta.top_shape(df1, 5) and mta.body_high(df1, 2) < mta.body_low(df1, 3) and fourS_buy(df1, 5):
        #     return True

        return False

if __name__ == "__main__":
    # Get the CSV file name from the user
    root = Tk()
    root.withdraw()
    csvfilename = askopenfilename(title="Select CSV File")
    root.destroy()

    # Load the stock symbols from the CSV file
    stocklist = pd.read_csv(csvfilename, engine="python", encoding="ISO-8859-1")

    # Set up yfinance
    yf.pdr_override()
    start = dt.datetime.now() - dt.timedelta(days=300)
    now = dt.datetime.now()


    # Create an empty list to store the stocks that meet the requirements
    fourS_buyList = []
    fourS_sellList = []

    # Iterate through each stock in the list
    for i in range(len(stocklist)):
        stock = stocklist.iloc[i]["Symbol"]
        print(f"{i+1}/{len(stocklist)} {stock}")
        
        # Retrieve stock data from Yahoo Finance
        try:
            df = yf.download(stock, start, now)
        except Exception as e:
            print(f"Error retrieving data for {stock}:{str(e)}")
            continue
        
        # Check if there are enough data points to calculate the moving averages
        if len(df) < 120: #data length >120
            print(f"Not enough data points for {stock}")
            continue
        
        if mta.small_volume(df):
            continue

        if mta.small_market_value(stock):
            continue

        ma60, slope_ma60 = mta.calculate_ma_slope(df, 60, 6)

        # Check if bearish trend, bottom pattern, and Undertake Candles
        if mta.green_candle(df, 1) and slope_ma60 > 0 and mta.top_shape(df, 5) and mta.body_high(df, 2) < mta.body_low(df, 3) and fourS_buy(df, 5):
            print(f"4S Buy: {df['Close'][-1]}, {df['Close'][-2]}, {df['Close'][-3]}")
            fourS_buyList.append(stock)

        if mta.red_candle(df, 1) and slope_ma60 < 0 and mta.bottom_shape(df, 5) and mta.fourS_sell(df, 5):
            print(f"4S Sell: {df['Close'][-1]}, {df['Close'][-2]}, {df['Close'][-3]}")
            fourS_sellList.append(stock)

        
    # Print the search results
    print("\nStocks with 4S 頂分型 Buy:")
    for k, stock in enumerate(fourS_buyList):
        print(f"{k+1}. {stock}")
                
    # Print the search results
    print("\nStocks with 4S 底分型 Sell:")
    for k, stock in enumerate(fourS_sellList):
        print(f"{k+1}. {stock}")

'''
CON0:=C>REF(C,1); {S收阳线}
CON1:=C>REF(L,1); {S大于4号K线的最低价}
CON2:=REF(H,1)<MAX(REF(C,4), REF(O,4)); {4号K线的最高价大于1号K线的实体上沿}
CON3:=REF(H,2)<MAX(REF(C,4), REF(O,4)); {3号K线的最高价大于1号K线的实体上沿}
{CON4:=REF(C,1)<REF(C,2);} {4号K线是阴线,JOHN LU 不要求}

{1号K线的最高点比0号和2号高}
CON5:=REF(H,4)>REF(H,3);
CON6:=REF(H,4)>REF(H,5);

{AND CON4}
CON:=CON0 AND CON1 AND CON2 AND CON3 AND CON5 AND CON6;

DRAWTEXT(CON,L*0.994,'S'),COLORGREEN;
DRAWTEXT(REFX(CON,1),L*0.994,'4'),COLORBLUE;
DRAWTEXT(REFX(CON,2),L*0.994,'3'),COLORBLUE;
DRAWTEXT(REFX(CON,3),H*1.004,'2'),COLORYELLOW;
DRAWTEXT(REFX(CON,4),H*1.004,'1'),COLORYELLOW;
DRAWTEXT(REFX(CON,5),H*1.004,'0'),COLORYELLOW;

'''
