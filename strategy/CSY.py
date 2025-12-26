from strategy.Strategy import Strategy
from MyTT import SMA, EMA, REF, MA, MAX, MIN, ABS, AVEDEV, CROSS, LLV, HHV, FILTER, BARSLAST
from libs.MyTA import REFV
import numpy as np

class CSY(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        C = df.CLOSE
        L = df.LOW
        H = df.HIGH
        O = df.CLOSE
        V = df.VOL

        P1=8
        P2=13
        P3=34
        P4=89
        MA8=MA(C,P1)
        MA13=MA(C,P2)
        MA34=MA(C,P3)
        MA89=MA(C,P4)

        真阳=(C>REF(C,1)) & (C>O)

        三线最大=MAX(MAX(MA8,MA13),MA34)
        三线最小=MIN(MIN(MA8,MA13),MA34)
        前期调整=(REF(C,1)<REF(MA89,1)) #& (REF(MA89,1)>REF(三线最大,1))
        真阳实体穿线=前期调整 & 真阳 & (O<三线最小) & (C>三线最大)
        放量穿线=V>REF(V,1) & 真阳实体穿线

        N=5
        放量穿线至今天数=BARSLAST(放量穿线)
        放量穿线至今天数GT1=放量穿线至今天数>=1
        放量穿线至今天数LTN=放量穿线至今天数<=N
        CH=C>REFV(H,放量穿线至今天数)

        过高点=放量穿线至今天数GT1 & 放量穿线至今天数LTN & CH
        首过=FILTER(过高点,N)
        if 首过.iloc[-1]:
            return True
        # if (放量穿线至今天数[-1]>=1) and (放量穿线至今天数[-1]<=N):
        #     过高点= (C>REFV(H,放量穿线至今天数))
        #     首过=FILTER(过高点,N)

        #     if 首过.iloc[-1]:
        #         return True

        return False

    def findSell(self, df, info):
        return False

    def transactions(self, df, info):
        return super.transactions(df, info)

"""
{
弘历JOSIE【大阳真相】之【出水阳】
1、股价前期调整；（89日线以下，方向向下）
2、大阳线实体一日穿3线；（常用8/13/34日线）
3、成交量放量；
4、5个交易日突破大阳高点买；

P1: 8,4444,0
P2: 13,4444,0
P3: 24,4444,0
P4: 89,4444,0
备注：
1、大阳有时用5%定义，有时用穿3线；
2、PRO版本：机构资金增持，套牢盘减少；
}

MA8:MA(C,P1),COLORFF8D1E;
MA13:MA(C,P2),COLOR0CAEE6;
MA34:MA(C,P3),COLORE970DC;
MA89:MA(C,P4),COLOR22C57E;

真阳:=C>REF(C,1) AND C>O;
三线最大:=MAX(MAX(MA8,MA13),MA34);
三线最小:=MIN(MIN(MA8,MA13),MA34);
前期调整:=REF(C,1)<REF(MA89,1) AND REF(MA89,1)>REF(三线最大,1);
真阳实体穿线:=前期调整 AND 真阳 AND O<三线最小 AND C>三线最大; {也可以考虑用最小L代替O}
放量穿线:=V>REF(V,1) AND 真阳实体穿线;
STICKLINE(放量穿线,C,O,0.44,0),COLORWHITE;

N:=5;
放量穿线至今天数:=BARSLAST(放量穿线);
过高点:=放量穿线至今天数>=1 AND 放量穿线至今天数<=N AND C>REF(H,放量穿线至今天数);{也可以考虑过收盘或者开盘}
首过:=FILTER(过高点,N);

DRAWTEXT(首过,L*0.994,'水'),COLOR00FFFF;

"""