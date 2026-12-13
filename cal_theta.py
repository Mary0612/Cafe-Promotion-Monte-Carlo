import pandas as pd

df = pd.read_excel('clean_1208.xlsx')

# theta (B)
df_s2 = df[(df['segment_item'] == 'S2') & (df['is_b5g1'] == False) & (df['is_pair'] == False)]
order_counts = df_s2.groupby('order').size().reset_index(name='row_count')
count_list = order_counts['row_count'].value_counts()
print('Strategy B: theta =', 1 - count_list[1]/sum(order_counts['row_count']))

# theta_S1 (C)
df_c_s1 = df[(df['S1'] == 1)]  # 有買飲料的單
order_summary_s1 = df_c_s1.groupby('order').agg(
    has_drip=('category', lambda s: (s == 'drip').any())       # 這張訂單裡有沒有出現過耳掛包
)
theta_c_s1 = order_summary_s1['has_drip'].sum() / len(order_summary_s1)
print('Strategy C: theta_S1 =', theta_c_s1)

# theta_S2 (C)
df_c_s2 = df[(df['S2'] == 1)]  # 有買飲料的單
order_summary_s2 = df_c_s2.groupby('order').agg(
    has_drip=('category', lambda s: (s == 'drip').any())       # 這張訂單裡有沒有出現過耳掛包
)
theta_c_s2 = order_summary_s2['has_drip'].sum() / len(order_summary_s2)
print('Strategy C: theta_S2 =', theta_c_s2)