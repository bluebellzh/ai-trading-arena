from strategy.Strategy import Strategy
from MyTT import REF, BARSLASTCOUNT, BARSLAST

class TD(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        CLOSE = df.CLOSE
        p=self.argValue("params",[4,9])
        val = self.argValue("bullish",None)
        if val is not None: # e.g. 牛1
            return self._bullish(CLOSE,p[0],val)
        if self.argValue("daNiuYouXing",False):
            return self._daNiuYouXing(CLOSE,df.OPEN,p[0],df.VOL)

        B1=CLOSE<REF(CLOSE,p[0])
        NT0=BARSLASTCOUNT(B1)
        TJ21=(NT0==p[1])
        if self.argValue("jhny",False):
            return self._jhny(TJ21,CLOSE)
        if NT0[-1]==p[1]:
            return True
        return False

    def _bullish(self, C, s,val):
        try:
            A1=C>REF(C,s)
            NT=BARSLASTCOUNT(A1)
            BB= (NT==val) & A1
            if BB.iloc[-1]:
                return True
        except IndexError:
            return False
        return False

    def _daNiuYouXing(self, C, O, s, VOL):
        try:
            A1=C>REF(C,s)
            NT=BARSLASTCOUNT(A1)
            DOUBLE_VOL=VOL>REF(VOL,1)*1.9
            YANG=C>REF(C,1)
            YANG1=C>O
            NIU=NT>=1
            COND=DOUBLE_VOL & YANG & YANG1 & NIU

            if COND.iloc[-1]:
                return True
        except IndexError:
            return False
        return False

    def _jhny(self, TJ21, C):
        try:
            #TJ23=ISLASTBAR AND BETWEEN(NT0,0,8);
            # A1判断收盘价是否高于4日前收盘价
            #A1 = CLOSE > CLOSE.shift(4)
            #AY1=(BACKSET(TJ21>0,9) OR BACKSET(TJ23>0,NT0))*NT0;
            A1=C>REF(C,4)

            # NT统计A1连续出现的天数
            #NT = A1.groupby((A1 != A1.shift()).cumsum()).cumsum()
            NT=BARSLASTCOUNT(A1)

            # BB判断触发条件
            N = 10
            # BB = (NT0.shift(1) == 9) & (NT0.shift(1) >= 1) & (
            #     NT0.shift(1) <= N) & (NT == 1) & (CLOSE > CLOSE.shift(4))

            BB=(BARSLAST(TJ21)>=1) & (BARSLAST(TJ21)<=N) & (NT==1) & A1

            if BB.iloc[-1]:
                return True
        except IndexError:
            return False
        return False
   
    def findSell(self, df, info):
        CLOSE = df.CLOSE
        p=self.argValue("params",[4,9])        
        B1=CLOSE>REF(CLOSE,p[0])
        NT0=BARSLASTCOUNT(B1)
        if NT0[-1]==p[1]:
            return True
        return False
