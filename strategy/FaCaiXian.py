import pandas as pd
import talib
import math
#from libs.MyTA import HMA
from MyTT import EVERY, REF, MAX, CROSS
from strategy.Strategy import Strategy
import numpy as np
# 发财线，腾飞阳：
class FaCaiXian(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            C = df.CLOSE
            O = df.OPEN

            params=self.argValue("params",[21,88])
            if not isinstance(params, list) and len(params) < 2:
                print("argument must be a list with at least 2 integers, for example [21,88]")
                return False
            if len(df) < params[1]:
                print(F"df size is less than {params[1]}")
                return False
            HMA88 = self.hma(df, info, params[1])
            HMA21 = self.hma(df, info, params[0])

            if self.argValue("TFY", False):
                return self._TFY(C,O,HMA21,HMA88)
            if self.argValue("cross"):
                return self._cross(HMA21,HMA88)
        except IndexError:
            return False
        return False

    def findSell(self, df, info):
        try:
            hma8 = self.hma(df, info, 8)
            hma21 = self.hma(df, info, 21)
            # 判断UP
            F = CROSS(hma21, hma8)[-1]
            if hma8.iloc[-1]<hma21.iloc[-1] and hma8.iloc[-2]>=hma21.iloc[-2]:
                return True
        except IndexError:
            return False

    def hma(self, df, info, N):
        CLOSE = df.CLOSE
        # 计算发财线
        mid = talib.WMA(CLOSE, N/2)
        wma = talib.WMA(CLOSE, N)
        temp = 2*mid - wma
        hma = talib.WMA(temp, int(math.sqrt(N)))
        return hma
    
    def _TFY(self, C, O, HMA21, HMA88):
        C1=REF(C,1)

        C1_HMA21=C1<REF(HMA21,1)
        C1_HMA21_3D=EVERY(C1_HMA21,3)

        大阳线=(C/C1>1.05) & (C>O)

        宽松腾飞阳0=(EVERY(REF(C,2)<REF(HMA21,2),3) | EVERY(REF(HMA88,1)<REF(HMA88,2),3)) & (C>MAX(HMA21,HMA88)) & 大阳线
        宽松腾飞阳1=REF(宽松腾飞阳0,1)
        宽松腾飞阳N1=np.logical_not(宽松腾飞阳1)
        宽松腾飞阳=宽松腾飞阳0 & 宽松腾飞阳N1
        if 宽松腾飞阳.iloc[-1]:
            return True

        C1=REF(C,1)
        C1_HMA21=C1<REF(HMA21,1)
        C1_HMA21_3D=EVERY(C1_HMA21,3)
        严格腾飞阳=C1_HMA21_3D & (HMA21<HMA88) & (O<HMA21) & (C>HMA88) & 大阳线

        if 严格腾飞阳.iloc[-1]:
            return True
        return False

    def _cross(self,hma1,hma2):
        if hma1.iloc[-1]>hma2.iloc[-1] and hma1.iloc[-2]<=hma2.iloc[-2]:
            return True
        return False  