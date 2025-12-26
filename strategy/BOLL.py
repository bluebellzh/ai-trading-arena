
from strategy.Strategy import Strategy
from MyTT import MA,REF,ABS,EVERY,HHV,LLV
from libs.MyTA import BETWEEN
import talib as ta

class BOLL(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        period=self.argValue("period",20)
        UPPER, MID, LOWER = ta.BBANDS(df.CLOSE, timeperiod =period)
        if self.argValue("eyzz", False):
            return self._eyzz(UPPER,MID,LOWER,df.CLOSE,df.LOW,df.HIGH,14)
        if self.argValue("kBetweenMidLow",False):
            return self._kBetweenMidLow(MID,LOWER,df.HIGH)
        if self.argValue("priceCrossBBLow", False):
            return self._priceCrossBBLow(df.CLOSE,df.LOW,LOWER)
        return False

    def _kBetweenMidLow(self,MID,LOWER,H):
            # cond=BETWEEN(H,MID,LOWER)
            cond=(H>LOWER) & (H<MID)
            if cond.iloc[-1]:
                return True
            return False

    def _eyzz(self, UPPER, MID, LOWER, CLOSE, L, H, N):
        try:
            MA60=MA(CLOSE, 60)
            F0=REF(UPPER,1)-REF(MID,1)
            F1=ABS(F0)

            F0=REF(MID,1)-REF(LOWER,1)
            F2=ABS(F0)
            
            F0=F1/F2
            F1=F0<1.1
            C0=EVERY(F1,14)

            F0=UPPER>REF(UPPER,1)
            F1=EVERY(F0,2)
            F0=MID>REF(MID,1)
            F2=EVERY(F0,2)
            F0=LOWER<REF(LOWER,1)
            F3=EVERY(F0,2)
            F0=F1&F2
            C1=F0&F3

            F0=HHV(H,N)
            F11=REF(F0,1)
            F2=LLV(L,N)
            F3=REF(F2,1)
            F4=F11-F3
            F0=LLV(L,N)
            F1=REF(F0,1)
            F2=F4/F1
            振幅=F2*100 
            C2=振幅<25

            C3=CLOSE>F11
            
            F0=CLOSE>UPPER
            CX1=REF(CLOSE,1)
            F1=CX1<UPPER
            C4=F0&F1

            MIDX1=REF(MID,1)
            F0=MID>MIDX1
            MA60X1=REF(MA60,1)
            F1=MA60>MA60X1
            C5=F0 & F1

            F0=C0&C1
            F1=F0&C2
            F2=F1&C3
            F3=F2&C4
            EEZZ=F3&C5
            if EEZZ.iloc[-1]:
                return True
            return False
        except IndexError:
            return False

    def _priceCrossBBLow(self, CLOSE, LOW, BBLow):
        condition1 = (LOW < BBLow) & (CLOSE > BBLow)
        if condition1.iloc[-1]:
            return True
        return False
