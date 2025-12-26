import pandas as pd
import talib
import math
import numpy as np
from MyTT import EVERY, REF,MA,HHV,LLV,BARSLAST
from strategy.Strategy import Strategy

class XTHP(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            P=5
            if self.args is not None and isinstance(self.args, int) or isinstance(self.args, float):
                P=self.args
            PP=P/100.0
            C=df.CLOSE
            H=df.HIGH
            L=df.LOW
            O=df.OPEN
            VOL=df.VOL

            N=20
            MAN=MA(C,N)
            MAN1=REF(MAN,1)
            最高价=REF(HHV(H,N),1)
            最低价=REF(LLV(L,N),1)
            上差值百分比=(最高价-MAN1)/MAN1
            下差值百分比=(MAN1-最低价)/MAN1
            C1=(上差值百分比<PP) & (下差值百分比<PP)
            if C1[-1]:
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