from strategy.Strategy import Strategy
from MyTT import REF, EVERY, CROSS, BARSLAST, RSI as TTRSI
import numpy as np
import pandas as pd
from libs.findlowbars import FINDLOWBARS
from libs.MyTA import REFV

class RSI(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        #default params: 6,12,24
        N = self.argValue("param",14)
        RSI1=self.rsi(df, N)

        if self.argValue("cross", False):
            return self._cross(RSI1)

        if self.argValue("3BuySell", False):
            return self._3BuySell(RSI1,df.CLOSE,df.HIGH,df.LOW)

        if self.argValue("expr",False):
            return self._expr(RSI1,df)

        if self.argValue("hop",False):
            return self._hop(RSI1)

        num=self.argValue("oversold",0)
        if num > 0:
            return self._oversold(RSI1, num)

        return False

    def _3BuySell(self, RSI1, C, H, L):

        # 25以下拐头买
        站回25 = CROSS(RSI1, 25)
        if 站回25.size > 0 and 站回25[-1]:
            return True
        
        # 弘历JOSIE:RSI在30以下【直接买】:
        # HTTPS://WWW.YOUTUBE.COM/WATCH?V=YVLTATBTNSG
        # 1.参数为14的RSI，跌到30以下；
        # 2.最后1根在30以下的K线为关键K;
        # 3.后续站上关键K的最高买入;
        # 4.买入当天最低止损。

        RSI30以下=RSI1<=30
        最后1根30以下=BARSLAST(RSI30以下)
        最后K的最高价=REF(H,最后1根30以下[-1])
        高于最高价=C>最后K的最高价
        N=13
        高于最高价至今=最后1根30以下[-1]<N
        直接买=高于最高价.iloc[-1] and not 高于最高价.iloc[-2] 
        if 高于最高价至今 and 直接买:
            return True

        #40 以下背离买
        M=34
        最小的RSI至今l, _=FINDLOWBARS(RSI1,1,M,1)
        最小的RSI至今=np.array(最小的RSI至今l)
        #minRSI=最小的RSI至今[-1]
        最小的RSI=REFV(RSI1,最小的RSI至今)

        N1=8
        # if minRSI < N1:
        #     return False

        # 背离1:=REF(L,最小的RSI至今)>L AND 最小的RSI<RSI1 AND 最小的RSI至今>=N1 AND RSI1<40 AND 最小的RSI<40;
        # 背离2:=NOT(直接买 OR 站回25)
        # 背离:=背离1 AND 背离2

        背离1=(REFV(L,最小的RSI至今)>L) & (最小的RSI<RSI1) & (最小的RSI至今>=N1) & (RSI1<40) & (最小的RSI<40)
        背离2=np.logical_not(直接买 | 站回25)
        背离=背离1 & 背离2
        背离p=REF(背离,1)
        背离p[0]=False
        买入40=背离p & (RSI1>REF(RSI1,1))
        买入40Final=买入40 & np.logical_not(REF(买入40,1))
        if 买入40Final[-1]:
            return True

        AB = CROSS(RSI1, 30)
        if  AB.size > 0 and AB[-1]:
            return True

        return False

    def _cross(self,rsi):
        threadHold=self.argValue("threashHold",20)
        站回 = CROSS(rsi, threadHold)
        if 站回.size > 0 and 站回[-1]:
            return True
        
        return False

    def _expr(self, RSI6, df):
        threadHold=self.argValue("threashHold",20)
        RSI6超跌=RSI6<=threadHold; #30

        结束超跌=BARSLAST(RSI6超跌)
        if 结束超跌[-1]>=0 and 结束超跌[-1]<3:
            if df.CLOSE.iloc[-1] > df.HIGH.iloc[0-结束超跌[-1]-1]:
                return True
        return False        

    def _less(self,rsi):
        threadHold=self.argValue("less",20)
        cond = rsi<threadHold
        if cond.iloc[-1]:
            return True

        return False

    def _hop(self,rsi):
        threadHold=self.argValue("hop",50)
        if len(rsi) < 2:
            return False
        cond = rsi[-2]<threadHold and rsi[-1]>threadHold
        if cond:
            return True

        return False

    def _oversold(self, RSI1, num):

        RSI30以下=RSI1<=30
        if EVERY(RSI30以下,num)[-1]:
            return True

        return False

    def findSell(self, df, info):
        N = 9
        if self.args is not None and isinstance(self.args, int):
            N = self.args
        RSI1=self.rsi(df, info, N)

        AB = CROSS(80, RSI1)
        if  AB.size > 0 and AB[-1]:
            return True
        return False

    def rsi(self,df, N):
        with np.errstate(divide='ignore',invalid='ignore'):
            RSI1=TTRSI(df.CLOSE,N)
            return RSI1
        # CLOSE = df.CLOSE

        # LC = REF(CLOSE, 1)
        # TEMP1=MAX(CLOSE-LC,0)
        # TEMP2=ABS(CLOSE-LC)
        # with np.errstate(divide='ignore',invalid='ignore'):
        #     RSI1=SMA(TEMP1,N,1)/SMA(TEMP2,N,1)*100
        #     return RSI1

"""
LC:=REF(CLOSE,1);
TEMP1:=MAX(CLOSE-LC,0);
TEMP2:=ABS(CLOSE-LC);
RSI1:SMA(TEMP1,14,1)/SMA(TEMP2,14,1)*100,COLORFF8D1E;

30,DOTLINE;
50,DOTLINE;
70,DOTLINE;

N:=3;
A1:=REF(RSI1,N)=HHV(RSI1,2*N+1);
B1:=BACKSET(A1,N+1);
C1:=FILTER(B1,N);
PERIOD_TOP:=BARSLAST(REF(C1,1));

TOP_DIV:=REF(CLOSE,PERIOD_TOP+1)<CLOSE AND REF(RSI1,PERIOD_TOP+1)>RSI1 AND C1;
DRAWLINE(REF(C1,1),REF(RSI1,1),FILTER(TOP_DIV,5),RSI1,0),COLORBLUE,LINETHICK3;
FILLRGN(RSI1,70,RSI1>=70),COLORRED;

A2:=REF(RSI1,N)=LLV(RSI1,2*N+1);
B2:=BACKSET(A2,N+1);
C2:=FILTER(B2,N);
PERIOD_BOT:=BARSLAST(REF(C2,1));

BOT_DIV:=REF(CLOSE,PERIOD_BOT+1)>CLOSE AND REF(RSI1,PERIOD_BOT+1)<RSI1 AND C2;
DRAWLINE(REF(C2,1),REF(RSI1,1),FILTER(BOT_DIV,5),RSI1,0),COLORRED,LINETHICK3;
FILLRGN(RSI1,30,RSI1<=30),COLORGREEN;
"""