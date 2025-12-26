from strategy.Strategy import Strategy
from MyTT import MIN,EMA, REF, MA, MAX, ABS, AVEDEV, CROSS, LLV, HHV,BARSLASTCOUNT,ATR
import numpy as np

class SXKH(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        if len(df) < 7:
            return False
        C = df.CLOSE
        L = df.LOW
        H = df.HIGH
        V = df.VOL

        E3=EMA(C,3)
        E15=EMA(C,15)
        E30=EMA(C,30)
        E60=EMA(C,60)

        最小值=MIN(MIN(MIN(E3,E15),E30),E60)
        最大值=MAX(MAX(MAX(E3,E15),E30),E60)
        差=ABS(最大值-最小值)
        收敛=差<=REF(差,1)
        连续收敛天数=BARSLASTCOUNT(收敛)

        TR=ATR(C,H,L)
        MTR=MA(TR, int(连续收敛天数[-1]))
        收敛到位=差<=MTR

        三向下=E3<=REF(E3,1)
        十五向下=E15<=REF(E15,1)
        三十向下=E30<=REF(E30,1)
        六十向下=E60<=REF(E60,1)

        三向上=E3>=REF(E3,1)
        十五向上=E15>=REF(E15,1)
        三十向上=E30>=REF(E30,1)
        六十向上=E60>=REF(E60,1)

        # 昨有下=REF(三向下,1) | REF(十五向下,1) | REF(三十向下,1) | REF(六十向下,1)
        昨有下=三向下[-2] or 十五向下[-2] or 三十向下[-2] or 六十向下[-2]
        if not 昨有下:
            return False
        今都上=三向上 & 十五向上 & 三十向上 & 六十向上
        # 大多头=E60<=MIN(MIN(E3,E15),E30)
        # 多头=E60<=E3
        三線開花=收敛到位 & 今都上
        if 三線開花[-1]:
            return True

        return False

    def findSell(self, df, info):
        return False
