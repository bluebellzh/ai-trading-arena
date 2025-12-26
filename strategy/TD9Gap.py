from strategy.Strategy import Strategy
from MyTT import REF, BARSLASTCOUNT, COUNT, BARSSINCEN
from libs.MyTA import BETWEEN

#9内有强势缺口
class TD9Gap(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        CLOSE = df.CLOSE
        L=df.LOW
        H=df.HIGH
        B1=CLOSE>REF(CLOSE,4)
        NT=BARSLASTCOUNT(B1)

        强势缺口=(L>REF(H,4)) & (REF(L,1)>REF(H,4)) & (REF(L,2)>REF(H,4)) & (REF(L,3)>REF(H,4))
        从一到六=(NT == 9) & (COUNT(强势缺口,9)>=1)
        if 从一到六[-1]:
            return True
        
        #在七到九=REFV(NT,3)==9
        在七到九=NT[-4]==9
        bars=BARSSINCEN(强势缺口,5)+3
        七到九缺口=在七到九 & BETWEEN(bars,2,4)
        if 七到九缺口[-1]:
            return True
        #九中强势缺口=(NT==9) & (COUNT(强势缺口,9)>=1)
        #if 九中强势缺口[-1]:
        #    return True
        return False
    
    def findSell(self, df, info):
        CLOSE = df.CLOSE
        B1=CLOSE>REF(CLOSE,4)
        NT0=BARSLASTCOUNT(B1)
        if NT0[-1]==9:
            return True
        return False
