from strategy.Strategy import Strategy
from MyTT import SMA, EMA, REF, MA, MAX, ABS, AVEDEV, CROSS, LLV, HHV, WMA, RSI, BARSLAST
from libs.MyTA import LAST
import numpy as np

class QRW(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        C = df.CLOSE
        np.seterr(divide='ignore', invalid='ignore')
        rsi = RSI(C)
        if np.isnan(rsi).all():
            return False
        rsiIndex = RSI(self.indexDF.CLOSE)
        if len(rsi) < len(rsiIndex):
            rsiIndex = rsiIndex[-len(rsi):]
        strong=rsi>rsiIndex
        if np.all(strong[-10:]==True):
            return True
        return False

'''
强弱王
// This Pine Script™ code is subject to the terms of the Mozilla Public License 2.0 at https://mozilla.org/MPL/2.0/
// © algotraderdev
// 注：默认使用 SPX 作为参照组，可以在设置界面改成其它标的

//@version=5
indicator('RSI Comparison')

string SYMBOL = input.symbol('SP:SPX', 'Symbol')
int LEN = input.int(14, 'Length')

float rsi = ta.rsi(close, LEN)
float rsi2 = request.security(SYMBOL, timeframe.period, rsi)

p1 = plot(rsi, 'RSI', color.white)
p2 = plot(rsi2, 'RSI2', color.yellow)
fill(p1, p2, rsi >= rsi2 ? color.red : color.green)

'''