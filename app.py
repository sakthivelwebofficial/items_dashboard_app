
import streamlit as st
import pandas as pd
from io import BytesIO
from datetime import datetime

st.set_page_config(page_title="Simple Items Dashboard", layout="wide")

@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    return pd.read_csv(path, parse_dates=["Created Date","Modified Date","Expiry Date"])    

@st.cache_data
def to_excel_bytes(df: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Items')
    return output.getvalue()

st.sidebar.header("Data Source")
uploaded = st.sidebar.file_uploader("Upload CSV", type=['csv'])
if uploaded is not None:
    df = load_data(uploaded)
else:
    st.sidebar.info("Using sample: dashboard_sample_data.csv")
    df = load_data('dashboard_sample_data.csv')

expected = ["SNo","Rec ID","Created Date","Modified Date","Expiry Date","Requestor Name","Department"]
missing=[c for c in expected if c not in df.columns]
if missing:
    st.error(f"Missing columns: {missing}")
    st.stop()

now = pd.Timestamp.now().normalize()
df["Days to Expiry"] = (df["Expiry Date"].dt.normalize() - now).dt.days
bins=[-10**9,-0.000001,30,10**9]
labels=["Expired","Expiring Soon","Active"]
df["Status"] = pd.cut(df["Days to Expiry"], bins=bins, labels=labels)

st.title("📊 Resource ID Listing Dashboard")
st.caption("Columns: SNo, Rec ID, Created Date, Modified Date, Expiry Date, Requestor Name, Department")

c1,c2,c3,c4 = st.columns(4)
c1.metric("Total Records", len(df))
c2.metric("Active", int((df['Status']=="Active").sum()))
c3.metric("Expiring (≤30 days)", int((df['Status']=="Expiring Soon").sum()))
c4.metric("Expired", int((df['Status']=="Expired").sum()))

st.divider()

st.subheader("Filters")
left,right = st.columns([2,1])
with left:
    min_c = df["Created Date"].min().date(); max_c = df["Created Date"].max().date()
    dr = st.date_input("Created Date Range", value=(min_c,max_c), min_value=min_c, max_value=max_c)
    depts = ['All'] + sorted(df['Department'].dropna().unique().tolist())
    dept = st.selectbox("Department", depts)
    search = st.text_input("Search (Rec ID / Requestor Name)")
with right:
    status_opt = ['All','Active','Expiring Soon','Expired']
    status = st.selectbox("Status", status_opt)
    horizon = st.slider("Expiring within (days)",0,180,0,step=15)

filtered=df.copy()
try:
    s,e = dr
except Exception:
    s=dr; e=dr
filtered = filtered[(filtered['Created Date'].dt.date >= s) & (filtered['Created Date'].dt.date <= e)]
if dept!='All':
    filtered = filtered[filtered['Department']==dept]
if status!='All':
    filtered = filtered[filtered['Status']==status]
if horizon>0:
    filtered = filtered[filtered['Days to Expiry']<=horizon]
if search:
    q=search.lower().strip()
    filtered = filtered[filtered['Rec ID'].str.lower().str.contains(q) | filtered['Requestor Name'].str.lower().str.contains(q)]

st.subheader("Items List")
cols=["SNo","Rec ID","Created Date","Modified Date","Expiry Date","Requestor Name","Department","Status","Days to Expiry"]
fmt=filtered.copy()
for c in ["Created Date","Modified Date","Expiry Date"]:
    fmt[c]=fmt[c].dt.strftime('%Y-%m-%d')

colors={"Active":"#e8f5e9","Expiring Soon":"#fff3e0","Expired":"#ffebee"}

def hl(row):
    color = colors.get(row.get('Status',''), 'white')
    return [f'background-color: {color}' for _ in row]

st.dataframe(fmt[cols].style.apply(hl, axis=1), use_container_width=True, hide_index=True)

st.download_button(
    label='⬇️ Download filtered data (Excel)',
    data=to_excel_bytes(fmt[cols]),
    file_name=f"items_dashboard_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
    mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
)

with st.expander("ℹ️ Instructions"):
    st.markdown("""
    Required columns: `SNo`, `Rec ID`, `Created Date`, `Modified Date`, `Expiry Date`, `Requestor Name`, `Department`.
    Dates should be `YYYY-MM-DD`.
    """)
