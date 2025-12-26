from strategy.Strategy import Strategy
from MyTT import SMA, EMA, REF, MA, MAX, MIN, ABS, AVEDEV, CROSS, HHV, LLV, MACD, KDJ
import numpy as np

class MJJL(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        K,D,J=KDJ(df.CLOSE, df.HIGH, df.LOW, 21, 3, 3)
        DIF, DEA, MACDVal=MACD(df.CLOSE,5,34,5)

        N=300
        KH=HHV(K,N)
        DH=HHV(D,N)
        JH=HHV(J,N)
        KL=LLV(K,N)
        DL=LLV(D,N)
        JL=LLV(J,N)
        KDJMAX=MAX(KH,MAX(DH,JH))
        KDJMIN=MIN(KL,MIN(DL,JL))
        KDJ_M2=(KDJMAX+KDJMIN)/2
        KDJ_A2=(KDJMAX-KDJMIN)

        DIFH=HHV(DIF,N)
        DEAH=HHV(DEA,N)
        MACDH=HHV(MACDVal,N)
        DIFL=LLV(DIF,N)
        DEAL=LLV(DEA,N)
        MACDL=LLV(MACDVal,N)
        MACDMAX=MAX(DIFH,MAX(DEAH,MACDH))
        MACDMIN=MIN(DIFL,MIN(DEAL,MACDL))
        MACD_M1=(MACDMAX+MACDMIN)/2
        MACD_A1=(MACDMAX-MACDMIN)

        NEW_BASE=(0-MACD_M1)*KDJ_A2/MACD_A1+KDJ_M2
        J_NEW=J-NEW_BASE
        DIF_NEW=(DIF-MACD_M1)*KDJ_A2/MACD_A1+KDJ_M2-NEW_BASE
        DEA_NEW=(DEA-MACD_M1)*KDJ_A2/MACD_A1+KDJ_M2-NEW_BASE
        MACD_NEW=(MACDVal-MACD_M1)*KDJ_A2/MACD_A1+KDJ_M2-NEW_BASE

        AB= CROSS(J_NEW, 0) & (MACD_NEW > 0)
        if  AB.size > 0 and AB[-1]:
            return True
        return False

    def findSell(self, df, info):
        # J=self.JVal(df, info)
        # AB= CROSS(100, J)
        # if  AB.size > 0 and AB[-1]:
        #     return True
        return False

    def transactions(self, df, info):
        # J=self.JVal(df, info)
        # Buy=CROSS(J, 0)
        # Sell=CROSS(100, J)
        # return Buy, Sell
        pass

"""
{买点：红色J线上穿0轴并且MACD是绿色柱子}
{RSV:=(CLOSE-LLV(LOW,9))/(HHV(HIGH,9)-LLV(LOW,9))*100;}
RSV:=(CLOSE-LLV(LOW,21))/(HHV(HIGH,21)-LLV(LOW,21))*100;
K:=SMA(RSV,3,1);
D:=SMA(K,3,1);
J:=3*K-2*D;

{DIF:=EMA(CLOSE,12)-EMA(CLOSE,26);
DEA:=EMA(DIF,9);}
{HTTPS://WWW.YOUTUBE.COM/WATCH?V=QTCRLQQV2RO}
DIF:=EMA(CLOSE,5)-EMA(CLOSE,34);
DEA:=EMA(DIF,5);
MACD:=(DIF-DEA)*2;

N:=300;
KH:=HHV(K,N);
DH:=HHV(D,N);
JH:=HHV(J,N);
KL:=LLV(K,N);
DL:=LLV(D,N);
JL:=LLV(J,N);
KDJMAX:=MAX(KH,MAX(DH,JH));
KDJMIN:=MIN(KL,MIN(DL,JL));
KDJ_M2:=(KDJMAX+KDJMIN)/2;
KDJ_A2:=(KDJMAX-KDJMIN);

DIFH:=HHV(DIF,N);
DEAH:=HHV(DEA,N);
MACDH:=HHV(MACD,N);
DIFL:=LLV(DIF,N);
DEAL:=LLV(DEA,N);
MACDL:=LLV(MACD,N);
MACDMAX:=MAX(DIFH,MAX(DEAH,MACDH));
MACDMIN:=MIN(DIFL,MIN(DEAL,MACDL));
MACD_M1:=(MACDMAX+MACDMIN)/2;
MACD_A1:=(MACDMAX-MACDMIN);

NEW_BASE:=(0-MACD_M1)*KDJ_A2/MACD_A1+KDJ_M2;
J_NEW:J-NEW_BASE,LINETHICK2,COLORRED;
DIF_NEW:(DIF-MACD_M1)*KDJ_A2/MACD_A1+KDJ_M2-NEW_BASE,COLORGREEN;
DEA_NEW:(DEA-MACD_M1)*KDJ_A2/MACD_A1+KDJ_M2-NEW_BASE,COLORLIRED;
MACD_NEW:(MACD-MACD_M1)*KDJ_A2/MACD_A1+KDJ_M2-NEW_BASE,COLORGREEN,COLORSTICK;

"""