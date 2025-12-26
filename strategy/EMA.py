import pandas as pd
import talib as ta
import numpy as np
from MyTT import EMA as EXPMA,CROSS
from strategy.Strategy import Strategy

class EMA(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        if self.argValue("gding",False):
            return self._gding(df)
        if self.argValue("cd5", False):
            return self._cd5(df)
        try:
            CLOSE = df.CLOSE
            if self.args is not None and isinstance(self.args, int):
                maval = EXPMA(CLOSE, self.args)
                condition1 = CLOSE > maval

                if condition1.iloc[-1]:
                    return True
            else: 
                cross=self.argValue("cross", False)
                if cross is not None:
                    d=[120,259]
                    if isinstance(cross, list):
                        if len(cross) > 0 and isinstance(cross[0], int):
                            d=cross
                    ema = [0] * len(d)
                    for i in range(0,len(d)):
                        ema[i] = EXPMA(CLOSE, d[i])
                    if len(d) < 2:
                        return False
                    condition = CROSS(ema[0], ema[1])
                    if len(d) > 2:
                        for i in range(1,len(d)-1):
                            condition = condition & CROSS(ema[i][-1], ema[i+1][-1])
                    if condition[-1]:
                        return True
        except IndexError:
            return False
        except Exception as ex:
            from libs.util import log_exception
            log_exception(e=ex)

        return False

    def _cd5(self, df):
        #https://discord.com/channels/898763842992095262/964102962383306802/1288191370581770250
        #credit to Koala
        try:
            low_price = df['LOW'].values  # 当日最低价
            high_price = df['HIGH'].values  # 当日最高价
            close_price = df['CLOSE'].values  # 当日收盘价

            if len(close_price) < 2:
                raise ValueError("Data length is too short to calculate golden cross.")

            # 计算D1、D2和D3
            D1 = (close_price + low_price + high_price) / 3
            D2 = pd.Series(D1).ewm(span=6, adjust=False).mean().values
            D3 = pd.Series(D2).ewm(span=5, adjust=False).mean().values

            # 判断金叉条件
            golden_cross_cond = (D2 > D3) & (np.roll(D2, 1) <= np.roll(D3, 1))

            return golden_cross_cond[-1]

        except KeyError as e:
            print(f"KeyError: {e}")
            return False
        except Exception as e:
            print(f"An error occurred: {e}")
            return False

    def _gding(self, df):
        D1=(df.CLOSE+df.LOW+df.HIGH)/3
        D2=EXPMA(D1,6)
        D3=EXPMA(D2,5)
        BBUY=CROSS(D2,D3)
        if BBUY[-1]:
            return True
        return False
