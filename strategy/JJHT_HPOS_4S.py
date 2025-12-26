from strategy.Strategy import Strategy
from MyTT import EMA, CROSS, REF, MAX, FILTER, EXIST, LLV, BARSLAST

class JJHT_HPOS_4S(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        C=df.CLOSE
        O=df.OPEN
        H=df.HIGH
        L=df.LOW

        HPOS1, HPOS2 = self._hpos(df, info)

        C1=REF(C,1)
        CON0=C>C1
        CON1=C>REF(L,1)
        C4=REF(C,4)
        O4=REF(O,4)
        CON2=REF(H,1)<MAX(C4, O4)
        CON3=REF(H,2)<MAX(C4, O4)
        H4=REF(H,4)
        CON5=H4>REF(H,3)
        CON6=H4>REF(H,5)

        CONA=CON1 & CON2 & CON3 & CON5 & CON6
        CONB=FILTER((CON0 & EXIST(CONA, 4)), 3)

        OFFSET=7
        LL=REF(LLV(L,5),OFFSET)
        AA=BARSLAST(CONA)
        出现4S后出牛1=(AA>=0) & (AA<=3) & (C>C4) & (C1<REF(C,5)) & (HPOS1>HPOS2)
        if  出现4S后出牛1.size > 0 and 出现4S后出牛1.iloc[-1]:
            return True
        return False

    def findSell(self, df, info):
        hpos1, hpos2 = self._hpos(df, info)
        AB = CROSS(hpos2, hpos1)
        if  AB.size > 0 and AB[-1]:
            return True
        return False
    
    def _hpos(self, df, info):
        CLOSE = df.CLOSE
        hpos1 = EMA(CLOSE,8)
        hpos2 = EMA(CLOSE, 20)
        return hpos1, hpos2
    
'''
{
缺口掘金之狙击回调策略：
前提时上升趋势，调整完毕充分释放风险，回调买点出现。
1. 弘历进出 - 共振带向上；
2. 股价回调 - 生命线止跌；
3. 回调买点 - 4S+牛1，或者4S+神龙抬头。（神龙抬头自己判断）
}


{弘历进出}
HPOS1:EMA(C,8),COLORWHITE;
HPOS2:EMA(C,20),COLORYELLOW;
HPOSMA:EMA(HPOS2,20),COLORGREEN,LINETHICK2;

STICKLINE((HPOS1>HPOSMA),HPOS2,HPOS1,0.1,0),COLORWHITE;
STICKLINE((HPOS1<HPOSMA),HPOS1,HPOS2,0.1,0),COLORYELLOW;

DRAWTEXT(CROSS(HPOS1,HPOS2),L*0.99,'▲'),COLOR00FFFF;
DRAWTEXT(CROSS(HPOS2,HPOS1),H*1.006,'▼'),COLORFF33FF;

{4S}
CON0:=C>REF(C,1); {S收阳线}
CON1:=C>REF(L,1); {S大于4号K线的最低价}
CON2:=REF(H,1)<MAX(REF(C,4), REF(O,4)); {4号K线的最高价小于1号K线的实体上沿}
CON3:=REF(H,2)<MAX(REF(C,4), REF(O,4)); {3号K线的最高价小于1号K线的实体上沿}

{012形成一个顶分型}
CON5:=REF(H,4)>REF(H,3) AND REF(H,4)>REF(H,5);
CON6:=REF(L,4)>REF(L,3) AND REF(L,4)>REF(L,5);

CONA:=CON2 AND CON3 AND CON5 AND CON6;
CONB:=FILTER(CON0 AND EXIST(CONA,4),3);
OFFSET:=7;
LL:=REF(LLV(L,5),OFFSET);
STICKLINE(REF(CONB,OFFSET), LL,LL+0.001,2*OFFSET,0),COLOR00FFFF;

DRAWTEXT(CONB,L*0.985,'S'),COLOR00FFFF,LINETHICK3;

实体一半:=ABS(O-C)/2+MIN(O,C);

{4S后出牛1，且弘历进出共振带向上}
AA:=BARSLAST(CONA);
出现4S后出牛1:=AA>=0 AND AA<=3 AND C>REF(C,4) AND REF(C,1)<REF(C,5) AND HPOS1>HPOS2;
DRAWICON(出现4S后出牛1,H*1.025,5);
DRAWTEXT(出现4S后出牛1,实体一半,'1'),COLORWHITE,LINETHICK2;

'''