import pandas as pd
from strategy.Strategy import Strategy
from MyTT import CCI as cci,CROSS,REF,BARSLAST,MA,EMA
import numpy as np

# Commodity Channel Index 
# def CCI_cal(data, ndays):
#     TP = (data['High'] + data['Low'] + data['Close']) / 3
#     sma = TP.rolling(ndays).mean()
#     #mad= mad_helper(TP.rolling(ndays))
#     #mad= TP.rolling(ndays).apply(lambda x: mad_helper(pd.Series(x)))
#     mad = TP.rolling(ndays).apply(lambda x: (pd.Series(x)-pd.Series(x).mean()).abs().mean())
#     data['CCI'] = (TP - sma) / (0.015 * mad)
#     return data

class CCI(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        CCI_periods=self.argValue("period",84)  #32 and MA20 短线;89, default: 14
        window_length = self.argValue("window",4)
        threshold = self.argValue("threshold", 100)
        negThreshhold = 0-threshold

        # NI = CCI_cal(df1, CCI_periods)
        # CCI = NI['CCI']
        cci_val=cci(df.CLOSE,df.HIGH,df.LOW,CCI_periods)

        if self.argValue("cd7",False):
            return self._cd7(df)
        if self.argValue("emaCCI",False):
            return self._emaCCI(cci_val,window_length,negThreshhold)
        if self.argValue("greater", False):
            return self._greater(cci_val,threshold)
        if self.argValue("jxbd", False):
            return self._jxbd(cci_val,df.CLOSE,df.LOW,df.HIGH)
        if self.argValue("less", False):
            return self._less(cci_val,negThreshhold)
        cond=CROSS(cci_val,negThreshhold)
        if cond[-1]:
            return True

        return False
    
    def _cd7cci(self, df):
        CLOSE = df.CLOSE
        OPEN = df.OPEN
        HIGH = df.HIGH
        LOW = df.LOW

        price1 = []
        price2 = []
        for index, row in df.iterrows():
            if (row['HIGH']>row['CLOSE'] and row['CLOSE']>row['OPEN']) or (row['HIGH']>row['OPEN'] and row['OPEN']>=row['CLOSE']):
                price1.append(row['CLOSE'])
                #df.at[index,'cci1'] = row['CLOSE']
            else:
                price1.append(row['HIGH'])
                #df.at[index,'cci1'] = row['HIGH']

            if (row['LOW']<row['CLOSE'] and row['CLOSE']<row['OPEN']) or (row['LOW']<row['OPEN'] and row['OPEN']<=row['CLOSE']):
                price2.append(row['CLOSE'])
                #df.at[index,'cci2'] = row['CLOSE']
            else:
                price2.append(row['LOW'])
                #df.at[index,'cci2'] = row['LOW']

        df1 = pd.DataFrame(price1, columns=['cci1'])
        df2 = pd.DataFrame(price2, columns=['cci2'])
        PRICE1 = df1.cci1
        PRICE2 = df2.cci2
        TYP=PRICE1 + PRICE2/3
        CCI=(TYP-MA(TYP,36))/(0.015*AVEDEV(TYP,36))
        CCI1=EMA(CCI,4)
        return CCI1

    def _cd7(self, df):
        CCI1=self._cd7cci(df)
        if CROSS(CCI1,-150)[-1]:
            return True

        return False
    
    def _emaCCI(self,cci_val, window_length, negThreshhold):
        emaCCI = cci_val.ewm(span=window_length, adjust=False).mean()
        #cond=CROSS(emaCCI,negThreshhold)
        # if cond[-1]:
        #     return True
        if emaCCI.iloc[-1]>negThreshhold and emaCCI.iloc[-2]<negThreshhold:
            return True
        # for k in range(2):
        #     cond1 = emaCCI.iloc[-k-1]>negThreshhold and emaCCI.iloc[-k-2]<negThreshhold
        #     #add a few lines codes to filter stocks whose last close price is higher than MA(120):
        #     #if cond1:
        #     #   df['ma120']=df['Close'].rolling(120).mean()
        #     #   lastclose=df['Close'][-1]
        #     #   last123ma=df['mal'][-1]
        #     #   cond2=lastclase>last120ma
        #     #   if cond2:
        #     #       exportList.append(stock) 
        #     if cond1:
        #         break
        # if (cond1):
        #     return True
        return False

    def _greater(self,cci_val, threshhold):
        cond=cci_val>threshhold
        if cond.iloc[-1]:
            return True

    def _jxbd(self, cci_val, C,L,H):
        下跌缺口=H<REF(L,1)
        AA=BARSLAST(下跌缺口)
        极限K线=(AA<=2) & (cci_val<=-200)

        BB=BARSLAST(极限K线<REF(极限K线,1))
        激进买入0=(BB<2) & (cci_val>-200)
        激进买入10=REF(激进买入0,1)
        激进买入1=np.logical_not(激进买入10)
        激进买入=激进买入0 & 激进买入1
        if 激进买入.iloc[-1]:
            return True

        稳健买入0=(BB<5) & (cci_val>-100)
        稳健买入10=REF(稳健买入0,1)
        稳健买入1=np.logical_not(稳健买入10)
        稳健买入=稳健买入0 & 稳健买入1

        if 稳健买入.iloc[-1]:
            return True
        return False

    def _less(self,cci_val, negThreshhold):
        cond=cci_val<negThreshhold
        if cond.iloc[-1]:
            return True
