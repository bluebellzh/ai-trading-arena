import pandas as pd
import talib
import math
import numpy as np
from MyTT import EVERY, REF,MA,HHV,LLV,BARSLAST
from strategy.Strategy import Strategy

class XTHPTP(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            C=df.CLOSE
            H=df.HIGH
            L=df.LOW
            O=df.OPEN
            VOL=df.VOL

            P=self.argValue("percentage", 10)
            PP=P/100.0
            N=self.argValue("period",20)

            if self.argValue("compareMA",False):
                return self._compareMA(C,H,L,O,VOL,PP,N)
            #MAN=MA(C,N)
            #MAN1=REF(MAN,1)
            最高价=REF(HHV(H,N),1)
            最低价=REF(LLV(L,N),1)
            # 上差值百分比=(最高价-MAN1)/MAN1
            # 下差值百分比=(MAN1-最低价)/MAN1
            # C1=(上差值百分比<PP) & (下差值百分比<PP)
            C1=((最高价-最低价)/最低价)<PP
            #C2=(C>O) & (C/REF(C,1)>1.04) & (VOL/REF(VOL,1)>1.5)
            #C3=(H==HHV(H,(N+1)))
            #C4=REF(MAN,1)/REF(MAN,N)<=1.05

            if C1[-1]:
                C2=C>最高价[-1]
                if C2.iloc[-1]:
                    return True
            #箱体横盘突破=C1 & C2 & C3 & C4

            # 箱体横盘突破=C1
            # AA=BARSLAST(箱体横盘突破)
            # BB=(AA>1) & (AA<=3) & (C>REF(H,AA[-1]))
            # BB1=REF(BB,1)
            # BB1N=np.logical_not(BB1)
            # TP=BB & BB1N
            # if TP.iloc[-1]:
            #     return True

        except IndexError:
            return False

        return False

    def _compareMA(self, C,H,L,O,VOL,PP,N):
        try:
            ma=MA(C, N)
            最高价比=(HHV(H,N)-ma)/ma
            最低价比=(ma-LLV(L,N))/ma
            XT=(REF(最高价比,1)<PP) & (REF(最低价比,1) < PP)
            新高=(H>=HHV(H,N))
            TP=(VOL/REF(VOL,1)>1.5) & XT & 新高

            if TP.iloc[-1]:
                return True

        except IndexError:
            return False

        return False

'''
{
箱体横盘突破：
1. 股价箱体横盘（10天内振幅<20%);
2. 放量大阳突破箱体上沿；
3. 机构资金上穿生命线；（这个条件自己用六彩神龙红柱上穿紫色均线来判断）
4. 三日内突破大阳高点进场。

该指标内N的取值建议为10,21或30，甚至60。10天稍显太短
}

N:=10;
MAN:MA(C,N),COLORFF6060;

最高价:=REF(HHV(H,N),1); {过去10日最高价}
最低价:=REF(LLV(L,N),1); {过去10日最低价}
上差值百分比:=(最高价-REF(MAN,1))/REF(MAN,1); {过去N日最高价和过去N日平均价的差值百分比}
下差值百分比:=(REF(MAN,1)-最低价)/REF(MAN,1); {过去N日最低价和过去N日平均价的差值百分比}
C1:=上差值百分比<0.10 AND 下差值百分比<0.10; {上下差值百分比皆小于0.10，即过去10日内振幅<20%}
C2:=C>O AND C/REF(C,1)>1.04 AND VOL/REF(VOL,1)>1.5; {今日收阳，股价上涨4%以上，且成交量是昨日成交量的1.5倍}
C3:=H=HHV(H,(N+1)); {今日最高价是过去11日最高价}

箱体横盘突破:=C1 AND C2 AND C3;

STICKLINE(箱体横盘突破,O,C,0.35,0),COLORWHITE;

AA:=BARSLAST(箱体横盘突破);
BB:=AA>1 AND AA<=3 AND C>REF(H,AA);
DRAWTEXT(BB AND NOT(REF(BB,1)),L*0.98,'破'),COLORWHITE;

'''