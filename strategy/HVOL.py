from strategy.Strategy import Strategy
from MyTT import REF, MA,WMA,HHV,FILTER
#https://discord.com/channels/898763842992095262/898763948801794048/1168802441869926461

class HVOL(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        # 确保 info 是有效的字典
        if info is None:
            info = {}

        # 获取近几天的形态参数
        # recent_day = info.get('recent_day', 1)  # 默认为1天

        # 计算 OPEN, CLOSE 和 VOL
        OPEN = df.OPEN
        CLOSE = df.CLOSE
        VOL = df.VOL
        HIGH = df.HIGH
        LOW = df.LOW

        # 计算 MA20
        #MA20 = MA(CLOSE, 20)

        # 计算倍量柱条件
        var1 = (3 * CLOSE + HIGH + LOW + 2 * OPEN) / 7
        var2 = WMA(var1, 8)
        max_vol_10d = HHV(VOL,10)
        cond1 = (VOL == max_vol_10d)  # 当前成交量等于过去10天的最高成交量
        cond2 = VOL > 2 * REF(VOL, 1)  # 当前成交量大于前一日成交量的2倍
        cond3 = (CLOSE > var2) & (CLOSE > OPEN)  # 收盘价大于计算的 WMA 和开盘价
        cond = cond1 & cond2 & cond3
        GOLD_VOL=FILTER(cond,5)
        if GOLD_VOL.iloc[-1]:
            return True
        # 判断股价是否上穿 MA20 或者在 MA20 之上
        #price_above_ma20 = (CLOSE > MA20) | ((REF(CLOSE, 1) < MA20) & (CLOSE > MA20))

        # 结合倍量柱条件
        #final_condition = close_up & gold_vol

        # 判断在近 recent_day 天内是否有符合条件的形态
        # result = False
        # for i in range(recent_day):
        #     #shifted_condition = final_condition.shift(i)
        #     if gold_vol.any():
        #         result = True
        #         break

        # 返回信号
        return False
