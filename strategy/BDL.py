from strategy.Strategy import Strategy
from MyTT import SMA, EMA, REF, MA, MAX, ABS, AVEDEV, CROSS, LLV, HHV
import numpy as np

class BDL(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        if len(df) < 7:
            return False
        C = df.CLOSE
        L = df.LOW
        H = df.HIGH
        V = df.VOL

        空头区=H-C
        多头区=C-L
        长度=H-L

        空头比例=空头区/长度
        多头比例=1-空头比例
        AA=V*多头比例

        PriceBDL=self.argValue("PriceBDL", False)

        if PriceBDL:
            真阴线=C<REF(C,1)
            if (AA.iloc[-2] > AA.iloc[-3]) and (AA.iloc[-1] > AA.iloc[-2]) \
            and 真阴线.iloc[1] and 真阴线.iloc[-2] and 真阴线.iloc[-3]:
                return True
        else:
            #叱咤风云霸凌宵 - 正反分形
            #三天多方量能递增，中间两天多方量能递减(低于前面最高），最后两天多方量能递增
            if  (AA.iloc[-6] > AA.iloc[-7]) and (AA.iloc[-5] > AA.iloc[-6]) and (AA.iloc[-4] < AA.iloc[-5]) \
                and (AA.iloc[-3] < AA.iloc[-4]) and (AA.iloc[-2] > AA.iloc[-3]) and (AA.iloc[-1] > AA.iloc[-2]):
                return True
        return False

    def findSell(self, df, info):
        return False
