import pandas as pd
import talib as ta
from MyTT import MA as ma, CROSS,MAX, EVERY, MIN, REF,BARSLAST,HHV,LLV
from strategy.Strategy import Strategy
from libs.MyTA import slope,BETWEEN
import numpy as np

class MA(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            CLOSE = df.CLOSE
            d=self.argValue("params",[5,10,20,30])
            mavals = []

            biase=self.argValue("biasCross", False)
            biaseLess=self.argValue("biasLess", False)
            if biase or biaseLess:
                threshold=0-self.argValue("threshHold",-7)
                biases = []  # cross -7
            #calculate MA
            for i in range(0,len(d)):
                tmp=ma(CLOSE, d[i])
                mavals.append(tmp)
                if biase:
                    biases.append(((CLOSE-tmp)/tmp)*100)
            if biase:
                #cond=CROSS(biases[len(biases)-1],-7)
                if biases[-1].iloc[-2]<threshold and biases[-1].iloc[-1]>threshold:
                #if cond[-1]:
                    return True
                return False
            if biaseLess:
                if biases[-1].iloc[-1]<threshold:
                    return True
                return False
            if self.argValue("angleGreater", -1) > 0:
                return self._angleGreater(CLOSE, mavals, self.argValue("angleGreater", 45))
            if self.argValue("priceGreater",False):
                return self._priceGreater(CLOSE,mavals)
            if self.argValue("priceCross",False):
                return self._priceCross(df.OPEN, CLOSE,df.HIGH,df.LOW,mavals)
            if self.argValue("cross",False):
                return self._maCross(mavals)
            if self.argValue("cross520",False):
                return self._maCross520(mavals,CLOSE, df.OPEN, df.VOL)
            if self.argValue("bullish",False):
                return self._bullish(mavals)
            if self.argValue("goldTriangle",False):
                return self._goldTriangle(mavals)
            if self.argValue("kaiHua",False):
                return self._kaiHua(mavals)
            if self.argValue("oneKStand", False):
                return self._oneKStand(mavals, CLOSE)
            if self.argValue("oneKCross", False):
                return self._oneKCross(mavals, CLOSE, df.OPEN)
            if self.argValue("oneKCrossV2", False):
                return self._oneKCrossV2(mavals, CLOSE, df.OPEN)
            if self.argValue("longHuiTou", False):
                return self._longHuiTou(mavals,CLOSE,df.OPEN)
            if self.argValue("upward",False):
                return self._maUpward(mavals)
            return False  
        except IndexError:
            return False

    def _angleGreater(self,CLOSE,mavals,degree):
        condition = [True]*len(CLOSE)
        for item in mavals:
            A=(np.arctan((item/REF(item,1)-1)*100)*180)/3.1416>=degree
            condition=condition & EVERY(A,2)
            #condition2 = slope(item)
        if condition[-1]:
            return True
        return False
 
    def _priceGreater(self,CLOSE,mavals):
        condition = [True]*len(CLOSE)
        for item in mavals:
            condition=condition & (CLOSE>item)
            #condition2 = slope(item)
        if condition.iloc[-1]:
            return True
        return False

    def _priceCross(self, OPEN,CLOSE, HIGH,LOW, mavals):
        # condition1 = [True]*len(CLOSE)
        # condition2 = [True]*len(CLOSE)
        # for item in mavals:
        #     condition1 = condition1 & (CLOSE > item)
        #     condition2 = condition2 & (LOW < item)
        # if condition1.iloc[-1] and condition2.iloc[-1]:
        #     return True
        days=self.argValue("days",1)
        condition1 = [True]*len(CLOSE)
        #condition2 = [True]*len(CLOSE)
        for item in mavals:
            condition1 = condition1 & EVERY((LOW < item) & (CLOSE > item), days)
            #condition2 = condition2 & (LOW < item)
        after=self.argValue("negativeBuyAfter",0)
        if after>0: # 上窜均线后，after 天之内，收盘价高于均线。并且今天收阴
            if condition1[-(after+1)]:
                condition2 = [True]*len(CLOSE)
                for item in mavals:
                    condition2 = condition2 & EVERY(CLOSE > item, after)
                if condition2[-1] and CLOSE.iloc[-1]<OPEN.iloc[-1]:
                    #TJ3=HHV(CLOSE,after+1)/LLV(CLOSE,after+1)<1.05
                    TJ3=HHV(HIGH,after+1)/LLV(LOW,after+1)<1.05
                    if TJ3[-1]:
                        return True
        elif condition1[-1]:
            return True
        return False

    def _maCross(self,mavals):
        if len(mavals) < 2:
            return False
        condition = CROSS(mavals[0], mavals[1])
        if len(mavals) > 2:
            for i in range(1,len(mavals)-1):
                condition = condition & CROSS(mavals[i][-1], mavals[i+1][-1])
        if condition[-1]:
            return True

    def _maUpward(self,mavals):
        if len(mavals) < 1:
            return False
        sl=slope(mavals[0])
        condition = sl>0
        if len(mavals) > 1:
            for i in range(1,len(mavals)):
                sl=slope(mavals[1])
                condition = condition and (sl>0)
        if condition:
            return True

    def _maCross520(self,mavals,C,O,V):
        #昨日520金叉，今日放量（1.5倍）阳线或者收盘价大于金叉日收盘价; MA20向上
        if len(mavals) < 2:
            return False
        condition = CROSS(mavals[0], mavals[1])
        if len(mavals) > 2:
            for i in range(1,len(mavals)-1):
                condition = condition & CROSS(mavals[i][-1], mavals[i+1][-1])
        if condition[-2]:
            C1=REF(C,1)
            P0=mavals[1][-1]>mavals[1][-2]
            p1=C>C1
            p=C>O
            if V.iloc[-1]>V.iloc[-2] and P0:
                if p.iloc[-1]:
                    return True
                elif p1.iloc[-1]:
                    return True
        return False

    def _oneKStand(self, mavals, CLOSE):
        condition1 = [True]*len(CLOSE)
        condition2 = [True]*len(CLOSE)
        for item in mavals:
            condition1 = condition1 & (CLOSE>item)
            condition2 = condition2 & (CLOSE<item)

        if condition1.iloc[-1] and condition2.iloc[-2]:
            return True
        return False

    def _longHuiTou(self, mavals, CLOSE, OPEN):
        if len(mavals) < 3:
            return False
        H1,L1=self._maRange(mavals)
        cond1=(OPEN>H1) & (CLOSE<L1)
        cond2=(OPEN<L1) & (CLOSE>H1)
        cond=REF(cond1,1) & cond2
        if cond.iloc[-1]:
            return True
        return False

    def _oneKCross(self, mavals, CLOSE, OPEN):
        if len(mavals) < 2:
            return False
        YCX=mavals[0]>=REF(mavals[0],1)
        H1,L1=self._maRange(mavals)
        cond=(H1<CLOSE) & (OPEN<L1) & YCX & (mavals[-1]>=REF(mavals[-1],1))
        if cond.iloc[-1]:
            return True
        return False

    def _oneKCrossV2(self, mavals, CLOSE, OPEN):
        if len(mavals) < 2:
            return False
        YX=CLOSE>OPEN
        C5=BETWEEN(mavals[0],CLOSE,OPEN)
        C10=BETWEEN(mavals[1],CLOSE,OPEN)
        cond=YX & C5 & C10
        if len(mavals)>2:
            for i in range(2,len(mavals)):
                C20=BETWEEN(mavals[i],CLOSE,OPEN)
                cond=cond & C20
        if cond.iloc[-1]:
            return True
        return False

    def _bullish(self, mavals):
        cond1=mavals[0]>mavals[1]
        for i in range(1,len(mavals)-1):
            cond1 = cond1 & (mavals[i]>mavals[i+1])
        days=self.argValue("days", 1)
        cond=EVERY(cond1,days)
        if cond[-1]:
            return True
        return False

    # def _maLong(self, mavals):
    #     condition1 = [True]*len(mavals)
    #     condition2 = [True]*len(mavals)
    #     for i in range(0,len(mavals)):
    #         condition1 = condition1 and (mavals[i][-1] > mavals[i+1][-1])
    #         condition2 = condition2 and (mavals[i][-2] > mavals[i+1][-2])

    #     condition2 = ~condition2

    #     if condition1 and condition2:
    #         return True
    #     return False

    def _goldTriangle(self, mavals):
        if len(mavals) != 3:
            return False
        moving_average_5=mavals[0][-1]
        moving_average_10=mavals[1][-1]
        moving_average_20=mavals[2][-1]
        try:
            moving_average_10_1past=mavals[1][-2]
            moving_average_20_1past=mavals[2][-2]
        except Exception:
            moving_average_10_1past=0
            moving_average_20_1past=0

        if(moving_average_5>moving_average_10):
            cond1=True
        else:
            cond1=False

        if(moving_average_10>moving_average_20):
            cond2=True
        else:
            cond2=False

        if(moving_average_10_1past<moving_average_20_1past):
            cond3=True
        else:
            cond3=False

        if(cond1 and cond2 and cond3):
            return True
        return False

    def _kaiHua(self, mavals):
        if len(mavals) < 3:
            return False
        max,min=self._maRange(mavals)
        sticky=(max/min)<1.005
        S = slice(-7, -2)
        if all(sticky[S]) and not sticky[-1] and mavals[0][-1]>mavals[0][-2]:
            return True
        return False
    
    def _maRange(self, mavals):
        Y1=MAX(mavals[0],mavals[1])
        Y2=MIN(mavals[0],mavals[1])
        if len(mavals)>2:
            for i in range(2,len(mavals)):
                Y1=MAX(Y1,mavals[i])
                Y2=MIN(Y2,mavals[i])
        return Y1, Y2 