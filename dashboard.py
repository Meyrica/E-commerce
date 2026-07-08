import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import gdown
import os
import warnings

warnings.filterwarnings('ignore')

# KONFIGURASI HALAMAN
st.set_page_config(
    page_title="E-Commerce",
    page_icon="logo.png",
    layout="wide",
    initial_sidebar_state="expanded"
)

# PATH DATASET
GDRIVE_FILE_ID = "1rNp4_sbuihs-EU4Q8iIakKk5G_LFEMW-"
DATA_PATH = "ecommerce_dataset_+1m.csv"

if not os.path.exists(DATA_PATH):
    gdown.download(id=GDRIVE_FILE_ID, output=DATA_PATH, quiet=False)

# LOAD & CLEAN DATA
@st.cache_data
def load_data(path):
    df = pd.read_csv(path)

    if len(df) > 200_000:
        df = df.sample(n=200_000, random_state=42).reset_index(drop=True)

    # --- Cleaning ---
    df['order_date'] = pd.to_datetime(df['order_date'])
    df['account_creation_date'] = pd.to_datetime(df['account_creation_date'])

    if 'row_uid' in df.columns:
        df = df.drop(columns=['row_uid'])
    df.insert(0, 'row_uid', ['ROW-' + str(i).zfill(7) for i in range(len(df))])

    yesno_cols = ['is_weekend', 'installment_plan', 'coupon_used',
                  'abandoned_cart_before', 'support_ticket_created']
    for col in yesno_cols:
        if df[col].dtype != bool:
            df[col] = df[col].map({'Yes': True, 'No': False})

    df['return_reason'] = df['return_reason'].fillna('Not Returned')
    df['coupon_code'] = df['coupon_code'].fillna('No Coupon')
    df['customer_feedback'] = df['customer_feedback'].fillna('No Feedback')

    obj_cols = df.select_dtypes(include='object').columns
    obj_cols = [c for c in obj_cols if c not in yesno_cols]
    for col in obj_cols:
        df[col] = df[col].astype(str).str.strip()

    df['discount_bucket'] = pd.cut(
        df['discount_percent'],
        bins=[-1, 0, 10, 20, 100],
        labels=['0%', '1-10%', '11-20%', '21%+']
    )

    return df

df = load_data(DATA_PATH)

# SIDEBAR - NAVIGASI HALAMAN
sc1, sc2, sc3 = st.sidebar.columns([1, 2, 1])
with sc2:
    st.image("logo.png", width=100)

st.sidebar.markdown("### E-commerce & Pricing Analytics")
st.sidebar.markdown("---")
page = st.sidebar.radio(
    "Pilih Halaman",
    ["Overview", "Business Issue"],
    label_visibility="collapsed"
)

# HEADER
st.title("E-Commerce Analytics Dashboard")
st.markdown("Dashboard for analyzing profitability, customer value, and marketing efficiency.")

# STYLE UNTUK METRIC CARD & CHART CARD
st.markdown("""
<style>
/* --- Metric card (Total Order, Total Revenue, dst) --- */
div[data-testid="stMetric"] {
    background-color: #131722;
    border: 1px solid #2A2F3E;
    border-radius: 12px;
    padding: 18px 10px;
    text-align: center;
}
div[data-testid="stMetric"] label {
    display: flex;
    justify-content: center;
    color: #9BA1AE;
}
div[data-testid="stMetricValue"] {
    display: flex;
    justify-content: center;
    font-weight: 700;
}

/* --- Chart card (bungkus tiap visualisasi) --- */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #131722;
    border: 1px solid #2A2F3E;
    border-radius: 14px;
    padding: 6px 6px 0px 6px;
}
</style>
""", unsafe_allow_html=True)

# FILTER DATA (di halaman utama) - dropdown single-select
st.markdown("### Filter Data")
f1, f2, f3 = st.columns(3)

with f1:
    years = ["Overall"] + sorted(df['order_year'].unique().tolist())
    selected_year = st.selectbox("Filter Tahun Order", years)

with f2:
    countries = ["Overall"] + sorted(df['country'].unique().tolist())
    selected_country = st.selectbox("Filter Negara", countries)

with f3:
    segments = ["Overall"] + sorted(df['customer_segment'].unique().tolist())
    selected_segment = st.selectbox("Filter Customer Segment", segments)

df_filtered = df.copy()
if selected_year != "Overall":
    df_filtered = df_filtered[df_filtered['order_year'] == selected_year]
if selected_country != "Overall":
    df_filtered = df_filtered[df_filtered['country'] == selected_country]
if selected_segment != "Overall":
    df_filtered = df_filtered[df_filtered['customer_segment'] == selected_segment]

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("Total Order", f"{len(df_filtered):,}")
col2.metric("Total Revenue", f"${df_filtered['total_price_usd'].sum():,.0f}")
col3.metric("Total Profit", f"${df_filtered['profit_usd'].sum():,.0f}")
col4.metric("Avg. Profit Margin", f"{df_filtered['profit_margin_percent'].mean():.1f}%")
col5.metric("Avg. Fraud Risk", f"{df_filtered['fraud_risk_score'].mean():.1f}")

st.markdown("---")

# HALAMAN 1: OVERVIEW - EKSPLORASI DATA KESELURUHAN
if page == "Overview":

    # ---------- Komposisi Umum ----------
    st.header("Komposisi & Tren Umum")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            status_counts = df_filtered['order_status'].value_counts().reset_index()
            status_counts.columns = ['order_status', 'total']
            fig = px.pie(status_counts, names='order_status', values='total',
                         title='Komposisi Status Order', hole=0.45,
                         color_discrete_sequence=px.colors.qualitative.Set2)
            fig.update_traces(textinfo='percent+label')
            fig.update_layout(title_x=0.4)
            st.plotly_chart(fig, use_container_width=True)

    with c2:
        with st.container(border=True):
            sentiment_counts = df_filtered['review_sentiment'].value_counts().reset_index()
            sentiment_counts.columns = ['review_sentiment', 'total']
            color_map = {'Positive': '#55A868', 'Neutral': '#CCB974', 'Negative': '#C44E52'}
            fig = px.bar(sentiment_counts, x='review_sentiment', y='total', text='total',
                         title='Distribusi Review Sentiment', color='review_sentiment',
                         color_discrete_map=color_map)
            fig.update_layout(title_x=0.4, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        with st.container(border=True):
            segment_counts = df_filtered['customer_segment'].value_counts().reset_index()
            segment_counts.columns = ['customer_segment', 'total']
            fig = px.bar(segment_counts, x='customer_segment', y='total', text='total',
                         title='Distribusi Customer Segment', color='customer_segment',
                         color_discrete_sequence=px.colors.qualitative.Pastel)
            fig.update_layout(title_x=0.4, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    with c4:
        with st.container(border=True):
            country_counts = df_filtered['country'].value_counts().reset_index()
            country_counts.columns = ['country', 'total']
            fig = px.bar(country_counts.sort_values('total'), x='total', y='country', orientation='h',
                         text='total', title='Jumlah Order per Negara', color='total',
                         color_continuous_scale='Blues')
            fig.update_layout(title_x=0.4, coloraxis_showscale=False)
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ---------- Distribusi Numerik & Outlier ----------
    st.header("Distribusi Data Numerik")

    with st.container(border=True):
        num_cols_to_plot = ['age', 'total_price_usd', 'profit_margin_percent', 'discount_percent']
        fig = make_subplots(rows=2, cols=2, subplot_titles=[c.replace('_', ' ').title() for c in num_cols_to_plot])
        positions = [(1, 1), (1, 2), (2, 1), (2, 2)]
        for col, pos in zip(num_cols_to_plot, positions):
            fig.add_trace(go.Histogram(x=df_filtered[col], name=col, marker_color='#4C72B0'), row=pos[0], col=pos[1])
        fig.update_layout(height=550, title_text='Distribusi Kolom Numerik Utama', title_x=0.4, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with st.container(border=True):
        fig = px.box(df_filtered, y=['unit_price_usd', 'total_price_usd', 'profit_usd'],
                     title='Deteksi Outlier pada Kolom Finansial', points=False,
                     color_discrete_sequence=['#DD8452'])
        fig.update_layout(title_x=0.4, yaxis_title='USD')
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ---------- Tren Waktu ----------
    st.header("Pola Waktu Transaksi")

    c5, c6 = st.columns(2)
    with c5:
        with st.container(border=True):
            orders_per_month = df_filtered.groupby(['order_year', 'order_month']).size().reset_index(name='total_orders')
            orders_per_month['period'] = orders_per_month['order_year'].astype(str) + '-' + orders_per_month['order_month'].astype(str).str.zfill(2)
            orders_per_month = orders_per_month.sort_values('period')
            fig = px.line(orders_per_month, x='period', y='total_orders', markers=True,
                          title='Tren Jumlah Order per Bulan')
            fig.update_layout(title_x=0.4, xaxis_tickangle=-45)
            st.plotly_chart(fig, use_container_width=True)

    with c6:
        with st.container(border=True):
            orders_per_hour = df_filtered.groupby('order_hour').size().reset_index(name='total_orders')
            fig = px.bar(orders_per_hour, x='order_hour', y='total_orders',
                         title='Jumlah Order berdasarkan Jam')
            fig.update_traces(marker_color='#4C72B0')
            fig.update_layout(title_x=0.4, xaxis_title='Jam (0-23)')
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ---------- Korelasi ----------
    st.header("Korelasi Antar Variabel Numerik")

    with st.container(border=True):
        key_corr_cols = ['unit_price_usd', 'quantity', 'discount_percent',
                        'total_price_usd', 'profit_usd', 'profit_margin_percent']

        corr_matrix = df_filtered[key_corr_cols].corr().round(2)

        mask = np.triu(np.ones_like(corr_matrix, dtype=bool))
        corr_display = corr_matrix.mask(mask)

        fig = px.imshow(corr_display, text_auto=True, aspect='auto',
                        color_continuous_scale='RdBu_r', zmin=-1, zmax=1,
                        title='Korelasi Antar Variabel Finansial')
        fig.update_layout(
            title_x=0.4,
            height=450,
            autosize=True,
            margin=dict(l=20, r=20, t=60, b=20)
        )
        st.plotly_chart(fig, use_container_width=True)

# HALAMAN 2: JAWABAN 3 PERTANYAAN BISNIS
elif page == "Business Issue":

    # PERTANYAAN 1: PROFITABILITAS
    st.header("1: Profitabilitas")
    st.markdown("Kombinasi kategori produk, metode pembayaran, dan diskon terhadap profit margin.")

    profit_by_category = df_filtered.groupby('category').agg(
        avg_profit_margin=('profit_margin_percent', 'mean'),
        avg_discount=('discount_percent', 'mean'),
        total_profit=('profit_usd', 'sum'),
        total_orders=('order_id', 'count')
    ).reset_index().sort_values('avg_profit_margin', ascending=False)

    with st.container(border=True):
        heatmap_data = df_filtered.groupby(['category', 'discount_bucket'], observed=True)['profit_margin_percent'].mean().reset_index()
        heatmap_pivot = heatmap_data.pivot(index='category', columns='discount_bucket', values='profit_margin_percent')
        fig = px.imshow(heatmap_pivot, text_auto='.1f', aspect='auto', color_continuous_scale='RdYlGn',
                         title='Profit Margin (%) per Kategori x Level Diskon')
        fig.update_layout(title_x=0.5, height=420)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown(
            "<p style='text-align: center; color: gray; font-size: 0.875rem;'>"
            "Makin besar diskon, margin makin turun tajam di semua kategori — pola ini konsisten, bukan spesifik satu kategori saja."
            "</p>",
            unsafe_allow_html=True
        )

    with st.container(border=True):
        total_profit_cat = df_filtered.groupby('category')['profit_usd'].sum().reset_index()
        total_profit_cat = total_profit_cat.sort_values('profit_usd', ascending=True)
        fig = px.bar(total_profit_cat, x='profit_usd', y='category', orientation='h', text_auto='.2s',
                     title='Total Profit (USD) per Kategori')
        fig.update_traces(marker_color='#2E7D32')
        fig.update_layout(title_x=0.5)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # PERTANYAAN 2: CUSTOMER VALUE
    st.header("2: Customer Value")
    st.markdown("Segmen customer & kota yang loyal tapi rawan churn (banyak retur/komplain).")

    customer_health = df_filtered.groupby('customer_segment').agg(
        avg_loyalty_score=('customer_loyalty_score', 'mean'),
        avg_total_orders=('total_orders_by_customer', 'mean'),
        return_rate=('return_reason', lambda x: (x != 'Not Returned').mean() * 100),
        negative_review_rate=('review_sentiment', lambda x: (x == 'Negative').mean() * 100),
        support_ticket_rate=('support_ticket_created', 'mean')
    ).reset_index().sort_values('avg_loyalty_score', ascending=False)

    city_health = df_filtered.groupby('city').agg(
        avg_loyalty_score=('customer_loyalty_score', 'mean'),
        return_rate=('return_reason', lambda x: (x != 'Not Returned').mean() * 100),
        total_customers=('customer_id', 'nunique')
    ).reset_index().sort_values('avg_loyalty_score', ascending=False)

    median_loyalty = customer_health['avg_loyalty_score'].median()
    median_return = customer_health['return_rate'].median()

    with st.container(border=True):
        fig = px.scatter(customer_health, x='avg_loyalty_score', y='return_rate', text='customer_segment',
                          size='avg_total_orders', color='customer_segment',
                          title='Loyalty Score vs Return Rate per Segmen',
                          color_discrete_sequence=px.colors.qualitative.Set2)
        fig.add_vline(x=median_loyalty, line_dash='dash', line_color='gray', annotation_text='Median Loyalty')
        fig.add_hline(y=median_return, line_dash='dash', line_color='gray', annotation_text='Median Return Rate')
        fig.update_traces(textposition='top center', marker=dict(sizemin=15))
        fig.update_layout(title_x=0.5)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown(
            "<p style='text-align: center; color: gray; font-size: 0.875rem;'>"
            "Tidak ada segmen yang jatuh di kuadran 'loyalty tinggi + return rate tinggi' — ketiga segmen tersebar merata di sekitar median."
            "</p>",
            unsafe_allow_html=True
        )

    with st.container(border=True):
        return_reason_dist = df_filtered[df_filtered['return_reason'] != 'Not Returned']['return_reason'].value_counts().reset_index()
        return_reason_dist.columns = ['return_reason', 'total']
        fig = px.bar(return_reason_dist.sort_values('total'), x='total', y='return_reason', orientation='h',
                     text='total', title='Distribusi Alasan Return')
        fig.update_traces(marker_color='#DD8452')
        fig.update_layout(title_x=0.5)
        st.plotly_chart(fig, use_container_width=True)

    with st.container(border=True):
        top_city = city_health.head(10).sort_values('avg_loyalty_score', ascending=True)
        fig = px.bar(top_city, x='avg_loyalty_score', y='city', orientation='h', text_auto='.1f',
                     title='Top 10 Kota berdasarkan Loyalty Score')
        fig.update_traces(marker_color='#4C72B0')
        fig.update_layout(title_x=0.5, xaxis_title='Loyalty Score', yaxis_title='Kota')
        st.plotly_chart(fig, use_container_width=True)
        st.markdown(
            "<p style='text-align: center; color: gray; font-size: 0.875rem;'>"
            "Selisih antar kota sangat kecil (di kisaran 50.1–50.6) — tidak ada kota yang menonjol secara signifikan."
            "</p>",
            unsafe_allow_html=True
        )

    st.markdown("---")

    # PERTANYAAN 3: FUNNEL & MARKETING
    st.header("3: Funnel & Marketing")
    st.markdown("Traffic source, device, dan campaign vs cart abandonment & fraud risk.")

    traffic_funnel = df_filtered.groupby('traffic_source').agg(
        abandoned_cart_rate=('abandoned_cart_before', 'mean'),
        avg_fraud_risk=('fraud_risk_score', 'mean'),
        completed_order_rate=('order_status', lambda x: (x == 'Completed').mean()),
        total_orders=('order_id', 'count')
    ).reset_index().sort_values('abandoned_cart_rate', ascending=False)

    device_funnel = df_filtered.groupby('device_type').agg(
        abandoned_cart_rate=('abandoned_cart_before', 'mean'),
        avg_fraud_risk=('fraud_risk_score', 'mean')
    ).reset_index().sort_values('abandoned_cart_rate', ascending=False)

    campaign_funnel = df_filtered.groupby('campaign_source').agg(
        abandoned_cart_rate=('abandoned_cart_before', 'mean'),
        avg_fraud_risk=('fraud_risk_score', 'mean')
    ).reset_index().sort_values('avg_fraud_risk', ascending=False)

    with st.container(border=True):
        compare_traffic = traffic_funnel.melt(
            id_vars='traffic_source',
            value_vars=['abandoned_cart_rate', 'completed_order_rate'],
            var_name='metric', value_name='rate'
        )
        fig = px.bar(compare_traffic, x='traffic_source', y='rate', color='metric', barmode='group',
                     text_auto='.1%', title='Abandoned Cart Rate vs Completed Order Rate per Traffic Source',
                     color_discrete_map={'abandoned_cart_rate': '#C44E52', 'completed_order_rate': '#55A868'})
        fig.update_layout(title_x=0.5, yaxis_tickformat='.0%')
        st.plotly_chart(fig, use_container_width=True)

    with st.container(border=True):
        fig = px.bar(campaign_funnel.sort_values('avg_fraud_risk'), x='avg_fraud_risk', y='campaign_source',
                     orientation='h', text_auto='.1f', title='Rata-rata Fraud Risk Score per Campaign Source')
        fig.update_traces(marker_color='#C62828')
        fig.update_layout(title_x=0.5)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown(
            "<p style='text-align: center; color: gray; font-size: 0.875rem;'>"
            "Selisih antar traffic source, device, dan campaign sangat kecil (di bawah 1%) — tidak ada channel yang menonjol secara signifikan."
            "</p>",
            unsafe_allow_html=True
        )