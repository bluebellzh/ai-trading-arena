from MyTT import MA, CROSS, MAX, EVERY, MIN, REF,ABS,HHV,LLV,COUNT,AVEDEV,BARSLAST,EXIST,EMA,BARSSINCEN,IF
from libs.MyTA import slope
from strategy.Strategy import Strategy
from libs.MyTA import FINDLOWBARS,FINDLOW, downward_pointer, green_candle, find_min_low, find_max_high, pin_bar, shooting_star,calculate_ma_slope
from libs.MyTA import find_yi_zi_board,find_strict_gap_up,find_loose_gap_up,REFV
import numpy as np
import talib

class K(Strategy):
    def __init__(self, *args):
        super().__init__(*args)

    def find(self, df, info):
        try:
            if self.argValue("1PEnveplopN", 0):
                return self._1PEnveplopN(df.CLOSE, df.OPEN)
            if self.argValue("3P1N", 0):
                return self._3P1N(df.CLOSE,df.OPEN, df.VOL)
            if self.argValue("blackGreenSun", False):
                return  self._blackGreenSun(df)
            if self.argValue("blacksun", False):
                return  self._blacksun(df)
            if self.argValue("breakOut", False):
                return self._breakOut(df.CLOSE, df.OPEN,df.HIGH, df.LOW)
            if self.argValue("breakSideways", False):
                return self._breakSideways(df.CLOSE, df.OPEN,df.HIGH)
            if self.argValue("bearishPattern", False):
                return self._bearishPattern(df)
            if self.argValue("bigPositive", 0):
                return self._bigPositive(df.CLOSE)
            if self.argValue("bullishPattern", False):
                return self._bullishPattern(df)
            if self.argValue("doubleBreakup",False):
                return self._doubleBreakup(df.CLOSE,df.HIGH,df.LOW)
            if self.argValue("doublepin", False):
                return  self._doublepin(df)
            if self.argValue("doubletomb", False):
                return  self._doubletomb(df)
            if self.argValue("green", False):
                return  green_candle(self.YahooDf(df), 1)
            if self.argValue("harami", False):
                return self._harami(df.OPEN,df.HIGH,df.LOW,df.CLOSE)
            if self.argValue("hammer", False):
                return self._hammer(df.OPEN,df.HIGH,df.LOW,df.CLOSE)
            if self.argValue("hammerLong", False):
                return self._hammerLong(df.OPEN,df.HIGH,df.LOW,df.CLOSE,self.YahooDf(df))
            if self.argValue("hmyx", False):
                return self._hmyx(df.OPEN,df.CLOSE,df.HIGH,df.LOW)            
            if self.argValue("longHuiTou", False):
                return self._longHuiTou(df.OPEN,df.CLOSE)            
            if self.argValue("pdf", False):
                return self._pdf(df)
            if self.argValue("qzdb", False):
                return self._qzdb(df.OPEN,df.CLOSE,df.LOW)
            if self.argValue("range", None):
                return self._range(df.HIGH, df.LOW)
            if self.argValue("singlePin",False):
                return self._singlePin(df)
            if self.argValue("singlePositive",False):
                return self._singlePositive(df.OPEN,df.CLOSE,df.HIGH,df.LOW)
            if self.argValue("singleTomb",False):
                return self._singleTomb(df)
            if self.argValue("smallCandle",0) > 0:
                return self._smallCandle(df,self.argValue("smallCandle",0))            
            if self.argValue("sticky", False):
                return self._sticky(df.CLOSE, df.HIGH, df.LOW)
            if self.argValue("GapUp", False):
                # 设置最小跳空幅度，默认为 0.5%
                open_price = df['OPEN'].values
                low_price = df['LOW'].values  # 当日最低价
                high_price = df['HIGH'].values  # 当日最高价
                close_price = df['CLOSE'].values  # 当日收盘价
                min_gap_percentage = self.argValue("MinGapPercentage", 0.005)
                if self.argValue("Strict", False):
                    return find_strict_gap_up(open_price, low_price, high_price, close_price, min_gap_percentage)
                elif self.argValue("Loose", False):
                    return find_loose_gap_up(open_price, high_price, close_price, min_gap_percentage)
                elif self.argValue("YiZiBoard", False): #一字板常用于A股
                    return find_yi_zi_board(open_price, low_price, high_price, close_price, min_gap_percentage)
            return False
        except IndexError:
            return False

    def _1P3N(self, C, O, L):
        #三阴不破阳
        C1=REF(C,1)
        A1=(C<C1) & (C<O)
        A2=(C/C1>1.05) & (C>O)
        A3=LLV(C,3)>REF(L,3)
        XG=(COUNT(A1,3)==3) & (COUNT(A2,4)==1) & A3
        if XG[-1]:
            return True
        return False

    def _1PEnveplopN(self,C,O):
        N=self.argValue("1PEnveplopN", 0)
        #C>O AND REF(EVERY(C<O,3),1) AND REF(C>O,4) 三阴转阳
        C1=REF(C,1)
        p=C>O
        cond1=REF(EVERY(C<O,N),1)
        cond1[0]=False
        cond2=REF(p,N+1)
        for i in range(N+1):
            cond2[i]=False
        cond3=C>REF(HHV(O,N),1)
        cond3[0]=False
        
        cond4=REF(EVERY(C<C1,N),1)
        cond4[0]=False
        cond=cond1 & cond2 & cond3 & cond4
        if cond.iloc[-1]:
            return True
        return False

    def _3P1N(self, C, O, V):
        #三阳一缩量阴
        _3P=EVERY(C>O,3) & EVERY(V>REF(V,1),3)
        _1N=(V<REF(V,1)) & C<O
        XG=REF(_3P,1) & _1N
        if XG.iloc[-1]:
            return True
        return False

    def _blackGreenSun(self, df):
        df1 = self.YahooDf(df)
        # calculate ma and slope
        ma60, ma60_slope = calculate_ma_slope(df1['Close'], 60, 3)          
                
        # Check red/green candle (gap up)      
        green_sun =  False
        red_sun = False
        if df1['Low'].iloc[-1] > 1.01 * df1['High'].iloc[-2]: #1% gap up
            #print(f"Gap_up stock: {stock}")
            if df1['Close'].iloc[-1] > df1['Open'].iloc[-1]: # green candle
                #print(f"Green candle: {stock}")
                green_sun = True
            elif (df1['Close'].iloc[-1] < df1['Open'].iloc[-1]): # red candle
                #print(f"Red candle: {stock}")
                red_sun =True
            
        # Check Volume V1/V2 > 1.2        
        #volume_increase = False
        volume_increase = (df1['Volume'].iloc[-2] != 0 and (df1['Volume'].iloc[-1] > df1['Volume'].iloc[-2] * 1.2)) #20% volume increase
        #volume_increase = True
            
        # Check if all conditions are met
        if ma60_slope >= 0 and volume_increase:
            if red_sun:
                return True
                #redSunList.append(stock)
            elif green_sun:
                return True
                #greenSunList.append(stock)    

        return False

    def _blacksun(self, df):
        df1 = self.YahooDf(df)
        ma60, ma60_slope = calculate_ma_slope(df1, 60, 3)
              
        # Check red/green candle (gap up)
        green_sun =  False
        red_sun = False
        if df1['Low'].iloc[-1] > 1.01 * df1['High'].iloc[-2]: #1% gap up, Robin: GAP is not needed, please see slides - 黑太阳拉升模型 
            #print(f"Gap_up stock: {stock}")
            if df1['Close'].iloc[-1] > df1['Open'].iloc[-1]: # green candle
                #print(f"Green candle: {stock}")
                green_sun = True
            elif (df1['Close'].iloc[-1] < df1['Open'].iloc[-1]): # red candle
                #print(f"Red candle: {stock}")
                red_sun =True
         
        # Check Volume V1/V2 > 1.2        
        volume_increase = False
        if  df1['Volume'].iloc[-2] != 0 and (df1['Volume'].iloc[-1] > df1['Volume'].iloc[-2] * 1.2): #20% volume increase
            volume_increase = True
        
        # Check if all conditions are met
        if ma60_slope >= 0 and volume_increase:
            if red_sun:
                #TODO for sell
                return False
                #redSunList.append(stock)
            elif green_sun:
                return True
        return False

    def _breakOut(self,C,O,H,L):
        N=self.argValue("recent",4)
        HH=HHV(H,N)
        LL=LLV(L,N)
        LN=REF(L,N)
        COND=(O<HH) & (C>HH) & (LN >LL)
        if COND.iloc[-1]:
            return True
        return False

    def _breakSideways(self,C,O,H):
        PC=AVEDEV(C,10)/MA(C,10)*100
        TJ1=EVERY(PC<2,10)
        XL=slope(C,5)
        TJ2=EVERY(((XL>-0.1) & (XL<1)), 3)
        TJ3=HHV(C,10)/LLV(C,10)<1.04
        XT1=TJ1 & TJ2 & TJ3 & (C>MA(C,60))
        XG1=COUNT(XT1,3)
        XG2=(H==HHV(H,15)) & (C>O) & ((H-C) > (C-O)) & (H/C>1.035)
        XG=XG1&XG2
        if XG.iloc[-1]:
            return True
        return False

    def _bearishPattern(self, df):
        from libs.MyTA import bearish_patterns
        printResult=self.argValue("printResult",True)
        N = self.argValue("days",1)
        try:
            df=self.YahooDf(df)
            return bearish_patterns(df,N,printResult)
        except IndexError:
            return False

    def _bigPositive(self, C):
        percentage=self.argValue("bigPositive", 5)
        if percentage<=0:
            return False
        C1=REF(C,1)
        大阳=((C-C1)/C1*100>=percentage)
        if 大阳.iloc[-1]:
            return True
        return False

    def _bullishPattern(self, df):
        from libs.MyTA import bullish_patterns
        printResult=self.argValue("printResult",True)
        N = self.argValue("days",1)
        try:
            df=self.YahooDf(df)
            return bullish_patterns(df,N,printResult)
        except IndexError:
            return False

    def _doubleBreakup(self, C,H,L):
        #底部双响炮
        X1=(2*C+H+L)/4
        X2=LLV(L,5)
        X3=HHV(H,5)
        X4=EMA((X1-X2)/(X3-X2)*100,5)
        X5=MA(X4,2)
        X6=REF(C,1)/REF(C,2)<0.95
        X7=(X5<20) & X6 & (C>L)
        if X7.iloc[-1]:
            return True 
        return False
    
    def _doublepin(self, df):
        #Calculate SMA and slope
        # 天地雙劍(指天篤地)
        # 单/雙針探底, 单/雙針探頂
        # https://discord.com/channels/898763842992095262/898763948801794048/1186995906374008832
        # Very good interpretation. I have amended the python program with:
        # 1. volume contraction 
        # 2. young bull (based on bar count after ma5 and ma20 golden cross) 
        # 3. vibration amplitude (small_rise)
        # 4. 剑抦靠攏

        df1 = self.YahooDf(df)

        min_low = find_min_low(data=df1, start=1, end=15)
                
        if df1['Low'].iloc[-1] == min_low and pin_bar(df1, 1):
            #singlePinBar.append(stock)
            if 0.995 * min_low <= df1['Low'].iloc[-2] <= 1.003 * min_low and pin_bar(df1, 2):
                return True
        return False

    def _doubletomb(self, df):
        #Calculate SMA and slope
        df1 = self.YahooDf(df)

        max_high = find_max_high(data=df1, start=1, end=15)
        
        if df1['High'].iloc[-1] == max_high and shooting_star(df1, 1):
            #singleTombBar.append(stock)
            if 0.995 * max_high <= df1['High'].iloc[-2] <= 1.005 * max_high and shooting_star(df1, 2):
                return True

        return False

    def _harami(self, open_prices,high_prices,low_prices,close_prices):
        hara = talib.CDLHARAMI(open_prices, high_prices, low_prices, close_prices)
        if hara.iloc[-1]:
            return True
        return False

    def _hammer(self, open_prices,high_prices,low_prices,close_prices):
        cond = talib.CDLHAMMER(open_prices, high_prices, low_prices, close_prices)
        if cond.iloc[-1]:
            return True
        return False

    def _hammerLong(self, open_prices,high_prices,low_prices,close_prices, data):
        cond = talib.CDLHAMMER(open_prices, high_prices, low_prices, close_prices)
        bottom=self.argValue("bottom", 0)
        if bottom !=0:
            min_low = find_min_low(data, start=1, end=bottom)
            if cond.iloc[-1] and downward_pointer(data,1) and min_low==data.Low.iloc[-1]:
                return True
        else:
            if cond.iloc[-1] and downward_pointer(data,1):
                return True
        return 

    def _hmyx(self, O, C, H, L):
        """
        JOSIE回眸一笑：
        1、跳空突破盘整区；
        2、三天之内缺口不能回补；
        3、回踩下缺口马上拉起来；
        4、出现看涨K线形态。
        """
        #强势缺口=(L>REF(H,4)) & (REF(L,1)>REF(H,4)) & (REF(L,2)>REF(H,4)) & (REF(L,3)>REF(H,4))
        缺口=L>REF(H,1)
        出现缺口后至今天数=BARSLAST(缺口)
        缺口上沿=REFV(L,出现缺口后至今天数)
        缺口下沿=REFV(H,出现缺口后至今天数+1)
        最多N日内回踩=14
        回踩=(L<缺口上沿) & (L>缺口下沿) & (出现缺口后至今天数<=最多N日内回踩)
        tmp1=LLV(L,出现缺口后至今天数[-1])
        tmp=tmp1>缺口下沿
        踩缺口但不破=回踩 & tmp
        #DRAWTEXT(踩缺口但不破,L*0.996,'踩'),COLORYELLOW;

        踩后至今天数=BARSLAST(踩缺口但不破)
        过回踩N天=5

        #{底分型}
        DFX=(REF(L,1)<REF(L,2)) & (L>REF(L,1)) & (踩后至今天数<过回踩N天) & REF(踩缺口但不破,1)
        #DRAWTEXT(DFX AND NOT(REF(DFX,1)),L*0.994,'买'),COLORLIRED;
        if DFX.iloc[-1] and not DFX.ilocl[-2]:
            return True

        踩缺口但不破N=np.logical_not(踩缺口但不破)
        首个缺口至今天数=IF(踩缺口但不破N,BARSSINCEN(缺口,最多N日内回踩),0)
        首个缺口上沿=REFV(L,首个缺口至今天数)
        首个缺口下沿=REFV(H,首个缺口至今天数+1)
        回踩首个=(L<首个缺口上沿) & (L>首个缺口下沿) & (首个缺口至今天数<=最多N日内回踩)
        踩首个缺口但不破=回踩首个 & (LLV(L,首个缺口至今天数[-1])>首个缺口下沿)
        #DRAWTEXT(踩首个缺口但不破,L*0.996,'踩'),COLOR00FFFF;

        踩首个后至今天数=BARSLAST(踩首个缺口但不破)

        弘历底分=(REF(L,1)<REF(L,2)) & (L>REF(L,1)) & (踩首个后至今天数<过回踩N天) & REF(踩首个缺口但不破,1)
        #DRAWTEXT(弘历底分 AND NOT(REF(弘历底分,1)),L*0.994,'买'),COLOR7FFF00;
        if 弘历底分.iloc[-1] and not 弘历底分.iloc[-2]:
            return True
        return False

    def _longHuiTou(self, O, C):
        XZ=MIN(MIN(MA(C,5),MA(C,10)),MA(C,20))
        DZ=MAX(MAX(MA(C,5),MA(C,10)),MA(C,20))
        XG=REF(((O>DZ) & (C<XZ)),1) & ((O<XZ) & (C>DZ))
        if XG.iloc[-1]:
            return True
        return False

    def _pdf(self, df):
        L=df.LOW
        H=df.HIGH
        C=df.CLOSE
        N=7
        DB1, _=FINDLOWBARS(L,1,N,1)
        DB=(DB1==np.array([4]*len(DB1)))
        T1=BARSLAST(DB)
        LL=FINDLOW(L,T1[-1],T1[-1]+N,1)
        A1=COUNT(CROSS(C,LL),T1[-1])>=1
        A2=CROSS(C,LL) & (C>REF(H,1))
        A3=T1>5 & T1<30
        XG=A1 & A2 & A3
        if XG[-1]:
            return True

        return False

    def _qzdb(self, O, C, L):
        #{潜在底部}
        XIAYING=MIN(O,C)-L
        XIAYING1=REF(XIAYING,1)
        COND1B= (XIAYING > XIAYING1) & (XIAYING1 > REF(XIAYING,2))
        C1=REF(C,1)
        C2=REF(C,2)
        COND2B=(C < C1) & (C1 < C2)
        COND3B=(C < O) & (C1 < REF(O,1)) & (C2 < REF(O,2))
        CONDB= COND1B & COND2B & COND3B
        # if CONDB.iloc[-1]:
        #     return True
        COND=(C>C1) & (C>O)
        if CONDB.iloc[-2] & COND.iloc[-1]:
            return True
        return False

    def _range(self,H,L):
        range=self.argValue("range", [3,10])
        if len(range) != 2:
            print(F"Wrong range {range}")
            return False
        N=self.argValue("period", 30)
        includeToday=self.argValue("includeToday",False)
        #HHV5=HHV(H,period)
        #平台整理=((HHV5-LLV(L,period))/HHV5)*100<N
        LLVN=LLV(L,N)
        if includeToday:
            振幅=((HHV(H,N)-LLVN)/LLVN)*100
        else:
            LLVN1=REF(LLVN,1)
            振幅=((REF(HHV(H,N),1)-LLVN1)/LLVN1)*100
        振幅[np.isnan(振幅)]=0
        F0=振幅>=range[0]
        F1=振幅<=range[1]
        cond= F0 & F1
        if cond[-1]:
            return True
        return False

    def _singlePin(self, df):
        #Calculate SMA and slope
        df1 = self.YahooDf(df)
        min_low = find_min_low(data=df1, start=1, end=15)
        if df1['Low'].iloc[-1] == min_low and pin_bar(df1, 1):
            return True
        return False

    def _singleTomb(self, df):
        #Calculate SMA and slope
        df1 = self.YahooDf(df)
        max_high = find_max_high(data=df1, start=1, end=15)
        if df1['High'].iloc[-1] == max_high and shooting_star(df1, 1):
            return True
        return False

    def _singlePositive(self,O,C,H,L):
        if self.argValue("1p3n",False):
            return self._1P3N(C,O,L)
        ZT=C>REF(C,1)*1.097
        JL=BARSLAST(ZT)
        ZC=REF(C,JL[-1])
        singleP=EVERY((C>ZC*0.93) & (C<ZC*1.1), JL[-1]) & (JL>=2) & (JL<=12)
        singlePop=COUNT(21,JL[-1]*3)==1
        maxBody=MAX(O,C)
        minBody=MIN(O,C)
        bodyHeight=H-L
        topPin=((H-maxBody/bodyHeight)>0.51) & (H/maxBody>1.025)
        bottomPin=((minBody-L)/bodyHeight>0.51) & (minBody/L>1.025)
        upDown=bottomPin & EXIST(topPin,2)
        pullback=EVERY(L>MA(C,10),JL[-1]) & (L/MA(C,10)*100-100<1.5)
        # fengXin=REF(C,1)/REF(C,2)<0.97 & O<REF(C,1) & ABS(C-O)/(REF(C,1)-REF(C,2)<0.35)
        F0=REF(ZT,2)
        F0[0]=False
        F0[1]=False
        engulf=F0 & (REF(H,1)>REF(C,2)) & (C>REF(O,2)) & (C<REF(C,1)) & (C<REF(C,2)*0.95)
        N=1
        XG=singleP & singlePop & pullback  #or topPin, bottomPin,fengxin,upDown
        if XG.iloc[-1]:
            return True

    def _smallCandle(self, df, n):
        cond=EVERY(MAX(df.CLOSE,df.OPEN)/MIN(df.CLOSE,df.OPEN)<1.02,n)
        if cond[-1]:
            return True
        return False

    def _sticky(self,C,H,L):
        C1=REF(C,1)
        DIFF=ABS(100*(C-C1)/C1)
        限制=DIFF<=2.5
        #统计=(COUNT(限制,4)==4)
        统计=(COUNT(限制,10)>=8)
        HHV5=HHV(H,5)
        平台整理=((HHV5-LLV(L,5))/HHV5)>0.06
        #平台整理=((HHV5-LLV(L,5))/HHV5)<0.06
        阳突破=(DIFF>3) & (DIFF<7)
        # Y4=REF(阳突破,4)
        # Y4[0]=Y4[1]=Y4[2]=Y4[3]=False
        #Y4[np.isnan(Y4)]=False
        Y4=阳突破 & (C>HHV5)
        cond=Y4 & 统计 & 平台整理
        #cond=Y4 & 平台整理
        if cond.iloc[-1]:
            return True
        return False
