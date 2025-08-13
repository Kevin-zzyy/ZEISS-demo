# app.py
import io
import tempfile
from pathlib import Path
from datetime import datetime

import streamlit as st
import pandas as pd

# 引入你已有的函数（app.py 位于 Codes/ 内时，直接相对导入）
from one_calc_weights import weights_optimisation
from two_forecast_generation import generate_forecast
from three_weekly_plan_creation import weekly_plan

st.set_page_config(page_title="Weekly Production Planner", layout="centered")
st.title("📦 Weekly Production Planner")

st.markdown("上传两份 CSV，然后点 **开始运行**：")

col1, col2 = st.columns(2)
with col1:
    prev_csv_file = st.file_uploader(
        "上月数据 prev_month_forecast.csv",
        type=["csv"],
        help="必须包含列：sap_forecast, sop_orders_received, actual_produced",
        key="prev"
    )
with col2:
    data_csv_file = st.file_uploader(
        "当月数据 current_month_data.csv",
        type=["csv"],
        help="必须包含列：sap_forecast, sop_orders_received",
        key="data"
    )

default_month = datetime.now().strftime("%Y-%m")
month = st.text_input("计划月份（YYYY-MM）", value=default_month)
run = st.button("🚀 开始运行")

# 输出区域
status = st.empty()
result_area = st.container()

if run:
    if not prev_csv_file or not data_csv_file:
        st.error("请先上传两份 CSV。")
        st.stop()
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            # 将上传的 CSV 存到临时目录
            prev_path = tmp / "prev_month_forecast.csv"
            data_path = tmp / "current_month_data.csv"
            prev_path.write_bytes(prev_csv_file.read())
            data_path.write_bytes(data_csv_file.read())

            # 预设输出路径
            weights_path = tmp / "calculated_weights.csv"
            forecast_path = tmp / "current_month_forecast.csv"
            plan_path = tmp / "weekly_plan.xlsx"

            status.info("第 1 步：计算权重（alpha/beta）…")
            weights_optimisation(input_path=prev_path, output_path=weights_path)

            status.info("第 2 步：生成本月预测…")
            generate_forecast(input_data=data_path, weight_file=weights_path, output_path=forecast_path)

            status.info("第 3 步：生成周计划 Excel…")
            weekly_plan(input_file=forecast_path, output_path=plan_path, month=month)

            status.success("✅ 全部完成！下面可以下载文件。")

            # 读取并提供下载
            w_bytes = weights_path.read_bytes()
            f_bytes = forecast_path.read_bytes()
            p_bytes = plan_path.read_bytes()

            with result_area:
                st.download_button("⬇️ 下载 calculated_weights.csv", w_bytes, file_name="calculated_weights.csv", mime="text/csv")
                st.download_button("⬇️ 下载 current_month_forecast.csv", f_bytes, file_name="current_month_forecast.csv", mime="text/csv")
                st.download_button("⬇️ 下载 weekly_plan.xlsx", p_bytes, file_name="weekly_plan.xlsx",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

                # 也给个表格预览
                st.markdown("—— 结果预览 ——")
                st.dataframe(pd.read_csv(forecast_path))
    except Exception as e:
        st.error(f"运行失败：{e}")