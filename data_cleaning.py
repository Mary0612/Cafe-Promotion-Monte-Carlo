import pandas as pd
from datetime import datetime
from pathlib import Path
from mapping import category_mapping
from mapping import price_mapping
import numpy as np
import re

start_time = datetime.now()
version = '1208'

# 1. 讀取所有 Excel 檔案並合併
folder_path = Path("Path\\to\\data\\folder")
raw_data_list = []

pattern = re.compile(r"\d{4}-\d{2}\.xlsx")  # 2024-10.xlsx
cnt = 0

for file_path in folder_path.rglob("*.xlsx"):
    if file_path.name.startswith("~$"):  # 避免 excel 檔案已經被打開會報錯
        continue
    if pattern.fullmatch(file_path.name):
        cnt += 1
        df = pd.read_excel(file_path)
        raw_data_list.append(df)

print(f'read {cnt} files')
all_data = pd.concat(raw_data_list, ignore_index=True)
all_data.to_excel('all.xlsx', index=False)

# 2. 移除不會用到的欄位
trim_data = all_data[['結帳時間', '折扣金額細項', '發票金額', '目前概況', '品項']]  # 原價應該是發票金額+折扣金額
trim_data.to_excel('trim.xlsx', index=False)

# 3. 前處理
df = pd.read_excel('trim.xlsx')

# 3.1 移除作廢交易
df = df[~df['目前概況'].str.contains('已作廢', na=False)]

# 3.2 紀錄交易 ID
df['order'] = list(range(1, len(df) + 1))

# 3.3 計算星期幾
df['time'] = pd.to_datetime(df['結帳時間'])
df['day'] = df['time'].dt.day_name()

# 3.4 判斷是否為假日
df['is_holiday'] = np.where(df['day'].isin(['Saturday', 'Sunday']), True, False)

# 3.4.1 國定假日
custom_holidays = [
    '2024-10-10',
    '2025-01-01', '2025-01-27', '2025-01-28', '2025-01-29', '2025-01-30', '2025-01-31', '2025-02-28', '2025-04-03', '2025-04-04', '2025-05-30', '2025-10-06', '2025-10-10',
    '2026-01-01', '2026-02-16', '2026-02-17', '2026-02-18', '2026-02-19', '2026-02-20', '2026-02-27', '2026-04-03', '2026-04-06', '2026-05-01', '2026-06-19', '2026-09-25', '2026-09-28'
]
holiday_dates = pd.to_datetime(custom_holidays).date
is_custom_holiday = pd.to_datetime(df['time']).dt.date.isin(holiday_dates)
df.loc[is_custom_holiday, 'is_holiday'] = True

# 3.4.2 補班日
custom_workdays = ['2025-02-08',]
workday_dates = pd.to_datetime(custom_workdays).date
is_custom_workday = pd.to_datetime(df['time']).dt.date.isin(workday_dates)
df.loc[is_custom_workday, 'is_holiday'] = False

# 3.5 將每個 item 拆成一個 row
df['item'] = df['品項'].str.split(',')
df = df.explode('item', ignore_index=True)  # 把 List 裡的每一個元素展開成獨立的 Row


# 3.6 將每個 item 拆成品項和金額
df['sales'] = df['item'].str.split('$').str[1].str.replace('$', '', regex=False).astype(float).astype(int)
df['item'] = df['item'].str.split('$').str[0]
df['item'] = df['item'].str.strip()

# 3.7 將物品分群並移除少見的 item (類別為"其他"的 item)
df['category'] = df['item'].map(category_mapping)
df = df[df['category'] != 'others']

# 3.8 計算原價
raise_time = pd.Timestamp('2026-01-12 00:00:00')  # 漲價日期

def cal_original_price(row):
    map_result = price_mapping[row['item']]
    if isinstance(map_result, list):  # 2026/1/12 00:00:00 漲價前後的價格
        if row['time'] < raise_time:  # 漲價前用 map_result[0]
            return map_result[0]
        else:                             # 漲價後用 map_result[1]
            return map_result[1]
    elif isinstance(map_result, int):  # 原價就是這個值
        return map_result
    elif isinstance(map_result, str):
        if map_result == 'a':  # 維持原本的金額
            return row['sales']
        elif map_result[0] == 'm':  # max(原本值, XX) (小於XX的會被改成XX，剩下維持原本金額)
            return max(row['sales'], int(map_result[1:]))

df['price'] = df.apply(cal_original_price, axis=1)  # 套用到每一個 row

# 3.9 移除價格不合理的 item (< 8 折價格-5但不是贈送的0或是>原價) 和咖啡豆 0 元 (取豆)
df = df[~((df['sales'] == 0) & (df['category'] == 'beans'))]

## 印出有多少資料是少於八折-5元(非0元)或是比原價貴的
def check_valid(row):
    cur_price = row['sales']
    orig_price = row['price']
    if cur_price < orig_price * 0.8 - 5 and cur_price != 0:
        return 'less'
    elif cur_price > orig_price:
        return 'more'
    else:
        return 'normal'

df['valid'] = df.apply(check_valid, axis=1)  # 套用到每一個 row
print(pd.Series(df['valid']).value_counts())  # 每種情況的出現次數
print(pd.Series(df['valid']).value_counts(normalize=True) * 100)  # 計算百分比 (%) -> 加上 normalize=True 並乘以 100

df = df[df['valid'] == 'normal']

# 3.10 大杯/中杯&是否為買五送一
def define_size(row):
    if '(中)' in row['item']:
        return 'M'
    elif '(大)' in row['item']:
        return 'L'
    else:
        return None

df['size'] = df.apply(define_size, axis=1)  # 套用到每一個 row

def mark_b5g1_group(g):
    n = len(g)
    k = n // 6  # 最多能湊幾組買五送一
    zero_rows = g[g['sales'] == 0]
    paid_rows = g[g['sales'] > 0]
    
    # 實際可成立的買五送一組數（每組需 1 杯 0 元 + 5 杯付費）
    valid_sets = min(k, len(zero_rows), len(paid_rows) // 5)
    
    flag = pd.Series(False, index=g.index)
    if valid_sets > 0:
        # 標記對應數量的 0 元杯與付費杯
        flag.loc[zero_rows.index[:valid_sets]] = True
        flag.loc[paid_rows.index[:valid_sets * 5]] = True
    return flag

# 先建立預設為 None 的欄位（dtype 設為 object 才能保留 None 而不自動轉成 NaN）
df['is_b5g1'] = pd.Series([None] * len(df), index=df.index, dtype='object')

# 只挑出指定類別的列來跑買五送一分組判斷
mask = df['category'] == 'drink'

b5g1_sub = (
    df[mask]
    .groupby(['order', 'item'], group_keys=False)
    .apply(mark_b5g1_group)
    .reindex(df.index[mask])
)

# 寫回對應位置
df.loc[mask, 'is_b5g1'] = b5g1_sub

# 建立預設為 None 的 is_pair 欄位
df['is_pair'] = pd.Series([None] * len(df), index=df.index, dtype='object')

# 只針對「買五送一為 False」的列進行成對判斷
pair_mask = df['is_b5g1'] == False

def mark_pair_group(g):
    n = len(g)
    pair_cnt = (n // 2) * 2  # 最多可成對的列數（奇數會扣掉最後 1 筆落單）
    
    flag = pd.Series(False, index=g.index)
    if pair_cnt > 0:
        flag.iloc[:pair_cnt] = True
    return flag

pair_sub = (
    df[pair_mask]
    .groupby(['order', 'item'], group_keys=False)
    .apply(mark_pair_group)
    .reindex(df.index[pair_mask])
)

# 3. 寫回 is_pair
df.loc[pair_mask, 'is_pair'] = pair_sub

# 3.10 顧客segment

# 3.10.1 定義時間區間（尖峰時間）
t = df['time'].dt.time
morning_peak = (t >= pd.to_datetime('07:30').time()) & (t <= pd.to_datetime('09:30').time())
lunch_peak = (t >= pd.to_datetime('11:30').time()) & (t <= pd.to_datetime('14:00').time())
is_peak = morning_peak | lunch_peak  # 總尖峰時間

# 3.10.2 定義品項群組
bean_items = ['beans', 'drip']

# 3.10.3 顧客分群
conditions = [  ## 設定 conditions 和對應的 choices，執行規則和 if else 一樣 (有順序性)
    # 上班族：平日尖峰時間 + 飲品
    is_peak & (df['is_holiday'] == False) & (df['category'] == 'drink'),
    
    # 離峰：其他時間購買飲品
    df['category'] == 'drink',
    
    # 寄豆：
    df['item'] == '咖啡豆預付10包買10送二',
    
    # 咖啡豆散戶：
    df['category'].isin(bean_items),
]

seg_choices = ['S1', 'S2', 'S3', 'S4']

# 3.10.4 建立 'segment_item' 欄位 (看每一個 item 屬於哪種 segment)
df['segment_item'] = np.select(conditions, seg_choices, default='unknown')

# 3.10.5 建立 S1, S2, s3, S4 欄位 (看每一個 order 屬於哪種 segment)
s1_list = []
s2_list = []
s3_list = []
s4_list = []

seg_sets = df.groupby('order')['segment_item'].agg(set) # key: order, value: 每個 order 的所有 segment_item 的集合

for order, segs in seg_sets.items():
    length = len(df[df['order'] == order])  # 計算這個 order 有幾個 item
    
    s1_list.extend([int('S1' in segs)] * length)
    s2_list.extend([int('S2' in segs)] * length)
    s3_list.extend([int('S3' in segs)] * length)
    s4_list.extend([int('S4' in segs)] * length)

df['S1'] = s1_list
df['S2'] = s2_list
df['S3'] = s3_list
df['S4'] = s4_list

# 3.11 檢查數值是否合理
print('所有 item 類別:', set(df['category']))  # 不能有"其他"
print('是否有 item 沒有計算 price:', df['price'].isna().any())
converted = pd.to_numeric(df['price'], errors='coerce')  # series
has_invalid = converted.isna().any()
if has_invalid:
    print("sales 欄位裡有無法轉成數字的資料！")
else:
    print("sales 欄位全部都可以順利轉成數字！")
print('所有 segment_item 的值:', set(df['segment_item']))  # 要確定沒有 unknown


# 3.11 排序 columns 並存成 excel
df = df.reindex(columns=['order', 'time', 'day', 'is_holiday', 'item', 'category', 'size', 'is_b5g1', 'is_pair', 'sales', 'price', 'segment_item', 'S1', 'S2', 'S3', 'S4'])
print(df.head())

df.to_excel(f'clean_{version}.xlsx', index=False)

end_time = datetime.now()
print(f'執行時間: {end_time - start_time}')
