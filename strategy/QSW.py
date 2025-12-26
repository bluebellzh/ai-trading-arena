from strategy.Strategy import Strategy
from MyTT import REF, CROSS, EMA, FORCAST, BARSLAST
import numpy as np

class QSW(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            return self.findInternal(df,info)
        except IndexError:
            pass
        return False

    def findInternal(self, df, info):
        CLOSE = df.CLOSE
        LOW = df.LOW
        HIGH = df.HIGH
        OPEN = df.OPEN
        breakup=self.argValue("breakup", False)
        if breakup:
            AVEP=(OPEN+HIGH+LOW+CLOSE)/4
        # F1=EMA(AVEP,3)
        # F2=EMA(AVEP,6)
        # F3=EMA(AVEP,9)
        # QA1=(F1+F2+F3)/3

        # F1=EMA(AVEP,5)
        # F2=EMA(AVEP,10)
        # F3=EMA(AVEP,20)
        # QA2=(F1+F2+F3)/3

        # F1=EMA(AVEP,7)
        # F2=EMA(AVEP,14)
        # F3=EMA(AVEP,28)
        # QA3=(F1+F2+F3)/3

        # F1=EMA(AVEP,9)
        # F2=EMA(AVEP,18)
        # F3=EMA(AVEP,36)
        # QA4=(F1+F2+F3)/3

        # F1=EMA(AVEP,11)
        # F2=EMA(AVEP,22)
        # F3=EMA(AVEP,44)
        # QA5=(F1+F2+F3)/3

        # F1=EMA(AVEP,13)
        # F2=EMA(AVEP,26)
        # F3=EMA(AVEP,52)
        # QA6=(F1+F2+F3)/3
        if breakup:
            F1=EMA(AVEP,21)
            F2=EMA(AVEP,34)
            F3=EMA(AVEP,68)
            QA7=(F1+F2+F3)/3

        # QVAR1=FORCAST(QA1,2) 
        # QVAR2=FORCAST(QA2,2)
        # QVAR3=FORCAST(QA3,2)
        # QVAR4=FORCAST(QA4,2)
        # QVAR5=FORCAST(QA5,2)
        # QVAR6=FORCAST(QA6,2)
        if breakup:
            QVAR7=FORCAST(QA7,2)

        F1=(3*CLOSE+2*OPEN+HIGH+LOW)/7
        F2=EMA(F1,3)
        QTOWERC=FORCAST(F2,6)
        if breakup:
            cond=CROSS(QTOWERC, QVAR7)
            cond1=REF(QTOWERC,1)>=REF(QTOWERC,2)
            if cond[-1] and cond1[-1]:
                return True
            return False 

        F1=QTOWERC>=REF(QTOWERC,1)
        F2=REF(QTOWERC,1)<REF(QTOWERC,2)
        QSW=F1 & F2
        QSWD=BARSLAST(QSW)
        if QSWD[-1]>=0 and QSWD[-1]<1:
            return True 
        # FLAG = QTOWERC >= REF(QTOWERC, 1)
        # FLAG1 = REF(FLAG, 1)
        # COND1 = np.logical_and(FLAG, FLAG1)
        # PERIOD_COND1 = BARSLAST(REF(COND1, 1))
        # COND2 = (CLOSE.iat[-1] < REF(CLOSE, PERIOD_COND1[-1] + 1)[-1]
        #             ) & (QTOWERC[-1] > REF(QTOWERC, PERIOD_COND1[-1] + 1)[-1])

        # if COND1[-1] & COND2:
        #     return True

        return False
'''
QA1:=(EMA((OPEN+HIGH+LOW+CLOSE)/4,3)+EMA((OPEN+HIGH+LOW+CLOSE)/4,6)+EMA((OPEN+HIGH+LOW+CLOSE)/4,9))/3;            
QA2:=(EMA((OPEN+HIGH+LOW+CLOSE)/4,5)+EMA((OPEN+HIGH+LOW+CLOSE)/4,10)+EMA((OPEN+HIGH+LOW+CLOSE)/4,20))/3;            
QA3:=(EMA((OPEN+HIGH+LOW+CLOSE)/4,7)+EMA((OPEN+HIGH+LOW+CLOSE)/4,14)+EMA((OPEN+HIGH+LOW+CLOSE)/4,28))/3;            
QA4:=(EMA((OPEN+HIGH+LOW+CLOSE)/4,9)+EMA((OPEN+HIGH+LOW+CLOSE)/4,18)+EMA((OPEN+HIGH+LOW+CLOSE)/4,36))/3;            
QA5:=(EMA((OPEN+HIGH+LOW+CLOSE)/4,11)+EMA((OPEN+HIGH+LOW+CLOSE)/4,22)+EMA((OPEN+HIGH+LOW+CLOSE)/4,44))/3;            
QA6:=(EMA((OPEN+HIGH+LOW+CLOSE)/4,13)+EMA((OPEN+HIGH+LOW+CLOSE)/4,26)+EMA((OPEN+HIGH+LOW+CLOSE)/4,52))/3;            
QA7:=(EMA((OPEN+HIGH+LOW+CLOSE)/4,21)+EMA((OPEN+HIGH+LOW+CLOSE)/4,34)+EMA((OPEN+HIGH+LOW+CLOSE)/4,68))/3;            
QVAR1:=FORCAST(QA1,2);            
QVAR2:=FORCAST(QA2,2);            
QVAR3:=FORCAST(QA3,2);            
QVAR4:=FORCAST(QA4,2);            
QVAR5:=FORCAST(QA5,2);            
QVAR6:=FORCAST(QA6,2);            
QVAR7:=FORCAST(QA7,2);            
QTOWERC:=FORCAST(EMA((3*CLOSE+2*OPEN+HIGH+LOW)/7,3),6);            
'''