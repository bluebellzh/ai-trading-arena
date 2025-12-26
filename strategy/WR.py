from strategy.Strategy import Strategy
from MyTT import REF, CROSS, EXIST, ABS
from MyTT import WR as WilliamsR, HHV,LLV,EXIST
import numpy as np
import pandas as pd

class WR(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    #https://discord.com/channels/898763842992095262/964102962383306802/1288517809080373352
    def find(self, df, info):
        try:
            if self.argValue("sticky", False):
                return self._sticky(df)

            N=self.argValue("params",[21,42])
            # high_price = df['HIGH'].values  # 当日最高价
            # low_price = df['LOW'].values  # 当日最低价
            # close_price = df['CLOSE'].values  # 当日收盘价

            # if len(close_price) < N[1]:
            #     raise ValueError("Data length is too short to calculate WR2.")

            # # 计算WR1和WR2
            # HHV_N2 = pd.Series(high_price).rolling(window=N[1]).max().values
            # LLV_N2 = pd.Series(low_price).rolling(window=N[1]).min().values
            # WR2 = 100 * (HHV_N2 - close_price) / (HHV_N2 - LLV_N2)

            # # 计算买入条件：WR2 下穿 80，50
            threshold=self.argValue("cross",80)
            # buy_signal = (WR2 < threshold) & (np.roll(WR2, 1) > threshold)

            # # 返回最后一天的买入条件
            # return buy_signal[-1]
            WR1,WR2=self.WRVal(df,N)
            if WR2.iloc[-1]<threshold and WR2.iloc[-2]>threshold:
                return True
            return False
        except KeyError as e:
            print(f"KeyError: {e}")
            return False
        except Exception as e:
            from libs.util import log_exception
            log_exception(e=e, msg={stock})

    def _sticky(self, df):
        try:
            # N1 = 21  # WR1的周期
            # N2 = 42  # WR2的周期
            N=self.argValue("params",[21,42])
            N1=N[0]
            N2=N[1]
            high_price = df['HIGH'].values
            low_price = df['LOW'].values
            close_price = df['CLOSE'].values

            # 计算WR1和WR2
            WR1 = 100 * (HHV(high_price, N1) - close_price) / (HHV(high_price, N1) - LLV(low_price, N1))
            WR2 = 100 * (HHV(high_price, N2) - close_price) / (HHV(high_price, N2) - LLV(low_price, N2))

            # 买入条件
            Z = (CROSS(80, WR1)) & (WR2 < 80) & (EXIST(WR2 > 80, int(N1 / 2)) | ((WR1 < 80) & CROSS(80, WR2)))

            # 粘合条件
            DIFF = 3
            粘合 = np.any([ABS(REF(WR1, i) - REF(WR2, i)) <= DIFF for i in range(1, 5)])

            # 返回选股信号
            if Z[-1] and 粘合:
                return True

            return False
        except KeyError as e:
            print(f"KeyError: {e}")
            return False
        except Exception as e:
            from libs.util import log_exception
            log_exception(e=e, msg={stock})

    # def _sticky(self, df):
    #     N=self.argValue("params",[21,42])
    #     WR1,WR2 = self.WRVal(df, N)
    #     F1 = CROSS(80,WR1)
    #     F1 = np.delete(F1,0)
    #     F2 = WR2<80
    #     F30 = WR2>80
    #     F3 = EXIST(F30,int(N[0]/2))
    #     F4=WR1<80
    #     F5=CROSS(80,WR2)
    #     F5 = np.delete(F5,0)
    #     F61 = F1&F2
    #     F6 = F61 & F3
    #     F7 = F4 & F5
    #     Z= F6 | F7

    #     F1=CROSS(20,WR1)
    #     F1 = np.delete(F1,0)
    #     F2 = WR2>20
    #     F3= EXIST(WR2<20,int(N[0]/2))
    #     F4  = CROSS(WR2,20)
    #     F4 = np.delete(F4,0)
    #     T0 = F1 & F2 & F3
    #     T1 = F2 & F4
    #     T = T0 | T1

    #     粘合4=ABS(REF(WR1,4)-REF(WR2,4))
    #     粘合3=ABS(REF(WR1,3)-REF(WR2,3))
    #     粘合2=ABS(REF(WR1,2)-REF(WR2,2))
    #     粘合1=ABS(REF(WR1,1)-REF(WR2,1))

    #     DIFF=3
    #     F1=粘合1 <= DIFF
    #     F2=粘合2 <= DIFF
    #     F3=粘合3 <= DIFF
    #     F4=粘合4 <= DIFF
    #     粘合=F1 | F2 | F3 | F4

    #     COND=Z & 粘合
    #     if COND.iloc[-1]:
    #         return True
    #     return False

    def findSell(self, df, info):
        return False

    def WRVal(self, df, N):
        CLOSE = df.CLOSE
        LOW = df.LOW
        HIGH = df.HIGH
        #with np.errstate(divide='ignore',invalid='ignore'):
        return WilliamsR(CLOSE,HIGH,LOW, N[0], N[1])

'''
{
根据图中的双线WR，一条是21日线，一条是42日线，双线在90以上顶部显示“买”，
双线下跌到80顶部显示“追”；双线在10以下底部显示“卖”，双线上涨到20底部显示“逃”！
WR DEFAULT PARAMETER 10, 30
JG: 1,1,0
}
{N1:=21;N2:=42;
WR1:100*(HHV(HIGH,N1)-CLOSE)/(HHV(HIGH,N1)-LLV(LOW,N1)),COLORLIBLUE;
WR2:100*(HHV(HIGH,N2)-CLOSE)/(HHV(HIGH,N2)-LLV(LOW,N2)),COLORBROWN;
B:=WR1>90 AND WR2>90;
Z:=(CROSS(80,WR1) AND WR2<80 AND EXIST(WR2>80,N1/2)) OR (WR1<80 AND CROSS(80,WR2));
S:=WR1<10 AND WR2<10;
T:=(CROSS(20,WR1) AND WR2>20 AND EXIST(WR2<20,N1/2)) OR (WR1>20 AND CROSS(WR2,20));


DRAWTEXT(B,90,'买'),DRAWABOVE,COLORGREEN;
DRAWTEXT(Z,80,'追'),DRAWABOVE,COLORCYAN;
DRAWTEXT(S,10,'卖'),COLORRED;
DRAWTEXT(T,20,'逃'),COLORMAGENTA;
21,  42 - CHERRY
JOSIE - 13, 30
DEFAULT - 6, 10
}

N1D:=13;N2D:=30;

N1:=IF(JG>0,21,N1D);
N2:=IF(JG>0,42,N2D);

WR1:100*(HHV(HIGH,N1)-CLOSE)/(HHV(HIGH,N1)-LLV(LOW,N1)),COLORLIBLUE;
WR2:100*(HHV(HIGH,N2)-CLOSE)/(HHV(HIGH,N2)-LLV(LOW,N2)),COLORBROWN;

Z:=(CROSS(80,WR1) AND WR2<80 AND EXIST(WR2>80,N1/2)) OR (WR1<80 AND CROSS(80,WR2));
T:=(CROSS(20,WR1) AND WR2>20 AND EXIST(WR2<20,N1/2)) OR (WR1>20 AND CROSS(WR2,20));

粘合4:=ABS(REF(WR1,4)-REF(WR2,4));
粘合3:=ABS(REF(WR1,3)-REF(WR2,3));
粘合2:=ABS(REF(WR1,2)-REF(WR2,2));
粘合1:=ABS(REF(WR1,1)-REF(WR2,1));

DIFF:=3;
粘合:=粘合1 <= DIFF OR 粘合2 <= DIFF OR 粘合3 <= DIFF OR 粘合4 <= DIFF;

DRAWTEXT(Z AND 粘合,80,'B'),DRAWABOVE,COLORCYAN;
DRAWTEXT(T AND 粘合,20,'S'),COLORMAGENTA;

'''