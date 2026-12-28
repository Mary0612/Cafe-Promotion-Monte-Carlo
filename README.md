# Applying Monte Carlo Simulation to Assess Segmented Promotions for Independent Coffee Shop Revenue and Risk Optimization

## Project Overview

This project applies a 1-year Monte Carlo simulation using two years of POS transaction data to evaluate three targeted promotional strategies (A, B, and C) across four customer segments (S1–S4) for an independent coffee shop.

## Background & Problem Definition

An independent coffee shop faces fluctuating sales due to uncertain demand and diverse purchasing behaviors. While promotions may increase sales, blanket discounts can reduce profit margins. Therefore, this study classifies transactions into four distinct segments based on purchase timing, product type, and quantity:

* S1 – Peak-hour Beverages: Weekday beverage purchases during 7:30–9:30 AM and 11:30 AM–2:00 PM.

* S2 – Off-peak Beverages: Weekday off-peak and weekend beverage purchases.

* S3 – Bulk Coffee Beans: Purchases of 10 or more bean packs under the buy-10-get-2-free offer.

* S4 – Small Coffee Products: Drip bags and small bean purchases (fewer than 10 packs).

To address the decision problem—"Which targeted promotions can increase revenue while controlling discount costs, protecting net profit, and limiting downside risk under uncertain demand?"—we apply a 1-year Monte Carlo simulation to evaluate the annual financial outcomes and risk distributions of these candidate strategies:

* A – NT$5 off large drinks during peak hours (targeting S1).

* B – 20% off the second drink from 2:00 PM to 6:00 PM on weekdays (targeting S2).

* C - A NT$5 off drip bag add-on for each buy-5-get-1-free beverage purchase (cross-selling S4 products to S1/S2).

## Simulation Design

### Fixed Inputs

* Baseline cost ratio (C): The shop owner reported a product cost of 50% of list price. Each segment’s ratio is calibrated as total cost at this rate divided by total actual sales, so existing discounts are reflected.

* Existing eligible shares (E): The proportions of historical purchases that already meet each promotion’s condition. These receive the new discount without any change in behavior.

* Convertible shares (M): The proportions of historical purchases that could be encouraged to meet the condition.

* Average prices (P): Historical list prices give the large-to-medium price difference, and the average price of a drip bag.

### Random Inputs

* Daily data (N, P): Daily item count (N) and average realized revenue (P) for each segment. These inputs are constructed by grouping the historical data into seven day-of-week pools and aligning the simulation calendar with the day-of-week sequence of the last 365 days.

* Conversion rates (U): The proportion of convertible shares (M) assumed to participate in the promotion, each drawn once per replication from a PERT distribution and held constant across all 365 days. Their minimum, most likely, and maximum parameters are estimated via interpolation from historical price and quantity data, weighting the most likely value most heavily. Additionally, for Strategies B and C, we apply reduction factors  —estimated from historical data—to account for non-price constraints (e.g., not wanting an extra drink or a drip bag) and make the estimates more practical.

### Performance Measures

We evaluate each strategy on four measures:

* Annual gross profit: The strategy’s total gross profit after deducting new discounts and product costs. Discount cost is therefore counted directly.

* Annual revenue: The strategy’s total revenue after deducting new discounts.

* Incremental annual gross profit: Shows whether a promotion increases gross profit relative to the baseline after accounting for its discount.

* Incremental annual revenue: Shows whether a promotion increases revenue relative to the baseline after accounting for its discount.

## Simulation Process

In the simulation process, we first derive fixed inputs for each strategy from the historical data. Then, for each replication, we draw a conversion rate for each strategy and sample daily data from seven day-of-week pools across all 365 days according to the simulation calendar. Finally, we calculate the revenue, discount, cost, and gross profit for the baseline and each strategy using the following formulas:

* Revenue = Baseline Revenue + Conversion Revenue

* Discount = (Already Buying + Newly Converted) × Unit Discount

* Cost = Revenue × C (C = Total Cost ÷ Actual Revenue)

* GrossProfit = Revenue − Discount − Cost

Note that the "conversion revenue" and "newly converted" values are 0 for the baseline. The pseudocode for the simulation is shown in the figure below.

<img src="images/pseudocode.png" alt="Pseudocode" width="700">

## Data Description

The POS data used in this project was provided by Coffee blablabla, Dapinglin branch, covering the period from October 2024 to September 2026. It includes purchase time, item, and quantity. However, as the dataset contains confidential business information, it cannot be made public. Therefore, we provide synthetic sample data (`sample_data.xlsx`) to demonstrate the data structure without revealing real customer information.

## File Overview

* `data_cleaning.py`: Performs data preprocessing, including data integration, time feature extraction (`day`, `is_holiday`), item formatting and categorization (`item`, `sales`, `category`), price recovery (`price`), anomaly removal, and promotion/customer segment tagging (`size`, `is_b5g1`, `is_pair`, `segment_item`, `S1`–`S4`).

* `mapping.py`: Maps each item to its corresponding category and original price (price before discounts).

* `plot_seg_dist.py`: Plots bar charts of total item count, average sales, and total sales contributed by each segment. The resulting figure is saved to `images/segment_bar_charts.png`.

* `cal_theta.py`: Calculates the reduction factors (θ) for strategies B and C based on historical data.

* `BASM_FinalProject_v3.qmd`: Contains the complete simulation workflow, including preparing day-of-week daily data, calculating fixed inputs for each strategy, running the simulation, and exporting result boxplots and summary DataFrames for strategy comparison.


