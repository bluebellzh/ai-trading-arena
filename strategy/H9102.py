from strategy.Strategy import Strategy
from MyTT import SMA, EMA, REF, MA, MAX, ABS, AVEDEV, CROSS, LLV, HHV, BARSLAST, BARSSINCEN, BARSLASTCOUNT
from libs.MyTA import FINDLOW
import numpy as np

class H9102(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        C=df.CLOSE
        O=df.OPEN
        H=df.HIGH
        L=df.LOW
        V=df.VOL

        # B1判断收盘价是否低于4日前收盘价
        B1 = C < REF(C, 4)
        # NT0统计B1连续出现的天数
        #NT0 = B1.groupby((B1 != B1.shift()).cumsum()).cumsum()
        NT0=BARSLASTCOUNT(B1)
        TJ21=NT0==9


        T的前十日最低价=FINDLOW(L,1,10,1)
        T=C<T的前十日最低价
        K1和T的间隔=BARSSINCEN(T,2)
        F1=K1和T的间隔==1
        #TODO: 
        F2=C<REF(L,K1和T的间隔[-1])
        K1=F1 & F2
        K2和T的间隔=BARSSINCEN(T,3)
        K2=REF(K1,1)
        K2_COND=(K2和T的间隔==2) & (C<REF(L,(K1和T的间隔+1)[-1]))

        低9至今天数=BARSLAST(TJ21)
        低9后到102的最大天数=13
        L1=REF(L,1)
        CON1=L1<L
        CON2=L1<REF(L,2)
        CON_BFX=CON1 & CON2

        天数=4
        K2至今天数=BARSLAST(K2)

        K2当天买=K2 & CON_BFX & K2_COND
        低9至今天数大于0=低9至今天数>=0
        低9至今天数102=低9至今天数<=低9后到102的最大天数
        低9K2当天买=K2当天买 & 低9至今天数大于0 & 低9至今天数102
        if 低9K2当天买.iloc[-1]:
            return True

        K2后买=(K2至今天数>=1) & (K2至今天数<=天数) & CON_BFX & K2_COND
        低9K2后买=K2后买 & 低9至今天数大于0 & 低9至今天数102
        if 低9K2后买.iloc[-1]:
            return True
        return False

'''
实体一半:=ABS(O-C)/2+MIN(O,C);

{TD9}
N:=15;
B1:=C<REF(C,4);
NT0:=BARSLASTCOUNT(B1);
TJ21:=NT0=9;
TJ23:=ISLASTBAR AND BETWEEN(NT0,0,8);
AY1:=(BACKSET(TJ21>0,9) OR BACKSET(TJ23>0,NT0))*NT0;
DRAWNUMBER((AY1 > 0 AND AY1 < 9), L, AY1, 0, -1*N), COLORGREEN;
DRAWNUMBER(NT0 = 9, L, 9, 0, -1*N), COLORFF00FF;


T的前十日最低价:=FINDLOW(L,1,10,1);
T:=C<T的前十日最低价;
DRAWTEXT(T,实体一半,'T'),COLORWHITE;

K1和T的间隔:=BARSSINCEN(T,2); {1天内出现K1}
K1:=K1和T的间隔=1 AND C<REF(L,K1和T的间隔); {K1的收盘价低于T的最低价}

K2和T的间隔:=BARSSINCEN(T,3); {3天内出现K2}
K2:=REF(K1,1) AND K2和T的间隔=2 AND C<REF(L,K1和T的间隔+1); {K2的收盘价低于T的最低价}

DRAWNUMBER(K1 AND NOT(K2),H*1.004,1,0,0),COLORWHITE;
DRAWNUMBER(K2,H*1.004,2,0,0),COLORYELLOW;


低9至今天数:=BARSLAST(NT0 = 9);
低9后到102的最大天数:=13;

{弘历的底分型（只是止跌形态的一种，最佳情况）}
CON1:=REF(L,1)<L;
CON2:=REF(L,1)<REF(L,2);
CON_BFX:=CON1 AND CON2;

天数:=4; {出现K2后，到今天的间隔最大天数}
K2至今天数:=BARSLAST(K2);

K2当天买:=K2 AND CON_BFX; {K2当天简单底分型}
低9K2当天买:=K2当天买 AND 低9至今天数>=0 AND 低9至今天数<=低9后到102的最大天数;
DRAWTEXT(低9K2当天买,H*1.01,'当'),COLORWHITE;

K2后买:=K2至今天数>=1 AND K2至今天数<=天数 AND CON_BFX;
低9K2后买:=K2后买 AND 低9至今天数>=0 AND 低9至今天数<=低9后到102的最大天数;
DRAWTEXT(低9K2后买,H*1.004,'后'),COLORWHITE;

'''