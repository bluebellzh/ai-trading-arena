from strategy.Strategy import Strategy
from MyTT import REF, FILTER, BARSLAST
import numpy as np

class BLY(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        C = df.CLOSE
        L = df.LOW
        H = df.HIGH
        V = df.VOL

        C1=C<REF(C,1)
        V1=REF(V,1)
        倍量阴=C1 & V>2*V1
        倍量阳=C1 & V>2*V1

        N=13
        倍量阴至今天数=BARSLAST(倍量阴)
        F0=(倍量阴至今天数>=1)
        F1=(倍量阴至今天数<=N)
        F2=REF(H,倍量阴至今天数[-1])
        F3=C>F2
        过倍量阴高=倍量阳 & F0 & F1 & F3

        M=5
        倍阳过倍量阴天=BARSLAST(过倍量阴高)[-1]
        过倍量阳高= C>REF(H,倍阳过倍量阴天)
        首次突破=FILTER(过倍量阳高,M)

        if 首次突破.iloc[-1] and (倍阳过倍量阴天>=1) and 倍阳过倍量阴天<=M:
            return True
        return False

    def findSell(self, df, info):
        return False

    def transactions(self, df, info):
        return super.transactions(df, info)

"""
倍量阴:=C<REF(C,1) AND V>2*REF(V,1);
倍量阳:=C>REF(C,1) AND V>2*REF(V,1);

DRAWTEXT(倍量阴,L*0.994,'阴'),COLORFFD700;
DRAWTEXT(倍量阳,L*0.994,'阳'),COLOR00FFFF;


N:=13;
倍量阴至今天数:=BARSLAST(倍量阴);
过倍量阴高:=倍量阳 AND 倍量阴至今天数>=1 AND 倍量阴至今天数<=N AND C>REF(H,倍量阴至今天数);

M:=5;
倍阳过倍量阴天:=BARSLAST(过倍量阴高);
过倍量阳高:=倍阳过倍量阴天>=1 AND 倍阳过倍量阴天<=M AND C>REF(H,倍阳过倍量阴天);

首次突破:=FILTER(过倍量阳高,M);
DRAWTEXT(首次突破,L*0.994,'买'),COLORWHITE;

"""