from strategy.Strategy import Strategy
from MyTT import REF, BARSLASTCOUNT, EMA, CROSS

class SILK(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        CLOSE = df.CLOSE
        HIGH = df.HIGH
        LOW = df.LOW
        OPEN = df.OPEN
        VAR1=(3*CLOSE+HIGH+LOW+OPEN)/6
        A1=(EMA(VAR1,3)+EMA(VAR1,6)+EMA(VAR1,12)+EMA(VAR1,24))/4
        A2=EMA(A1,2)
        A3=EMA(A2,2)
        A4=EMA(A3,2)
        A5=EMA(A4,2)
        A6=EMA(A5,2)
        A7=EMA(A6,2)

        COND=CROSS(A1,A7)
        if COND[-1]:
            return True
        return False
    
    def findSell(self, df, info):
        CLOSE = df.CLOSE
        B1=CLOSE>REF(CLOSE,4)
        NT0=BARSLASTCOUNT(B1)
        if NT0[-1]==9:
            return True
        return False
'''
VAR1:=(3*CLOSE+HIGH+LOW+OPEN)/6;
A1:(EMA(VAR1,3)+EMA(VAR1,6)+EMA(VAR1,12)+EMA(VAR1,24))/4,COLORGREEN;
A2:EMA(A1,2),COLORGREEN;
A3:EMA(A2,2),COLORGREEN;
A4:EMA(A3,2),COLORGREEN;
A5:EMA(A4,2),COLORGREEN;
A6:EMA(A5,2),COLORGREEN;
A7:EMA(A6,2),COLORGREEN;

A8:IF(A1<REF(A1,1),A1,DRAWNULL),COLORRED;
A9:IF(A2<REF(A2,1),A2,DRAWNULL),COLORRED;
A10:IF(A3<REF(A3,1),A3,DRAWNULL),COLORRED;
A11:IF(A4<REF(A4,1),A4,DRAWNULL),COLORRED;
A12:IF(A5<REF(A5,1),A5,DRAWNULL),COLORRED;
A13:IF(A6<REF(A6,1),A6,DRAWNULL),COLORRED;
A14:IF(A7<REF(A7,1),A7,DRAWNULL),COLORRED;

STICKLINE(CROSS(A1,A7),H,L,0.08,0),COLORYELLOW;
STICKLINE(CROSS(A1,A7),O,C,0.8,0),COLORYELLOW;

STICKLINE(CROSS(A7,A1),H,L,0.08,0),COLORBLUE;
STICKLINE(CROSS(A7,A1),O,C,0.8,0),COLORBLUE;
'''