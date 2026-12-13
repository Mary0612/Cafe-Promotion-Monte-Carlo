import matplotlib.pyplot as plt
import pandas as pd
import matplotlib.ticker as ticker

df = pd.read_excel('clean_1208.xlsx')

df['time'] = pd.to_datetime(df['time'])

# 3. 每日彙整（杯數 = row 數，每杯平均營收 = 金額總和 / 杯數）
seg = (
    df.groupby(['segment_item'], as_index=False) # is_holiday
    .agg(
        cups=('order', 'size'),
        revenue=('sales', 'sum'),
    )
)
seg['avg_price'] = seg['revenue'] / seg['cups'].replace(0, pd.NA)
print(seg)


fig, axes = plt.subplots(1, 3, figsize=(16, 5.5), constrained_layout=True)
colors = ['#4C78A8', '#72B7B2', '#F58518', '#54A24B']

metrics = [
    ('cups', 'Total Item Number by Segment', 'Item Number', '{:,.0f}'),
    ('avg_price', 'Average Sales by Segment', 'Avg Sales', '{:,.1f}'),
    ('revenue', 'Total Sales by Segment', 'Sales', '{:,.0f}')
]

for ax, (col, title, ylabel, fmt) in zip(axes, metrics):
    bars = ax.bar(seg['segment_item'], seg[col], color=colors, width=0.55)
    ax.set_title(title, fontsize=13, pad=12)
    ax.set_xlabel('Segment', fontsize=11)
    ax.set_ylabel(ylabel, fontsize=11)
    ax.yaxis.set_major_formatter(ticker.StrMethodFormatter('{x:,.0f}'))
    ax.grid(axis='y', linestyle='--', alpha=0.4)
    ax.set_axisbelow(True)
    
    # 留出上方 15% 空間放數值標籤，避免壓到邊框
    ax.set_ylim(0, seg[col].max() * 1.15)
    
    # 在每根長條上方標示數值
    for bar in bars:
        height = bar.get_height()
        ax.annotate(
            fmt.format(height),
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 4),
            textcoords='offset points',
            ha='center', va='bottom',
            fontsize=9.5
        )

fig.suptitle('Segment Performance Overview: Item Number, Average Sales & Total Sales', fontsize=16, fontweight='bold')
plt.savefig('segment_bar_charts.png', dpi=300, bbox_inches='tight')