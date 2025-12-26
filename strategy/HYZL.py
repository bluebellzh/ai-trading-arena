#海底捞月
import pandas as pd
import numpy as np
import talib
import datetime as dt
import yfinance as yf
from pandas_datareader import data as pdr
from tkinter import Tk
from tkinter.filedialog import askopenfilename
import os
from libs.MyTA import RMA as rma
from strategy.Strategy import Strategy

def HLDY_blue(data):
    ohlc4 = (data['Open'] + data['High'] + data['Low'] + data['Close']) / 4
    var1 = ohlc4.shift(1)
    
    var2 = rma(np.abs(data['Low'] - var1), 13) / rma(np.maximum(data['Low'] - var1, 0), 10)
    var3 = rma(var2, 10)  # Assuming rma here should be EMA based on the description
    
    var4 = data['Low'].rolling(window=33).min()
    var5 = pd.Series(np.where(data['Low'] <= var4, var3, 0), index=data.index).ewm(span=3, adjust=False).mean()
    var6 = np.power(var5, 0.3)
    
    # Similar calculations for var21 to var61
    
    radio1 = 40 / rma(np.maximum(var6, np.power(var5, 0.3)), 99)  # Simplified for illustration
    
    # Blue condition
    blue_condition = (var5 > var5.shift(1))
    
    # Assuming blue is a series of values, not just a condition
    return pd.Series(np.where(blue_condition, var6 * radio1, 0), index=data.index)

def HLDY_yellow(data):

    # Calculating qjj
    qjj = data['Volume'] / ((data['High'] - data['Low']) * 2 - np.abs(data['Close'] - data['Open']))
    
    # Calculating xvl
    xvl = np.where(data['Close'] == data['Open'], 0, (data['Close'] - data['Open']) * qjj)
    
    # Calculating hsl
    hsl = ((xvl / 20) / 1.15)
    
    # Calculating the 'yellow' variable
    yellow = np.where(hsl > 0, hsl * 0.6, 0)
    
    return pd.Series(yellow, index=data.index)

def J_KDJ(data):
    """
    Calculate the J component of the KDJ indicator and smooth it to produce 'pink'.
    
    Parameters:
    - data: pandas DataFrame with columns 'High', 'Low', and 'Close'.
    
    Returns:
    - pink: pandas Series with the smoothed J values.
    """
    # Ensure your data has the correct columns
    if not {'High', 'Low', 'Close'}.issubset(data.columns):
        raise ValueError("Data must include 'High', 'Low', and 'Close' columns")

    # Calculate K and D using STOCH
    k, d = talib.STOCH(data['High'], data['Low'], data['Close'],
                       fastk_period=9, slowk_period=3, slowk_matype=0,
                       slowd_period=3, slowd_matype=0)

    # Calculate J
    j = 3 * k - 2 * d
    
    # Smooth J to get 'pink' using EMA
    pink = talib.EMA(j, timeperiod=3)
    
    # Convert `pink` to a pandas Series if it's not already
    return pd.Series(pink, index=data.index)

def TEMA(data, length=9):
    """
    Calculate the Triple Exponential Moving Average (TEMA).

    Parameters:
    - data: pandas DataFrame with a 'close' column containing the closing prices.
    - length: The period over which the EMA will be calculated. Default is 9.

    Returns:
    - A pandas Series containing the TEMA values.
    """
    # First EMA
    ema1 = data['Close'].ewm(span=length, adjust=False).mean()
    # Second EMA of the first EMA
    ema2 = ema1.ewm(span=length, adjust=False).mean()
    # Third EMA of the second EMA
    ema3 = ema2.ewm(span=length, adjust=False).mean()
    # Calculate TEMA
    tema = 3 * (ema1 - ema2) + ema3

    return tema

def WMA(data, period):
    """
    Calculate the Weighted Moving Average (WMA).

    Parameters:
    - data: pandas Series containing the data to calculate WMA on.
    - period: Period over which to calculate the WMA.

    Returns:
    - wma: pandas Series containing the WMA values.
    """
    weights = np.arange(1, period + 1)
    return data.rolling(period).apply(lambda x: np.dot(x, weights) / weights.sum(), raw=True)

def ZLHMA(data, length=14, smooth=3):
    """
    Calculate the Zero Lag Hull Moving Average (ZLHMA).

    Parameters:
    - data: pandas DataFrame with a 'close' column containing the closing prices.
    - length: The length period for the Hull MA calculation. Default is 14.
    - smooth: The smoothness period for the Zero Lag calculation. Default is 3.

    Returns:
    - zeroLagHMA: pandas Series containing the Zero Lag HMA values.
    """
    # Calculate the Hull Moving Average (HMA)
    hullMA = WMA(data['Close'], int(np.round(np.sqrt(length))))
    hullMA = WMA(2 * WMA(data['Close'], length // 2) - WMA(data['Close'], length), int(np.round(np.sqrt(length))))

    # Calculate the Zero Lag HMA
    zeroLagHMA = WMA(hullMA, int(np.round(np.sqrt(smooth))))
    zeroLagHMA = WMA(2 * WMA(hullMA, smooth // 2) - WMA(hullMA, smooth), int(np.round(np.sqrt(smooth))))

    return zeroLagHMA

class HYZL(Strategy):
    def __init__(self, *args):
        super().__init__(*args)
        
    def find(self, df, info):
        if len(df) < 62:
            return False
        df1 = self.YahooDf(df)

        # Assuming HLDY function returns blue_condition as a Series of True/False values
        df1['blue'] = HLDY_blue(df1)
        df1['yellow'] = HLDY_yellow(df1)

        # Assuming df is your DataFrame and it already contains 'blue' and 'yellow' columns calculated

        # Shift the 'yellow' column to align it with 'blue' for comparison
        #df1['shifted_yellow'] = df1['yellow'].shift(-1)

        # Detect where a 'blue' bar is immediately followed by a 'yellow' bar
        # Here, we're simply checking for non-zero values as an example. Adjust this based on your actual indicator logic.
        #df1['blue_then_yellow'] = (df1['blue'] > 0) & (df1['shifted_yellow'] > 0)

        # Assuming you want to check this pattern within days [-2] to [-3],
        # we focus on that range. Adjust the range according to the actual DataFrame index or date.
        # This step might vary based on whether your DataFrame is indexed by date or sequential integers.
        #pattern_detected = df1['blue_then_yellow'].iloc[-3:-1].any()

        # Now, you want to check if any of blue_condition[-3] to blue_condition[-6] is True
        #if any(df['blue'].iloc[-6:-3]):  # Using .iloc to correctly slice the pandas Series
        # if pattern_detected:
        #     return True
        # Now, you want to check if any of blue_condition[-3] to blue_condition[-6] is True
        # if any(df1['blue'].iloc[-6:-3]):  # Using .iloc to correctly slice the pandas Series

        J = J_KDJ(df1)

        # calculate TEMA
        tema = TEMA(df1, length=9)
        
        # calculate ZLHMA
        zlhma = ZLHMA(df1, length=14, smooth=3)

        # check ZLHMA downward cross TEMA
        zlhma_dc_tema = (zlhma.iloc[-2] > tema.iloc[-2] and zlhma.iloc[-1] < tema.iloc[-1]) or (zlhma.iloc[-3] > tema.iloc[-3] and zlhma.iloc[-2] < tema.iloc[-2])

        if all(df1['blue'].iloc[-4:-1]) and df1['yellow'].iloc[-1] > 0 and J.iloc[-1] > 10 and zlhma_dc_tema:
             return True
        return False
    
"""
#海底捞月
import pandas as pd
import numpy as np
import datetime as dt
import yfinance as yf
from pandas_datareader import data as pdr
from tkinter import Tk
from tkinter.filedialog import askopenfilename
import os

# Get the csv file name from the user
root = Tk()
root.withdraw()
csvfilename = askopenfilename(title="Select CSV File")
root.destroy()

# Load the stock symbols from the CSV file
stocklist = pd.read_csv(csvfilename, engine="python", encoding="ISO-8859-1")

# Set up yfinance
yf.pdr_override()
start = dt.datetime.now() - dt.timedelta(days=120)
now = dt.datetime.now()

def rma(series, period):
    return series.ewm(alpha=1/period, adjust=False).mean()

def HLDY_blue(data):
    ohlc4 = (data['Open'] + data['High'] + data['Low'] + data['Close']) / 4
    var1 = ohlc4.shift(1)
    
    var2 = rma(np.abs(data['Low'] - var1), 13) / rma(np.maximum(data['Low'] - var1, 0), 10)
    var3 = rma(var2, 10)  # Assuming rma here should be EMA based on the description
    
    var4 = data['Low'].rolling(window=33).min()
    var5 = pd.Series(np.where(data['Low'] <= var4, var3, 0), index=data.index).ewm(span=3, adjust=False).mean()
    var6 = np.power(var5, 0.3)
    
    # Similar calculations for var21 to var61
    
    radio1 = 40 / rma(np.maximum(var6, np.power(var5, 0.3)), 99)  # Simplified for illustration
    
    # Blue condition
    blue_condition = (var5 > var5.shift(1))
    
    # Assuming blue is a series of values, not just a condition
    return pd.Series(np.where(blue_condition, var6 * radio1, 0), index=data.index)

def HLDY_yellow(data):

    # Calculating qjj
    qjj = data['Volume'] / ((data['High'] - data['Low']) * 2 - np.abs(data['Close'] - data['Open']))
    
    # Calculating xvl
    xvl = np.where(data['Close'] == data['Open'], 0, (data['Close'] - data['Open']) * qjj)
    
    # Calculating hsl
    hsl = ((xvl / 20) / 1.15)
    
    # Calculating the 'yellow' variable
    yellow = np.where(hsl > 0, hsl * 0.6, 0)
    
    return pd.Series(yellow, index=data.index)
       
# Create an empty list to store the stocks that meet the requirements
hdlyList = []

# Iterate through each stock in the list
for i in range(len(stocklist)):
    stock = stocklist.iloc[i]["Symbol"]
    print(f"{i+1}/{len(stocklist)} {stock}")
    
    # Retrieve stock data from Yahoo Finance
    try:
        df = yf.download(stock, start, now)
    except (KeyError, IndexError) as e:
        print(f"Error: {str(e)}")
        print(f"The problematic data frame is:\n{df}")        
        continue
    
    # Check for availability of Low column
    if len(df) < 62:
        continue
    
    #print(df.tail(60))
    
    # Assuming HLDY function returns blue_condition as a Series of True/False values
    df['blue'] = HLDY_blue(df)
    df['yellow'] = HLDY_yellow(df)

    # Assuming df is your DataFrame and it already contains 'blue' and 'yellow' columns calculated

    # Shift the 'yellow' column to align it with 'blue' for comparison
    df['shifted_yellow'] = df['yellow'].shift(-1)

    # Detect where a 'blue' bar is immediately followed by a 'yellow' bar
    # Here, we're simply checking for non-zero values as an example. Adjust this based on your actual indicator logic.
    df['blue_then_yellow'] = (df['blue'] > 0) & (df['shifted_yellow'] > 0)

    # Assuming you want to check this pattern within days [-2] to [-3],
    # we focus on that range. Adjust the range according to the actual DataFrame index or date.
    # This step might vary based on whether your DataFrame is indexed by date or sequential integers.
    pattern_detected = df['blue_then_yellow'].iloc[-3:-1].any()

    # Now, you want to check if any of blue_condition[-3] to blue_condition[-6] is True
    #if any(df['blue'].iloc[-6:-3]):  # Using .iloc to correctly slice the pandas Series
    if pattern_detected:
        '''
        print('[-1]=', df['blue'].iloc[-1], 
              '[-2]=', df['blue'].iloc[-2], 
              '[-3]=', df['blue'].iloc[-3], 
              '[-4]=', df['blue'].iloc[-4],
              '[-5]=', df['blue'].iloc[-5],
              '[-6]=', df['blue'].iloc[-6],
              '[-7]=', df['blue'].iloc[-7])
        '''      
        hdlyList.append(stock)

            
# Print the search results
print("\nHDLY:")
for k, stock in enumerate(hdlyList):
    print(f"{stock}")
    

"""
