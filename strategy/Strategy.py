import pandas as pd
import numpy as np

# 装饰器：交易量筛选
def volume_filter(func):
    def wrapper(self, df, info):
        latest_vol = df['VOL'].iloc[-1]
        if latest_vol < 1_000_000:  #可以根据自己需求修改
            return False
        return func(self, df, info)
    return wrapper

# 定义元类
class StrategyMeta(type):
    def __new__(cls, name, bases, dct):
        # 如果类中有find方法，则为其添加装饰器
        if "find" in dct:
            dct["find"] = volume_filter(dct["find"])
        return super().__new__(cls, name, bases, dct)

# 父类
class Strategy(metaclass=StrategyMeta):
    def __init__(self, name, recent_day, period="day"):
        self.name = name
        self.period = period
        self.recent_day = recent_day
        self.indexDF = None
        self.args = None

    def exec(self, **kwargs):
        result = []
        try:
            for _ in range(self.recent_day):
                #result.append(self.find(**kwargs))
                if self.period in kwargs['dfs']:
                    result.append(self.find(kwargs['dfs'][self.period], kwargs['info']))
                    kwargs['dfs'] = self.pop(kwargs['dfs'])
                else:
                    #print(F"{self.period} data not downloaded")
                    pass
        except Exception as ex:
            from libs.util import log_exception
            log_exception(e=ex, msg=f"strategy={self.name}")

        return any(result)

    def pop(self, dfs):
        newdfs={}
        for _ ,(k, v) in enumerate(dfs.items()):
            newdfs[k] = v.iloc[:-1]
        return newdfs

    def find(self, df, info):
        raise NotImplementedError("Subclasses must implement 'find' method.")

    def findSell(self, df, info):
        print(f"WARNING: no sell strategy for {self.name}")
        return False

    def execSell(self, **kwargs):
        result = []
        for _ in range(self.recent_day):
            if self.period in kwargs['dfs']:
                result.append(self.findSell(kwargs['dfs'][self.period], kwargs['info']))
                kwargs['dfs'] = self.pop(kwargs['dfs'])
        return any(result)

    def transactions(self, df, info):
        print(f"WARNING: no backTest for {self.name}")
        arr = np.full(len(df), False)
        return arr, arr

    def YahooDf(self, df):
        return df.rename(columns={'OPEN': 'Open', 'CLOSE': 'Close', 'HIGH': 'High', 'LOW': 'Low', 'VOL': 'Volume'})

    def argValue(self, key, defaultVal=None):
        if self.args is not None and isinstance(self.args, dict):
            if key in self.args:
                return self.args.get(key)
        return defaultVal
