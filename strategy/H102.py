from strategy.Strategy import Strategy
from MyTT import SMA, EMA, REF, MA, MAX, ABS, AVEDEV, CROSS, LLV, HHV, BARSLAST, BARSSINCEN
from libs.MyTA import FINDLOW
import numpy as np

class H102(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        C=df.CLOSE
        O=df.OPEN
        H=df.HIGH
        L=df.LOW
        V=df.VOL
        D的前十日最低价=FINDLOW(L,1,10,1)
        CON_D=C<D的前十日最低价
        K1和D的间隔=BARSSINCEN(CON_D,2)
        F1=K1和D的间隔==1
        F2=C<REF(L,1)
        CON_K1=F1 & F2
        K2和D的间隔=BARSSINCEN(CON_D,3)
        #F3=(C<REF(L,2))
        K2=(K2和D的间隔==2) & (C<REF(L,2))
        K2当天买=K2 & (L>REF(L,1)) & (REF(L,1)<REF(L,2))
        if K2当天买.iloc[-1]:
            return True
        K3和K2的间隔=BARSSINCEN(K2,2)
        K3=(K3和K2的间隔==1) & (L>REF(L,1)) & (REF(L,1)<REF(L,2))
        if K3.iloc[-1]:
            return True
        return False

'''
{
弘历极值衰竭102模型-破位下跌
1.出现一根K线（D），收盘价低于前10根所有K线的最低价
2.随后出现2根K线，收盘价低于D的最低价，衰竭K线（记为K1，K2）
3.出现三日简单底分型买入（弘历的底分型要求低）（D，K1和K2是底分也可以买）
注意：K2后几天内出现底分型都可以，但时间不能太长。具体几天，SEREN A没给出。K3的最低价为最低价，跌破就不考虑该模型了
一个大的底部，最少需要两个波段底部。龙头牛股走五浪，不买一五，买第三。
下跌直到剩下套牢不动之人或长期投资者。量化：90%以上资金的套牢盘。
机构布局不是一个点，而是面。
建仓的课题：任何時候反彈3%就能賺錢。扳机点：第一次建仓

COND1:=REF(C,2)<REF(LLV(L,10),3) AND REF(C,1)<REF(L,2) AND C<REF(L,2);
DRAWICON(COND1,L*0.98,11);
}

{例子：ANET 20230628；TSLA 20230922；PI 20221025；IMMR 20221122(2次102)；AMBA 20221107(3次102)；}


D的前十日最低价:=FINDLOW(L,1,10,1);
CON_D:=C<D的前十日最低价;
DRAWTEXT(CON_D,L*0.994,'D'),COLORWHITE;

K1和D的间隔:=BARSSINCEN(CON_D,2); {2天内出现D}
CON_K1:=K1和D的间隔=1 AND C<REF(L,1); {K1的收盘价低于D的最低价}
DRAWNUMBER(CON_K1,H*1.014,1,0,0),COLORWHITE;

{K2和K1的间隔:=BARSSINCEN(CON_K1,2);} {K1后1天内出现K2}
{K2:=K2和K1的间隔=1 AND C<REF(L,2);} {K2的收盘价低于D的最低价}

K2和D的间隔:=BARSSINCEN(CON_D,3); {3天内出现D}
K2:=K2和D的间隔=2 AND C<REF(L,2); {K2的收盘价低于D的最低价}
DRAWNUMBER(K2,L*0.992,2,0,0),COLORWHITE;

K2当天买:=K2 AND L>REF(L,1) AND REF(L,1)<REF(L,2); {K2当天简单底分型}
DRAWTEXT(K2当天买,H*1.024,'买'),COLORYELLOW;

K3和K2的间隔:=BARSSINCEN(K2,2); {K2后1天内出现K3}
K3:=K3和K2的间隔=1 AND L>REF(L,1) AND REF(L,1)<REF(L,2); {K123简单底分型}
DRAWTEXT(K3,H*1.024,'买'),COLORYELLOW;

'''