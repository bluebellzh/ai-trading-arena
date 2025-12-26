from strategy.Strategy import Strategy
from MyTT import SMA, EMA, REF, MA, MAX, ABS, AVEDEV, CROSS, LLV, HHV, WMA
from libs.MyTA import LAST
import numpy as np

class DKW(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        C = df.CLOSE
        O = df.OPEN
        H = df.HIGH
        L = df.LOW
        X_1=(3*C+L+O+H)/6
        B=WMA(X_1,20)
        D=MA(B,15)

        if self.argValue("jlhl", False): #锦鲤化龙
            return self._jlhl(B,D,C,H,L)

        if self.argValue("jlzt", False): #见龙在田
            return self._jlzt(B,D,C,O)

        cross=self.argValue("cross", False)
        crossDown=self.argValue("crossDown", False)
        bullish=self.argValue("bullish",False)
        bearish=self.argValue("bearish",False)
        COND1=B>D

        if cross:
            COND0=REF(B,1) < REF(D,1)
            COND=COND0 & COND1
            if  COND[-1]:
                return True
        if crossDown:
            COND3=D>B
            COND4=REF(D,1) < REF(B,1)
            COND=COND3 & COND4
            if  COND[-1]:
                return True

        if bullish:
            if  (COND1[-1] or B[-1]>0 and np.isnan(D[-1])) and (C.iloc[-1]>B[-1]):
                return True
        elif bearish:
            COND2=D>B
            if  (COND2[-1] or D[-1]>0 and np.isnan(B[-1])) and (C.iloc[-1]>D[-1]):
                return True

        return False

    def _jlhl(self,B,D,C,H,L):
        空方飘带小于阴线振幅=(REF(H,1)-REF(L,1))>(REF(D,1)-REF(B,1))

        N=3
        空方收窄N天=np.array(LAST(空方飘带小于阴线振幅,N,1))
        F1=REF(C,2)>REF(C,1)
        F2=REF(D,1)>REF(B,1)
        前日空方飘带阴线=F1 & F2
        前日空方飘带阴线=前日空方飘带阴线 & 空方收窄N天

        #收窄比例=4
        # 空方收窄=((REF(D,1)-REF(B,1))/REF(B,1))*100<收窄比例 | 空方飘带小于阴线振幅
        # F1=REF(C,2)>REF(C,1)
        # F2=REF(D,1)>REF(B,1)
        # 前日空方飘带阴线=F1 & F2
        # 前日空方飘带阴线=前日空方飘带阴线 & 空方收窄

        F31=CROSS(B,D)
        F32=C>REF(H,1)
        F3=F31 & F32
        飘带转多站上前日阴线=F3 & 前日空方飘带阴线
        F4=REF(飘带转多站上前日阴线,1)
        F4[0]=False
        #inds=np.where(np.isnan(F4))
        #F4[inds]=np.take(False,inds[1])
        #F51=np.nan_to_num(F4)
        #F51=np.where[np.isnan(F4),False, F4]
        F5= np.invert(F4)
        buy = 飘带转多站上前日阴线 & F5
        if  buy.size > 0 and buy.iloc[-1]:
            return True
        return False

    def _jlzt(self,B,D,C,O):
        MA60=MA(C,60)

        空方=D>B
        C1=REF(C,1)
        昨BD以下=(C1<B) & (C1<D)
        今BD以上=(C>B) & (C>D)

        真阳=C>REF(C,1) & (C>O)
        上涨阈值=4
        上涨幅度=((C-C1)/C1)*100
        大阳=(上涨幅度>=上涨阈值) & 真阳
        见龙在田=空方 & 昨BD以下 & 今BD以上 & 大阳 & (MA60==LLV(MA60,21))

        if  见龙在田.iloc[-1]:
            return True
        return False
