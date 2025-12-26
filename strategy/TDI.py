from strategy.Strategy import Strategy
from MyTT import SMA, EMA, RSI, REF, MA, MAX, ABS

class TDI(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        CLOSE = df.CLOSE
        m = 14
        n1 = 34
        n2 = 7
        lc = REF(CLOSE, 1)
        rsi=SMA(MAX(CLOSE-lc,0),m,1)/SMA(ABS(CLOSE-lc),m,1)*100
        ma2=MA(rsi, n2)
        trend=MA(rsi,n1)
        cond=ma2>=REF(ma2,1)
        if cond[-1] and ma2[-1] < trend[-1]:
             return True
        return False