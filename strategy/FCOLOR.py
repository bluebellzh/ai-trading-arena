from strategy.Strategy import Strategy
from MyTT import SMA, EMA, LLV, HHV

class FCOLOR(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        CLOSE = df.CLOSE
        LOW = df.LOW
        HIGH = df.HIGH
        CLOSE = df.CLOSE
        

        RSV=(CLOSE-LLV(LOW,14))/(HHV(HIGH,14)-LLV(LOW,14))*100
        
        K=SMA(RSV,3,1)
        D=SMA(K,3,1)
        DIFF= EMA(CLOSE,12) - EMA(CLOSE,26)
        
        DEA =EMA(DIFF,9)
        MACD=2*(DIFF-DEA)
        
        if MACD[-1]<0 and K[-1]>D[-1] and not(MACD[-2]<0 and K[-2]>D[-2]): 
            return True
        return False

        
    
'''
RSV:=(CLOSE-LLV(LOW,14))/(HHV(HIGH,14)-LLV(LOW,14))*100;
K:=SMA(RSV,3,1);
D:=SMA(K,3,1);
DIFF:= EMA(CLOSE,12) - EMA(CLOSE,26);
DEA :=EMA(DIFF,9);
MACD:=2*(DIFF-DEA);
黄:IF(MACD<0 AND K>D AND VOLA>1,-1,0),COLORFFBF00,NODRAW;
绿:IF(K>D AND MACD>0 AND VOLA>1,2,0),COLOR0FC351,NODRAW;
蓝:IF(MACD>0 AND K<D AND VOLA>1,1,0),COLOR0099FF,NODRAW;
红:IF(K<D AND MACD<0 AND VOLA>1,-2,0),COLORRED,NODRAW;
'''