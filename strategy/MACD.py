import pandas as pd
import talib as ta
from MyTT import LAST, BARSLAST, CROSS, REF, HHV, LLV,IF,EVERY,MAX,MIN,CCI
from strategy.Strategy import Strategy

class MACD(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            CLOSE = df.CLOSE
            # 计算日线MACD
            params=self.argValue("params",[12,26,9])
            macd_diff, macd_dea, macd_bar = ta.MACD(
                CLOSE, fastperiod=params[0], slowperiod=params[1], signalperiod=params[2])
            macd_diff = macd_diff.dropna()
            macd_dea = macd_dea.dropna()
            # 判断MACD 多头
            if self.argValue("barShorter",False):
                return self._barShorter(macd_bar)
            if self.argValue("bullish",False):
                return self._bullish(macd_diff,macd_dea,macd_bar)
            if self.argValue("oneReddot",False):
                return self._oneReddot(macd_bar)
            if self.argValue("doubleCross0",False):
                return self._doubleCross0(macd_diff,macd_dea)
            if self.argValue("goldenCross",False):
                return self._goldCross(macd_diff,macd_dea)
        except IndexError:
            return False
        return False

    def _barShorter(self, macd_bar):
        绿柱=macd_bar>0
        红柱=macd_bar<=0
        LBAR=REF(macd_bar,1)
        BelowZero=self.argValue("BelowZero",False)
        if BelowZero:
            shorter = 红柱 & (macd_bar>LBAR)
        else:
            shorter = 绿柱 & (macd_bar<LBAR)
        持续天数=self.argValue("days",3)
        shorterLast=LAST(shorter,持续天数,0)
        if shorterLast[-1]:
            return True
        return False

    def _bullish(self,macd_diff,macd_dea,macd):
        aboveWater=self.argValue("aboveWater",False)
        if aboveWater:
            cond=(macd_diff>macd_dea) & (macd_dea > 0) & (macd_diff > REF(macd_diff,1))
        else:
            cond=(macd_diff>macd_dea) & (macd_diff > REF(macd_diff,1))
        if cond.iloc[-1]:
            return True
        return False

    def _doubleCross0(self,macd_diff,macd_dea):
        cond10=CROSS(macd_diff,0)
        cond11=CROSS(REF(macd_diff,1),0)
        cond2=CROSS(macd_dea, 0)
        if (cond10[-1] or cond11[-1]) and cond2[-1]:
            return True
        return False

    def _goldCross(self, macd_diff, macd_dea):
        NearZero=self.argValue("NearZero", False)
        BelowZero=self.argValue("BelowZero",False)
        aboveWater=self.argValue("aboveWater",False)
        if macd_diff.iat[-1] > macd_dea.iat[-1] and macd_diff.iat[-2] < macd_dea.iat[-2]:
            if NearZero:
                TT1=HHV(macd_diff,55)
                TT2=LLV(macd_diff,55)
                TT=max(abs(TT1[-1]), abs(TT2[-1]))
                #if abs(macd_diff.iat[-1]) < 0.05 and abs(macd_dea.iat[-1] <0.05) or abs(macd_diff.iat[-1])/TT < 0.13:
                if abs(macd_diff.iat[-1])/TT < 0.13:
                    return True
                # TT11=IF(REF(LLV(macd_diff,55),1) < REF(LLV(macd_diff,8),1),1,0)
                # TT12=IF(TT11,1,0)
                # MM=COUNT(macd_bar<0,15)>=2
                # if TT12[-1] and MM[-1]:
                #     return True
            elif BelowZero:
                if macd_diff.iat[-1] < 0:
                    return True
            elif aboveWater:
                if macd_dea.iloc[-1] > 0:
                    return True
            else:
                return True
        return False

    def _oneReddot(self, macd_bar):
        绿柱=macd_bar>0
        红柱=macd_bar<0
        持续天数=5
        绿柱持续=LAST(绿柱,持续天数,1)
        绿丛中红=绿柱持续 & 红柱
        绿丛中红至今天数=BARSLAST(绿丛中红)
        F=绿丛中红至今天数==1
        绿丛中一点红=F & 绿柱
        if 绿丛中一点红.iloc[-2]:
            return True
        return False

    def _overlay(self,C,H,L,DIF,DEA,MACD_BAR):
        ind=self.argValue("overlay",None)
        N=300
        DIFH=HHV(DIF,N)
        DEAH=HHV(DEA,N)
        MACDH=HHV(MACD_BAR,N)
        DIFL=LLV(DIF,N)
        DEAL=LLV(DEA,N)
        MACDL=LLV(MACD_BAR,N)
        MACDMAX=MAX(DIFH,MAX(DEAH,MACDH))
        MACDMIN=MIN(DIFL,MIN(DEAL,MACDL))
        MACD_M1=(MACDMAX+MACDMIN)/2
        MACD_A1=(MACDMAX-MACDMIN)
        if ind=="cci":
            cci=CCI(C,H,L,14)
            CCIMAX=HHV(cci,N)
            CCIMIN=LLV(cci,N)
            CCI_M1=(CCIMAX+CCIMIN)/2
            CCI_A1=(CCIMAX-CCIMIN)
            NEW_BASE=(0-MACD_M1)*CCI_A1/MACD_A1+CCI_M1
            CCI_NEW=cci-NEW_BASE
            cci_cond=CROSS(CCI_NEW,0)
            if cci_cond[-1]:
                return True
        return False