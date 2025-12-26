from strategy.Strategy import Strategy
from MyTT import BARSLASTCOUNT, BARSLAST, EVERY, REF, MA, FILTER,WMA
import numpy as np
from libs.MyTA import REFV

class QQLH(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        #DKW
        C = df.CLOSE
        O = df.OPEN
        H = df.HIGH
        L = df.LOW
        V = df.VOL
        X_1=(3*C+L+O+H)/6
        B=WMA(X_1,20)
        D=MA(B,15)
        飘带向上=EVERY(B>D,3)
        出牛1=(C>REF(C,4)) & (REF(C,1)<REF(C,5))

        AA=BARSLASTCOUNT(飘带向上 & 出牛1)

        牛1至牛3出现放量大阳=(AA>=0) & (AA<=2) & (C>O) & (C/REF(C,1)>1.05) & ((V-REF(V,1))/REF(V,1)*100>50)
        BB=BARSLAST(牛1至牛3出现放量大阳)
        三日内突破大阳=(BB>=1) & (BB<=3) & (C>REFV(C,BB))

        首阳买=FILTER(三日内突破大阳,5)
        if 首阳买.iloc[-1]:
             return True

        return False
    
'''

{
狙击龙头股 - 强强联合：
1. 飘带处于上涨趋势；
2. 上涨结构1-3出现放量大阳；
3. 三天内突破大阳买,以大阳线最低价为止损。
}

{弘历多空王 - 飘带}
X_1:=(3*CLOSE+LOW+OPEN+HIGH)/6;
B:(20*X_1+19*REF(X_1,1)+18*REF(X_1,2)+17*REF(X_1,3)+16*REF(X_1,4)+15*REF(X_1,5)+14*REF(X_1,6)+13*REF(X_1,7)+12*REF(X_1,8)+11*REF(X_1,9)+10*REF(X_1,10)+9*REF(X_1,11)+8*REF(X_1,12)+7*REF(X_1,13)+6*REF(X_1,14)+5*REF(X_1,15)+4*REF(X_1,16)+3*REF(X_1,17)+2*REF(X_1,18)+REF(X_1,20))/210,LINETHICK2,COLORWHITE;
D:MA(B,15),LINETHICK2,COLORYELLOW;
DRAWBAND(B,RGB(150,20,10),D,RGB(50,150,100));
DRAWKLINE(H,O,L,C);

飘带向上:=EVERY(B>D,3);
出牛1:=C>REF(C,4) AND REF(C,1)<REF(C,5);

NT:=BARSLASTCOUNT(飘带向上 AND 出牛1);
DRAWNUMBER(NT=1,H,1,0,15);

AA:=BARSLAST(飘带向上 AND 出牛1);
牛1至牛3出现放量大阳:=AA>=0 AND AA<=2 AND C>O AND C/REF(C,1)>1.05 AND (V-REF(V,1))/REF(V,1)*100>50;
STICKLINE(牛1至牛3出现放量大阳,O,C,1.2,1),COLORWHITE;
DRAWTEXT(牛1至牛3出现放量大阳,L,'                  -------------'),COLORWHITE;

BB:=BARSLAST(牛1至牛3出现放量大阳);
三日内突破大阳:=BB>=1 AND BB<=3 AND C>REF(C,BB);
首阳买:=FILTER(三日内突破大阳,5);
DRAWICON(首阳买,L*0.985,5);

'''