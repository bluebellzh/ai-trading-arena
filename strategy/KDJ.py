from strategy.Strategy import Strategy
from MyTT import SMA, EMA, REF, MA, MAX, ABS, AVEDEV, CROSS, LLV, HHV
import numpy as np

#89,9,12 超级KDJ 弧形底+RSI
#https://www.youtube.com/watch?v=_RyGUiwHPTQ
class KDJ(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        K,D,J=self.JVal(df, info)
        if self.argValue("KCross50", False):
            return self._KCross50(K,D)
        if self.argValue("KDCross",False):
            return self._KDCross(K,D)
        if self.argValue("KDCrossDLT50",False):
            return self._KDCrossDLT50(K,D)
        if self.argValue("printPrevKD80", False):
            return self._printPrevKD80(df,K,D)
        if self.argValue("JCross",None) is not None:
            return self._JCross(J,self.argValue("JCross"))
        if self.argValue("KDJLong",False):
            return self._KDJLong(K,D,J)
        if self.argValue("KLess",False):
            return self._KLess(K)
        return False

    def findSell(self, df, info):
        _,_,J=self.JVal(df, info)
        AB= CROSS(100, J)
        if  AB.size > 0 and AB[-1]:
            return True
        return False

    def transactions(self, df, info):
        _,_,J=self.JVal(df, info)
        Buy=CROSS(J, 0)
        Sell=CROSS(100, J)
        return Buy, Sell

    def JVal(self, df, info):
        params=self.argValue("params",[9,3,3])
        CLOSE = df.CLOSE
        LOW = df.LOW
        HIGH = df.HIGH
        with np.errstate(divide='ignore',invalid='ignore'):
            RSV=(CLOSE-LLV(LOW,params[0]))/(HHV(HIGH,params[0])-LLV(LOW,params[0]))*100
            K=SMA(RSV,params[1],1)
            D=SMA(K,params[2],1)
            J=3*K-2*D
            return K,D,J

    def _JCross(self,J, val):
        AB= CROSS(J, val)
        if  AB.size > 0 and AB[-1]:
            return True
        return False
        
    def _KCross50(self, K, D):
        cond=CROSS(K,50)
        if cond[-1] and K[-1] > D[-1]:
            return True
        return False

    def _KDCross(self, K, D):
        cond = CROSS(K, D)
        if cond[-1]:
            return True
        return False

    def _KDJLong(self, K, D, J):
        cond = (J>K) & (K >D)
        if cond[-1]:
            return True
        return False

    def _KLess(self, K):
        val=self.argValue("threshold",80)
        cond = K < val
        if cond[-1]:
            return True
        return False

    def _KDCrossDLT50(self, K, D):
        # 弱势抄底信号条件
        weak_bottom_signal = CROSS(K, D) & (REF(D, 1) < D) & (D < 50)

        # 返回是否符合弱势抄底条件
        if weak_bottom_signal[-1]:
            return True
        return False

    def _printPrevKD80(self, df, K,D):
        from datetime import datetime
        maxd = 0
        sz = len(K)
        PreviousIndex80 = -sz -1
        Index80 = PreviousIndex80
        Last80 = PreviousIndex80
        maxd_begin = -sz
        maxd_end = -1
        for i in range(sz,1,-1):
            if  K[-i]>=80 and D[-i]>=80:
                #print(df.iloc[-i].date)
                Index80 = -i
                if Index80 - PreviousIndex80 > 1:
                    ed=datetime.strptime(df.iloc[-i].date, "%Y-%m-%d").date()
                    bd=datetime.strptime(df.iloc[max(-sz, Last80)].date, "%Y-%m-%d").date()
                    difference = ed - bd
                    diffDays = difference.days
                    if diffDays > maxd:
                        maxd = diffDays
                        maxd_begin = Last80
                        maxd_end = Index80
                PreviousIndex80 = Index80
            else:
                Last80 = PreviousIndex80
        if Last80 < -1 and Index80 < -1:
                ed=datetime.strptime(df.iloc[-i].date, "%Y-%m-%d").date()
                bd=datetime.strptime(df.iloc[max(-sz, Last80)].date, "%Y-%m-%d").date()
                difference = ed - bd         
                diffDays = difference.days
                if diffDays > maxd:
                    maxd = diffDays
                    maxd_begin = Last80
                    maxd_end = -1

        print(F"\nMax KD80 duration {maxd} : {df.iloc[maxd_begin].date} - {df.iloc[maxd_end].date}")
        return False
