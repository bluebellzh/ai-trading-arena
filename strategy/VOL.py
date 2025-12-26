from strategy.Strategy import Strategy
from MyTT import CROSS, MA, REF, FILTER, WMA, HHV
import numpy as np

class VOL(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        if self.argValue("multiple", None):
            return self._multiple(df.VOL)
        elif self.argValue("GoldVolr", False):
            return self._gold_volume_pillar(df.OPEN, df.CLOSE, df.HIGH, df.LOW, df.VOL)

        VOLA=df.VOL*df.CLOSE
        d=self.argValue("params",[5,10,20])
        mavals = []
        for i in range(0,len(d)):
            tmp=MA(VOLA, d[i])
            mavals.append(tmp)

        if self.argValue("cross",False):
            return self._maCross(mavals)
        return False

    def findSell(self, df, info):
        return False

    # 黄金柱筛选条件：满足10日内最大成交量、倍量以及收盘价高于WMA(8)和开盘价
    # https://discord.com/channels/898763842992095262/964102962383306802/1301544180417302661
    # credit to Koala
    def _gold_volume_pillar(self, OPEN, CLOSE, HIGH, LOW, VOL):
        var1 = (3 * CLOSE + HIGH + LOW + 2 * OPEN) / 7
        var2 = WMA(var1, 8)
        max_vol_10d = HHV(VOL, 10)

        cond1 = (VOL == max_vol_10d)  # 成交量为最近10天最高
        cond2 = VOL > 2 * REF(VOL, 1)  # 成交量为前一天的2倍
        cond3 = (CLOSE > var2) & (CLOSE > OPEN)  # 收盘价高于WMA(8)且高于开盘价
        gold_vol_cond = cond1 & cond2 & cond3  # 满足所有条件
        filtered_gold_vol = FILTER(gold_vol_cond, 5)  # 信号延续5天
        return filtered_gold_vol.iloc[-1]  # 返回最后一天是否满足黄金柱条件

    def _maCross(self,mavals):
        if len(mavals) < 2:
            return False
        condition = CROSS(mavals[0], mavals[1])
        if len(mavals) > 2:
            for i in range(1,len(mavals)-1):
                condition = condition & CROSS(mavals[i][-1], mavals[i+1][-1])
        if condition[-1]:
            return True
    
    def _multiple(self, VOL):
        N=self.argValue("multiple", 2)
        cond = VOL >= (REF(VOL,1) * N)
        #From koala HVOL
        filtered_vol = FILTER(cond, 5)  # 延续信号过滤5天
        if filtered_vol.iloc[-1]:
            return True
        return False
