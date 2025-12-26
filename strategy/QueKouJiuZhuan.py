import pandas as pd
import talib as ta
from strategy.Strategy import Strategy
from MyTT import MAX, ABS, REF, EMA, SMA, MA, LLV, HHV, CROSS

# 建仓信号

class QueKouJiuZhuan(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            CLOSE = df.CLOSE
            OPEN = df.OPEN
            LOW = df.LOW
            HIGH = df.HIGH

            VAR1 = LLV(LOW, 21)
            VAR2 = HHV(HIGH, 21)
            AK1 = EMA((((CLOSE - VAR1) / (VAR2 - VAR1)) * 100), 5)
            AK = EMA((((CLOSE - VAR1) / (VAR2 - VAR1)) * 50), 13)
            AB = CROSS(AK1, AK)

            # 判断金叉
            if AB[-1]:
                return True
        except IndexError:
            return False
        return False

    def findSell(self, df, info):
        CLOSE = df.CLOSE
        A1AA=10
        VAR6=REF(CLOSE,1)
        VAR7=SMA(MAX(CLOSE-VAR6,0),6,1)/SMA(ABS(CLOSE-VAR6),6,1)*100
        AB=CROSS(82,VAR7)
        if AB[-1]:
            return True
        return False
