from MyTT import REF, LLV, HHV, LLV, SMA, AVEDEV, MA, BARSLAST
from libs.troughbars import TROUGHBARS
from libs.zig import ZIG
from libs.MyTA import REFV
import numpy as np
from strategy.Strategy import Strategy

class HMYQ(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            # 向量化计算指标
            O = df.OPEN
            C = df.CLOSE
            H = df.HIGH
            L = df.LOW
            VOL = df.VOL

            N=30
            MAN=MA(C,N)
            MAN1=REF(MAN,1)
            最高价=REF(HHV(H,N),1)
            最低价=REF(LLV(L,N),1)
            上差值百分比=(最高价-MAN1)*100/MAN1
            下差值百分比=(MAN1-最低价)*100/MAN1
            C1=(上差值百分比<10) & (下差值百分比<10)
            C2=(C>O) & (C/REF(C,1)>1.04) & (VOL/REF(VOL,1)>2)
            C3=H==HHV(H,N+1)

            COND=C1 & C2 & C3
            AA=BARSLAST(COND)
            # BB=(AA>=1) & (AA<=5) & (C>REFV(H,AA)) & (VOL<REFV(VOL,AA))
            # BB1=REF(BB,1)
            # NBB1=np.logical_not(BB1)
            # BBFinal=BB & NBB1
            # if BBFinal.iloc[-1]:
            #     return True
            CC=(AA>=1) & (AA<=5) & (C>REFV(H,AA))
            CC1=REF(CC,1)
            NCC1=np.logical_not(CC1)
            CCFinal=CC & NCC1
            if CCFinal.iloc[-1]:
                return True
        except IndexError:
            return False
        return False

'''
{
回马一枪：
1. 股价箱体横盘（N日内振幅<20%); （这个条件10天稍嫌太短。建议使用21或者30，甚至60）
2. 倍量阳K线突破箱体上沿；
3. 五日内缩量突破倍量阳高点进场，以倍量阳K线的最低价为止损。
神龙摆尾
3. 机构资金上穿生命线
4. 突破大阳高点进场

N: 30, 100, 1
}

MAN:MA(C,N),COLORFF6060;

最高价:=REF(HHV(H,N),1); {过去N日最高价}
最低价:=REF(LLV(L,N),1); {过去N日最低价}
上差值百分比:=(最高价-REF(MAN,1))*100/REF(MAN,1); {过去N日最高价和过去N日平均价的差值百分比}
下差值百分比:=(REF(MAN,1)-最低价)*100/REF(MAN,1); {过去N日最低价和过去N日平均价的差值百分比}
C1:=上差值百分比<10 AND 下差值百分比<10; {上下差值百分比皆小于10%，即过去N日内振幅<20%}
C2:=C>O AND C/REF(C,1)>1.04 AND VOL/REF(VOL,1)>2; {今日收阳，股价上涨4%以上，且成交量是昨日成交量的2倍以上}
C3:=H=HHV(H,N+1); {今日最高价是过去N+1日最高价}

COND:=C1 AND C2 AND C3;

STICKLINE(COND AND NOT(REF(COND,1)),O,C,0.65,0),COLORWHITE;
DRAWTEXT(COND AND NOT(REF(COND,1)),L,'                  -------------'),COLORGRAY;

AA:=BARSLAST(COND);
BB:=AA>=1 AND AA<=5 AND C>REF(H,AA) AND VOL<REF(VOL,AA);
DRAWTEXT(BB AND NOT(REF(BB,1)),H*1.015,'马'),COLORWHITE;

'''