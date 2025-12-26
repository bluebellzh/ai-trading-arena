import pandas as pd
import talib
import math
from strategy.Strategy import Strategy
from MyTT import REF,CROSS,MAX,EVERY,MIN
from libs.MyTA import calculate_ma_slope, slope
import numpy as np

# 发财线
def calculate_hma(data, period):
    """Calculate Hull Moving Average (HMA) of given period for the data."""
    # Function to calculate weighted moving average
    def weighted_moving_average(data, period):
        weights = np.arange(1, period + 1)  # Increasing weights
        return data.rolling(window=period).apply(lambda x: np.dot(x, weights) / weights.sum(), raw=True)
    
    # Calculating weighted moving average
    wma_half_period = weighted_moving_average(data, int(period / 2)) * 2
    wma_full_period = weighted_moving_average(data, period)
    
    # Calculating the raw HMA
    raw_hma = wma_half_period - wma_full_period
    
    # Final HMA calculation with square root period smoothing
    return weighted_moving_average(raw_hma, int(np.sqrt(period)))

def peak_trough_peak_hma(data, begin, end, peak_allowance, peak_trough_ratio, days=4):
    # Calculate HMA3 for the data series using 'Close' prices
    data['HMA'] = calculate_hma(data['Close'], days)
    #data['HMA3'] = hma(data['Close'], 3)

    # Ensure the end index is greater than the begin index and within the range of the DataFrame
    if end <= begin or end > len(data):
        return False, None

    # Identify the right peak as the initial peak, located at 'begin' bars from the right
    right_peak_index = -begin
    right_peak = data['HMA'].iloc[right_peak_index]

    # Start search for the left peak at least 3 bars after 'begin'
    for i in range(begin + 3, end):
        left_peak_index = -i
        left_peak = data['HMA'].iloc[left_peak_index]
        
        # Search for a trough between 'begin' and 'i - 1'
        for j in range(begin + 3, i):
            trough_index = -j
            trough = data['HMA'].iloc[trough_index]
            # Check if the found peaks and trough meet the criteria
            if ((1 - peak_allowance) * left_peak <= right_peak <= (1 + peak_allowance) * left_peak and
                left_peak / trough >= peak_trough_ratio):
                # Index of the left peak is returned as positive relative to the end
                return True, i  

    return False, None

class FCX(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            CLOSE = df.CLOSE
            params=self.argValue("params",[21,88])
            if not isinstance(params, list) or len(params) < 1:
                print("argument must be a list with at least 1 integer, for example [88] or [21,88]")
                return False
            if len(df) < params[len(params)-1]:
                print(F"df size is less than {params[1]}")
                return False
            if len(params)==1:
                params.append(params[0])
            if self.argValue("doubleBottom", False):
                return self._doubleBotton(df,params[0])
            hma_array = [self.hma(df, info, params[0])]
            if params[0] != params[1]:
                hma_array.append(self.hma(df, info, params[1]))
            if self.argValue("breakUp"):
                return self._breakUp(hma_array[0],CLOSE, df.LOW, df.HIGH)
            if self.argValue("breakUpDragon"):
                return self._breakUpDragon(hma_array[0],df.OPEN,CLOSE)
            if self.argValue("angle", False):
                return self._angle(hma_array[0])
            if self.argValue("bullish", False):
                return self._bullish(hma_array)
            if self.argValue("cross"):
                return self._cross(hma_array)
            if self.argValue("priceCross",False):
                return self._priceCross(hma_array[0],CLOSE)
            if self.argValue("priceGreater",False):
                return self._priceGreater(hma_array,CLOSE)
            if self.argValue("TFY", False):
                return self._TFY(CLOSE,df.OPEN,hma_array)
            return False
        except IndexError:
            return False

    def findSell(self, df, info):
        try:
            hma8 = self.hma(df, info, 8)
            hma21 = self.hma(df, info, 21)
            # 判断UP
            F = CROSS(hma21, hma8)[-1]
            if hma8.iloc[-1]<hma21.iloc[-1] and hma8.iloc[-2]>=hma21.iloc[-2]:
                return True
        except IndexError:
            return False

    def hma(self, df, info, N):
        CLOSE = df.CLOSE

        # 最近10天都在发财线之下
        # S = slice(-10, -1)

        # 计算发财线
        mid = talib.WMA(CLOSE, N/2)
        wma = talib.WMA(CLOSE, N)
        temp = 2*mid - wma
        hma = talib.WMA(temp, int(math.sqrt(N)))
        return hma

    def _angle(self,HMA_N):
        HMA_N1=REF(HMA_N,1)
        tmp=HMA_N/HMA_N1
        tmp1=tmp-1
        #print(type(tmp1))
        发财线角度=math.atan(tmp1.iloc[-1]*100)*180/3.1415926
        发财线角度1=math.atan(tmp1.iloc[-2]*100)*180/3.1415926
        发财线角度转正买=(发财线角度>0) and (发财线角度1<0)
        if 发财线角度转正买:
                return True
        return False

    def _breakUp(self,HMA,C,L,H):
        H2 = REF(H,2)
        H4 = REF(H,4)
        L4 = REF(L,4)
        L3 = REF(L,3)
        L2 = REF(L,2)
        L1 = REF(L,1)
        #{3日底分型}
        AA=(L2>=L1) & (L1<L) & (C>H2) & CROSS(C,HMA)[1:]; #{强势3日底分型突破发财线}
        if AA.iloc[-1]:
            return True

        #{5日底分型}
        BB=(L4>L2) & (L3>=L2) & (L2<L1) & (L2<L) & (C>MAX(H4,REF(H,3))) & CROSS(C,HMA)[1:]; #{强势5日底分型突破发财线}
        if BB.iloc[-1]:
            return True
        
        #{7日底分型}
        CC=(REF(L,6)>L3) & (REF(L,5)>L3) & (L4>=L3) & (L3<L2) & (L3<L1) & (L3<L) & (C>MAX(REF(H,6),MAX(REF(H,5),H4))) & CROSS(C,HMA)[1:]; #{强势7日底分型突破发财线}
        if CC.iloc[-1]:
            return True
        return False
    #真龙启动
    # 3    1
    #   2
    # 2号线在3号线实体的下方；1号收盘价在2号实体上方；3和2不分阴阳，1号为阳线
    # 1号收盘在发财线上方 2号实体下方在发财线下方
    def _breakUpDragon(self,HMA,O,C):
        实体上方2=MAX(REF(C,1),REF(O,1))
        实体下方3=MIN(REF(C,2),REF(O,2))
        #{3日真龙底分型}
        AA=(实体上方2<实体下方3) & (C>实体上方2) & (C>O) & (实体上方2<HMA) & (C>HMA)
        if AA.iloc[-1]:
            return True
        return False

    def _bullish(self,hma_array):
        for val in hma_array:
            if val.iloc[-1]<val.iloc[-2]:
                return False
        return True

    def _doubleBotton(self, df, days):
        df = self.YahooDf(df)
        if len(df) < 200:
            #print(f"Not enough data for {stock}, skipping...")
            return False

        # skip bearish stocks
        ma120, ma120_slope = calculate_ma_slope(df['Close'], 120, 2)
        if not (ma120_slope >= 0 and df['Close'].iloc[-1] > ma120.iloc[-1] and df['Close'].iloc[-1] > df['Close'].iloc[-2]) :
            return False

        # find stock with first bottom
        ptp1, ptp_index1 = peak_trough_peak_hma(data=df, begin=2, end=40, peak_allowance=0.01, peak_trough_ratio=1.1) #最大峰值誤差=1%; 最小落差=20%
        if ptp1 and  df['Close'].iloc[-1] > df['Close'].iloc[-2]:
        # find stock with second bottom    
            ptp2, ptp_index2 = peak_trough_peak_hma(data=df, begin=ptp_index1, end=100, peak_allowance=0.01, peak_trough_ratio=1.1) #最大峰值誤差=1%；最小落差=10%
            if ptp2:
                #print(f"3rd peak index@{ptp_index2}; 2nd valley width={ptp_index2 - ptp_index1}")
                #print(f"2nd valley detected @{ptp_index2} for {stock}.")
                return True

        return False

    def _cross(self,hma_array):
        if hma_array[0].iloc[-1]>hma_array[1].iloc[-1] and hma_array[0].iloc[-2]<=hma_array[1].iloc[-2]:
            return True
        return False  

    def _priceCross(self,hma,CLOSE):
        # 最近10天都在发财线之下
        d=self.argValue("recentDays",10)
        S = slice(-d, -1)
        if all(hma[S] > CLOSE[S]) and hma.iat[-1] < CLOSE.iat[-1]:
            return True
        return False

    def _priceGreater(self,hma_array,C):
        for val in hma_array:
            if C.iloc[-1] < val.iloc[-1]:
                return False
        return True

    def _TFY(self, C, O, hma_array):
        C1=REF(C,1)
        HMA21=hma_array[0]
        HMA88=hma_array[1]
        C1_HMA21=C1<REF(HMA21,1)
        C1_HMA21_3D=EVERY(C1_HMA21,3)

        大阳线=(C/C1>1.05) & (C>O)

        宽松腾飞阳0=(EVERY(REF(C,2)<REF(HMA21,2),3) | EVERY(REF(HMA88,1)<REF(HMA88,2),3)) & (C>MAX(HMA21,HMA88)) & 大阳线
        宽松腾飞阳1=REF(宽松腾飞阳0,1)
        宽松腾飞阳N1=np.logical_not(宽松腾飞阳1)
        宽松腾飞阳=宽松腾飞阳0 & 宽松腾飞阳N1
        if 宽松腾飞阳.iloc[-1]:
            return True

        C1=REF(C,1)
        C1_HMA21=C1<REF(HMA21,1)
        C1_HMA21_3D=EVERY(C1_HMA21,3)
        严格腾飞阳=C1_HMA21_3D & (HMA21<HMA88) & (O<HMA21) & (C>HMA88) & 大阳线

        if 严格腾飞阳.iloc[-1]:
            return True
        return False

    def _trendUp(self,hma):
        hma1 = REF(hma, 1)
        # 判断UP
        cond=hma>hma1
        #if cond.iloc[-1] > hma.iloc[-2] and hma.iloc[-2] <= hma.iloc[-3]:
        if cond.iloc[-1] and not cond.iloc[-2]:
            return True
        return False
