from MyTT import REF, LLV, HHV, LLV, SMA, AVEDEV, MA, BARSLAST
from libs.MyTA import REFV
import numpy as np
from MyTT import REF, MAX, ABS, SMA, MA, CROSS
from strategy.Strategy import Strategy

class HJY(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            C = df.CLOSE
            O = df.OPEN
            VOL = df.VOL
            H = df.HIGH

            N = 3

            MM_BASE = 50
            MM_PERIOD = 50
            MM_SENS = 1.5

            LC = REF(C, 1)
            TEMP1 = MAX(C-LC, 0)
            TEMP2 = ABS(C-LC)
            with np.errstate(invalid='ignore'):
                RSI1 = SMA(TEMP1, MM_PERIOD, 1)/SMA(TEMP2, MM_PERIOD, 1)*100
                RSI_B = MM_SENS*(RSI1-MM_BASE)
                MM_RSI = False

                # 满足最近出现N个红柱子
                #condition1 = np.all(RSI_B[-N:] > 0)
                #condition2 = RSI_B[-N-1] < 0

                # MM_RSI = min(max(RSI_B[-1], 0), 20)
                MM_RSI = np.where(
                    RSI_B > 20, 20, np.where(RSI_B < 0, 0, RSI_B))
                #ZLX = MA(MM_RSI*5, 10)
                #condition3 = CROSS(MM_RSI, ZLX)[-1]

                #{黄金阳}
                大阳线=(C/LC>1.05) & (C>O)
                C1= 大阳线 & (VOL>REF(VOL,1))
                获利筹码=MM_RSI*5
                C2=(获利筹码>=50) & (REF(获利筹码,1)<50)

                黄金阳=C1 & C2

                AA=BARSLAST(黄金阳)
                BB0=(AA>=1) & (AA<=5) & (C>REFV(H,AA))
                BB1=REF(BB0,1)
                BBN1=np.logical_not(BB1)
                BB2=REF(BB0,2)
                BBN2=np.logical_not(BB2)                
                BB = BB0 & BBN1 & BBN2 
                if BB.iloc[-1]:
                    return True
        except IndexError:
            return False
        return False

'''
{
JOSIE大阳真相之黄金阳：
1. 出现一根放量阳（周/日线）；
2. 获利筹码第一天>50%；
3. 5个交易日内阳线突破放量阳最高价进场，以放量阳线最低价为止损。（这个条件可改为大阳收盘价，以增加买入信号出现的几率）
}

{六彩神龙指标}
MM_BASE:=45;
MM_PERIOD:=50;
MM_SENS:=1.5;

HOT_BASE:=30;
HOT_PERIOD:=40;
HOT_SENS:=0.7;

TEMP1:=MAX(C-REF(C,1),0);
TEMP2:=ABS(C-REF(C,1));
RSI1:=SMA(TEMP1,MM_PERIOD,1)/SMA(TEMP2,MM_PERIOD,1)*100;
RSI_B:=MM_SENS*(RSI1-MM_BASE);
MM_RSI:=IF(RSI_B>20,20,IF(RSI_B<0,0,RSI_B));

RSI2:=SMA(TEMP1,HOT_PERIOD,1)/SMA(TEMP2,HOT_PERIOD,1)*100;
RSI_M:=HOT_SENS*(RSI2-HOT_BASE);
HOT_RSI:=IF(RSI_M>20,20,IF(RSI_M<0,0,RSI_M));


{黄金阳}
C1:=C>O AND C/REF(C,1)>1.05 AND VOL>REF(VOL,1); {今日收阳，股价上涨5%以上，且成交量放量}
获利筹码:MM_RSI*5,NODRAW,COLORWHITE;
C2:=获利筹码>=50 AND REF(获利筹码,1)<50; {获利筹码第一天>50%}

黄金阳:=C1 AND C2;

STICKLINE(黄金阳,O,C,0.65,0),COLORYELLOW;
DRAWTEXT(黄金阳 AND NOT(REF(黄金阳,1)),L,'                  -------------'),COLORGRAY;

AA:=BARSLAST(黄金阳);
BB:=AA>=1 AND AA<=5 AND C>REF(H,AA); {这个条件可改为大阳收盘价，以增加买入信号出现的几率}
DRAWTEXT(BB AND NOT(REF(BB,1)) AND NOT(REF(BB,2)),H*1.025,'买'),COLORWHITE;

'''