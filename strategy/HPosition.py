from strategy.Strategy import Strategy
from MyTT import EMA, CROSS, REF
from libs.MyTA import slope
import pandas as pd

class HPosition(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        if self.argValue("hoala",False):
            return self._hoala(df)
        hpos1, hpos2 = self._hpos(df, info)
        if self.argValue("strong", False):
            return self._strong(hpos1, hpos2, df.CLOSE)
        if self.argValue("blackhorse", False):
            return self._blackhorse(hpos1, hpos2)
        AB = CROSS(hpos1, hpos2)
        if  AB.size > 0 and AB[-1]:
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
    
    def _strong(self,hpos1,hpos2,C):
        AB = hpos1>hpos2
        if  AB.size > 0 and AB[-1] and C.iloc[-1] > hpos1[-1]:
            return True
        return False

    def _blackhorse(self,hpos1,hpos2):
        HPOSMA=EMA(hpos2,20)
        AB = CROSS(hpos1, hpos2)
        AB1 = CROSS(REF(hpos1,1),REF(hpos2,1))
        AB2 = CROSS(REF(hpos1,2),REF(hpos2,2))
        cond1 = hpos2 > HPOSMA
        cond2 = HPOSMA > REF(HPOSMA,1)
        cond3 = hpos2 > REF(hpos2, 1)
        slope_1 = slope(hpos1, 3)
        slope_2 = slope(hpos2, 3)
        slope_green = slope(HPOSMA, 3)
        if  (AB[-1] or AB1[-1] or AB2[-1]) and cond1[-1] and cond2[-1] and cond3[-1] and slope_green > 0 and slope_1 > 0 and slope_2 > 0:
            return True
        return False

    #https://discord.com/channels/898763842992095262/964102962383306802/1339622405483790338
    def _hoala(self, df):
        try:
            # 获取输入数据的各列
            HIGH = df['HIGH'].values
            LOW = df['LOW'].values
            CLOSE = df['CLOSE'].values

            if len(CLOSE) < 60:  # 至少需要60天的数据
                raise ValueError("Data length is too short to calculate HLJC conditions.")

            # 计算辅助变量
            # 快线：EMA((CLOSE + LOW) / 2, 6)
            fast_line = pd.Series((CLOSE + LOW) / 2).rolling(6).mean()

            # 均衡线：EMA(EMA((CLOSE + LOW) / 2, 1), 19)
            equilibrium_line = pd.Series((CLOSE + LOW) / 2).rolling(1).mean().rolling(19).mean()

            # 生命线：EMA(EMA((LOW + CLOSE + HIGH) / 3, 20), 20)
            life_line = pd.Series((LOW + CLOSE + HIGH) / 3).rolling(20).mean().rolling(20).mean()

            # 定义选股条件
            # 条件1：快线上穿均衡线
            condition_1 = (fast_line.iloc[-2] <= equilibrium_line.iloc[-2]) and (
                        fast_line.iloc[-1] > equilibrium_line.iloc[-1])

            # 条件2：收盘价上穿生命线
            condition_2 = (CLOSE[-2] <= life_line.iloc[-2]) and (CLOSE[-1] > life_line.iloc[-1])

            # 合并条件
            selected = condition_1 and condition_2

            # 返回选股结果
            return selected

        except KeyError as e:
            print(f"KeyError: {e}")
            return False
        except Exception as e:
            print(f"An error occurred: {e}")
            return False