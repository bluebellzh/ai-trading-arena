import pandas as pd
import datetime as dt
import yfinance as yf
from pandas_datareader import data as pdr
from strategy.Strategy import Strategy

class HDMR(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        df1 = self.YahooDf(df)
        try:
            low_list = df1['Low'].rolling(30, min_periods=30).min()
            low_list.fillna(value=df1['Low'].expanding().min(), inplace=True)
            high_list = df1['High'].rolling(30, min_periods=30).max()
            high_list.fillna(value=df['High'].expanding().max(), inplace=True)
            rsv = round((df1['Close'] - low_list) / (high_list - low_list) * 100, 2)

            df1['K'] = round(rsv.ewm(com=2, adjust=False).mean(), 3)
            df1['D'] = round(df1['K'].ewm(com=2, adjust=False).mean(), 3)
            if (float(df1['D'][-1]) < 25 and float(df1['K'][-1]) >= float(df['D'][-1]) and float(df1['K'][-2]) < float(df1['D'][-2])):
                return True
        except Exception:
            pass
        return False
'''
（海底买入？）
COND:=D<25 AND CROSS(K,D)
https://www.youtube.com/watch?v=tfSuNL-m8ms
yf.pdr_override()
start = dt.datetime(2022, 1, 1)
now = dt.datetime.now()

filepath="Yahoo.csv"
stocklist = pd.read_csv(filepath)
exportList = []
kdjgclist = []

for i in stocklist.index:
    stock=str(stocklist["Symbol"][i])
    try:
        df = pdr.get_data_yahoo(stock,start,now)
        
        low_list = df['Low'].rolling(30, min_periods=30).min()
        low_list.fillna(value=df['Low'].expanding().min(), inplace=True)
        high_list = df['High'].rolling(30, min_periods=30).max()
        high_list.fillna(value=df['High'].expanding().max(), inplace=True)
        rsv = round((df['Close'] - low_list) / (high_list - low_list) * 100, 2)

        df['K'] = round(rsv.ewm(com=2, adjust=False).mean(), 3)
        df['D'] = round(df['K'].ewm(com=2, adjust=False).mean(), 3)
        if (float(df['D'][-1]) < 25 and float(df['K'][-1]) >= float(df['D'][-1]) and float(df['K'][-2]) < float(df['D'][-2])):
            exportList.append(stock)
    except Exception:
        print("No data on " + stock)

if len(exportList) == 0:
    print("No stock can buy")
else:
    print("{buy}")
    index = 0
    for j in exportList:
        print(str(index) + ". "+ j)
        index+=1
'''