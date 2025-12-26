#https://discord.com/channels/898763842992095262/964102962383306802/1232093487814676572

import pandas as pd
import talib as ta
import numpy as np
from strategy.Strategy import Strategy

class Supertrend(Strategy):

    def __init__(self, *args):
        super().__init__(*args)
    
      
    def find(self, df, info):
        supertrend_data = self.supertrend(df)
        if len(supertrend_data) < 2:
            return False
        return self.check_buy_signals(supertrend_data)
        
    def findSell(self, df, info):
        supertrend_data = self.supertrend(df)
        if len(supertrend_data) < 2:
            return False  
        return self.check_sell_signals(supertrend_data)

    def tr(self, data):
        data['previous_close'] = data['CLOSE'].shift(1)
        data['high-low'] = abs(data['HIGH'] - data['LOW'])
        data['high-pc'] = abs(data['HIGH'] - data['previous_close'])
        data['low-pc'] = abs(data['LOW'] - data['previous_close'])

        tr = data[['high-low', 'high-pc', 'low-pc']].max(axis=1)

        return tr

    def atr(self, data, period):
        data['tr'] = self.tr(data)
        atr = data['tr'].rolling(period).mean()

        return atr

    def supertrend(self, df, period=13, atr_multiplier=3):
        hl2 = (df['HIGH'] + df['LOW']) / 2
        df['atr'] = self.atr(df, period)
        df['upperband'] = hl2 + (atr_multiplier * df['atr'])
        df['lowerband'] = hl2 - (atr_multiplier * df['atr'])
        df['in_uptrend'] = True

        for current in range(1, len(df.index)):
            previous = current - 1
            if df['CLOSE'][current] > df['upperband'][previous]:
                df.loc[current, 'in_uptrend'] = True
            elif df['CLOSE'][current] < df['lowerband'][previous]:
                df.loc[current, 'in_uptrend'] = False
            else:
                df.loc[current, 'in_uptrend'] = df.loc[previous, 'in_uptrend']

                if df.loc[current, 'in_uptrend'] and df['lowerband'][current] < df['lowerband'][previous]:
                    df.loc[current, 'lowerband'] = df.loc[previous, 'lowerband']

                if not df.loc[current, 'in_uptrend'] and df['upperband'][current] > df['upperband'][previous]:
                    df.loc[current, 'upperband'] = df.loc[previous, 'upperband']
            
        return df

    def check_buy_signals(self, df):        
        last_row_index = len(df.index) - 1
        previous_row_index = last_row_index - 1
        if not df.loc[previous_row_index, 'in_uptrend'] and df.loc[last_row_index, 'in_uptrend']:
            return True
        return False

    def check_sell_signals(self, df):
        last_row_index = len(df.index) - 1
        previous_row_index = last_row_index - 1
        if df['in_uptrend'][previous_row_index] and not df['in_uptrend'][last_row_index]:
            return True
        return False