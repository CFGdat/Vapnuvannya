"""
🌾 АгроВапнування — Аналіз внесення меліорантів 2020–2055
"""

import streamlit as st
import geopandas as gpd
import pandas as pd
import numpy as np
import folium
from folium.plugins import Fullscreen
from streamlit_folium import st_folium
import os, zipfile, tempfile, pickle, hashlib, warnings, json
from datetime import datetime, timedelta
warnings.filterwarnings("ignore")

st.set_page_config(
    page_title="🌾 АгроВапнування", page_icon="🌾",
    layout="wide", initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Raleway:wght@300;400;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');
html,body,[class*="css"]{font-family:'Raleway',sans-serif;}
.stApp{background:linear-gradient(135deg,#0d1f14 0%,#1a3a25 60%,#0f2018 100%);}
section[data-testid="stSidebar"]{background:linear-gradient(180deg,#0a1a10 0%,#132b1c 100%);border-right:1px solid rgba(82,183,136,.2);}
section[data-testid="stSidebar"] *{color:#a8d5b5!important;}
section[data-testid="stSidebar"] .stMarkdown h3{color:#52b788!important;font-size:.75rem;text-transform:uppercase;letter-spacing:2px;margin-bottom:4px;}
div[data-testid="stMetric"]{background:rgba(45,106,79,.18);border:1px solid rgba(82,183,136,.22);border-radius:10px;padding:10px 14px;}
div[data-testid="stMetric"] label{color:#7fc4a0!important;font-size:.72rem!important;text-transform:uppercase;letter-spacing:1px;}
div[data-testid="stMetric"] [data-testid="stMetricValue"]{color:#52b788!important;font-family:'JetBrains Mono',monospace;font-size:1.5rem!important;}
h1,h2,h3{color:#52b788!important;}
p,li{color:#c8e6c9;}
label{color:#a8d5b5!important;}
.stTabs [data-baseweb="tab"]{color:#7fc4a0;font-weight:600;}
.stTabs [aria-selected="true"]{color:#52b788!important;border-bottom:2px solid #52b788!important;}
.stat-card{background:rgba(10,26,16,.7);border:1px solid rgba(82,183,136,.18);border-radius:8px;padding:10px 12px;margin:4px 0;font-family:'JetBrains Mono',monospace;}
.stat-val{font-size:1.3rem;color:#52b788;font-weight:700;}
.stat-lbl{font-size:.62rem;color:#7fc4a0;text-transform:uppercase;letter-spacing:1.5px;}
.stat-bar-wrap{background:rgba(255,255,255,.07);border-radius:4px;height:4px;margin:6px 0 2px;}
.stat-bar{height:4px;border-radius:4px;}
.liming-event{background:rgba(82,183,136,.08);border-left:3px solid #52b788;border-radius:0 6px 6px 0;padding:8px 14px;margin:4px 0;font-family:'JetBrains Mono',monospace;font-size:.82rem;color:#c8e6c9;}
.no-data-box{background:rgba(244,162,97,.08);border:1px solid rgba(244,162,97,.3);border-radius:8px;padding:20px;color:#f4a261;text-align:center;}
.info-badge{display:inline-block;background:rgba(82,183,136,.15);border:1px solid rgba(82,183,136,.35);border-radius:20px;padding:3px 12px;font-size:.8rem;color:#52b788;margin:3px;}
.yr-grid{display:flex;flex-wrap:wrap;gap:4px;margin:4px 0 8px;}
.yr-badge{font-size:.72rem;padding:2px 8px;background:rgba(45,106,79,.15);border:1px solid rgba(82,183,136,.2);border-radius:12px;color:#7fc4a0;}
.yr-badge.on{background:rgba(82,183,136,.28);border-color:#52b788;color:#c8e6c9;font-weight:700;}
section[data-testid="stSidebar"] [data-testid="stCheckbox"]{background:rgba(45,106,79,.07);border-radius:5px;padding:1px 6px;margin:1px 0;border:1px solid rgba(82,183,136,.08);}
section[data-testid="stSidebar"] [data-testid="stCheckbox"] label{font-size:.79rem!important;}
hr{border-color:rgba(82,183,136,.15)!important;}
div[data-baseweb="select"]{background:rgba(10,26,16,.6)!important;}
div[data-baseweb="tag"]{background:rgba(45,106,79,.4)!important;}
.filter-panel{background:rgba(10,26,16,.55);border:1px solid rgba(82,183,136,.18);border-radius:10px;padding:14px 18px;margin-bottom:10px;}
.filter-panel label{font-size:.82rem!important;}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
AVAILABLE_YEARS   = list(range(2020, 2056))
BUILTIN_DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "real_data_extracted")
CACHE_FILE        = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".gdf_cache.pkl")

BASEMAPS = {
    "Супутник (Esri)": "Esri.WorldImagery",
    "OpenStreetMap":   "OpenStreetMap",
    "CartoDB Dark":    "CartoDB.DarkMatter",
    "CartoDB Light":   "CartoDB.Positron",
    "Esri Топо":       "Esri.WorldTopoMap",
}

COUNT_COLORS = ["#1a2e1a","#c6f6d5","#68d391","#38a169","#276749","#1a4731"]
AREA_COLORS  = ["#1a2e1a","#fefcbf","#fbd38d","#f6ad55","#ed8936","#c05621"]
TONS_COLORS  = ["#1a2e1a","#dbeafe","#93c5fd","#3b82f6","#1d4ed8","#1e3a8a"]
DOSE_COLORS  = ["#1a2e1a","#f5d0fe","#e879f9","#c026d3","#86198f","#4a044e"]

YEAR_COLORS = {}
_pal = ["#6ee7b7","#34d399","#10b981","#f59e0b","#f97316","#3b82f6","#8b5cf6",
        "#06b6d4","#84cc16","#f43f5e","#0ea5e9","#a3e635","#fb7185","#22d3ee",
        "#bef264","#fda4af","#67e8f9","#4ade80","#fbbf24","#a78bfa"]
for _i, _yr in enumerate(range(2020, 2056)):
    YEAR_COLORS[_yr] = _pal[_i % len(_pal)]


# ─── HELPERS ─────────────────────────────────────────────────
def parse_date(val):
    if val is None: return None
    if isinstance(val, float) and np.isnan(val): return None
    if isinstance(val, pd.Timestamp):
        try: return val.strftime("%Y-%m-%d")
        except: return None
    s = str(val).strip()
    if s in ("","None","NaT","nan","NaN"): return None
    try:
        n = int(float(s))
        if 30000 < n < 60000:
            return (datetime(1899,12,30)+timedelta(days=n)).strftime("%Y-%m-%d")
    except: pass
    for fmt in ["%Y-%m-%d","%d.%m.%Y","%Y/%m/%d","%d/%m/%Y"]:
        try: return datetime.strptime(s,fmt).strftime("%Y-%m-%d")
        except: pass
    return s[:10] if len(s)>=10 else None

def safe_float(v):
    try:
        if v is None: return 0.0
        r = float(str(v).replace(",",".").strip())
        return 0.0 if r!=r else r
    except: return 0.0

def _dir_hash(directory):
    h = hashlib.md5()
    try:
        for root,_,files in os.walk(directory):
            for f in sorted(files):
                if f.endswith(".shp"):
                    fp = os.path.join(root,f)
                    h.update(f.encode()); h.update(str(os.path.getmtime(fp)).encode())
    except: pass
    return h.hexdigest()


# ─── LOADING ─────────────────────────────────────────────────
def _find_shapefiles(directory):
    year_paths, other_shps = {}, []
    for root,_,files in os.walk(directory):
        for fn in sorted(files):
            if not fn.endswith(".shp"): continue
            full = os.path.join(root,fn)
            base = os.path.splitext(fn)[0]
            yr_str = base.lstrip("cC")
            if yr_str.isdigit() and 2010<=int(yr_str)<=2060:
                year_paths[int(yr_str)] = full
            else:
                other_shps.append(full)
    return year_paths, other_shps

def _read_shp(path):
    for enc in ("cp1252","utf-8","latin-1"):
        try: return gpd.read_file(path, encoding=enc)
        except: pass
    return None

def _norm(g):
    renames = {}
    if "Клас_1" in g.columns: renames["Клас_1"]="Класт"
    if "Блок_1"  in g.columns: renames["Блок_1"]="Блок"
    if renames: g = g.rename(columns=renames)
    if g.crs is None: g=g.set_crs("EPSG:4326")
    elif g.crs.to_epsg()!=4326: g=g.to_crs("EPSG:4326")
    return g

def _save_cache(gdf, sig):
    try:
        with open(CACHE_FILE,"wb") as f:
            pickle.dump({"sig":sig,"gdf":gdf},f,protocol=4)
    except: pass

@st.cache_data(show_spinner=False)
def load_shapefiles_from_dir(directory, _dir_sig=""):
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE,"rb") as f:
                c = pickle.load(f)
            if c.get("sig")==_dir_sig: return c["gdf"]
        except: pass

    year_paths, other_shps = _find_shapefiles(directory)
    base_cols = ["ZONE_NAME_","Area_GPS","Класт","Блок","КПП","Техно","geometry"]

    if year_paths:
        year_frames = {}
        for yr in sorted(year_paths):
            g = _read_shp(year_paths[yr])
            if g is None: continue
            g = _norm(g)
            col_map = {}
            for pat,can in [(f"F{yr}_га",f"га_{yr}"),(f"f{yr}_га",f"га_{yr}"),
                            (f"F{yr}_кі",f"кі_{yr}"),(f"F{yr}_но",f"но_{yr}"),
                            (f"F{yr}",f"dt_{yr}")]:
                if pat in g.columns and can not in col_map.values():
                    col_map[pat]=can
            if col_map: g=g.rename(columns=col_map)
            if f"dt_{yr}" in g.columns: g[f"dt_{yr}"]=g[f"dt_{yr}"].apply(parse_date)
            keep=[c for c in base_cols+[f"га_{yr}",f"кі_{yr}",f"но_{yr}",f"dt_{yr}"] if c in g.columns]
            year_frames[yr]=g[keep].copy()

        if year_frames:
            bases=[]
            for yr in sorted(year_frames):
                df=year_frames[yr]; bc=[c for c in base_cols if c in df.columns]
                sub=df[bc].copy(); sub["_s"]=yr; bases.append(sub)
            base_df=pd.concat(bases,ignore_index=True)
            base_df=base_df.sort_values("_s").drop_duplicates("ZONE_NAME_",keep="last").drop(columns=["_s"])
            for yr,df in year_frames.items():
                yr_cols=[c for c in [f"га_{yr}",f"кі_{yr}",f"но_{yr}",f"dt_{yr}"] if c in df.columns]
                if not yr_cols: continue
                tmp=df[["ZONE_NAME_"]+yr_cols].copy()
                if f"dt_{yr}" in tmp.columns: tmp[f"dt_{yr}"]=tmp[f"dt_{yr}"].apply(parse_date)
                base_df=base_df.merge(tmp,on="ZONE_NAME_",how="left")
            for yr in year_frames:
                for pf in ("га_","кі_","но_"):
                    c=f"{pf}{yr}"
                    if c in base_df.columns: base_df[c]=base_df[c].apply(safe_float)
            gdf=gpd.GeoDataFrame(base_df,crs="EPSG:4326")
            gdf["geometry"]=gdf["geometry"].simplify(.0001,preserve_topology=True)
            _save_cache(gdf,_dir_sig); return gdf

    for path in other_shps:
        g=_read_shp(path)
        if g is None: continue
        g=_norm(g)
        for yr in AVAILABLE_YEARS:
            col_map={}
            for pat,can in [(f"F{yr}_га",f"га_{yr}"),(f"F{yr}_кі",f"кі_{yr}"),
                            (f"F{yr}_но",f"но_{yr}"),(f"F{yr}",f"dt_{yr}")]:
                if pat in g.columns and can not in col_map.values(): col_map[pat]=can
            if col_map: g=g.rename(columns=col_map)
        for yr in AVAILABLE_YEARS:
            if f"dt_{yr}" in g.columns: g[f"dt_{yr}"]=g[f"dt_{yr}"].apply(parse_date)
            for pf in ("га_","кі_","но_"):
                c=f"{pf}{yr}"
                if c in g.columns: g[c]=g[c].apply(safe_float)
        g["geometry"]=g["geometry"].simplify(.0001,preserve_topology=True)
        _save_cache(g,_dir_sig); return g
    return None

def load_from_zip_upload(f):
    with tempfile.TemporaryDirectory() as tmp:
        zp=os.path.join(tmp,"u.zip")
        with open(zp,"wb") as fh: fh.write(f.read())
        with zipfile.ZipFile(zp,"r") as z: z.extractall(tmp)
        return load_shapefiles_from_dir(tmp,_dir_hash(tmp))


# ─── STATS ───────────────────────────────────────────────────
def compute_stats_df(df, sel_years, avail_years):
    sel=[yr for yr in sel_years if yr in avail_years]
    n=len(df)
    counts=np.zeros(n,int); tot_ha=np.zeros(n); tot_t=np.zeros(n)
    tot_dose=np.zeros(n); dose_n=np.zeros(n,int)
    last_d=[None]*n; evts=[[] for _ in range(n)]
    for yr in sel:
        hc=f"га_{yr}"
        if hc not in df.columns: continue
        ha=df[hc].values.astype(float)
        ki=df[f"кі_{yr}"].values.astype(float) if f"кі_{yr}" in df.columns else np.zeros(n)
        no=df[f"но_{yr}"].values.astype(float) if f"но_{yr}" in df.columns else np.zeros(n)
        dt=df[f"dt_{yr}"].values if f"dt_{yr}" in df.columns else [None]*n
        m=ha>0
        counts+=m.astype(int); tot_ha+=np.where(m,ha,0); tot_t+=np.where(m,ki,0)
        tot_dose+=np.where(m,no,0); dose_n+=m.astype(int)
        for i in np.where(m)[0]:
            d=dt[i]
            if isinstance(d,float) and np.isnan(d): d=None
            d=str(d) if d else None
            evts[i].append({"year":yr,"area_ha":round(float(ha[i]),2),
                "total_t":round(float(ki[i]),2),"dose_t_ha":round(float(no[i]),3),"date":d})
            if d: last_d[i]=d
    avg_dose=np.where(dose_n>0,tot_dose/dose_n,0.0)
    stats=[{"count":int(counts[i]),"events":sorted(evts[i],key=lambda e:e["year"]),
        "last_date":last_d[i],"total_ha":round(float(tot_ha[i]),2),
        "total_t":round(float(tot_t[i]),2),"avg_dose":round(float(avg_dose[i]),3)}
        for i in range(n)]
    out=df.copy()
    out["_count"]=counts; out["_total_ha"]=np.round(tot_ha,2)
    out["_total_t"]=np.round(tot_t,2); out["_avg_dose"]=np.round(avg_dose,3)
    out["_last_date"]=last_d; out["_stats"]=stats
    return out


# ─── COLOR ───────────────────────────────────────────────────
def get_color(count,ha,t,dose,mode,mx):
    if count==0: return "#1a2e1a"
    if mode=="solid": return "#52b788"
    def idx(v,m): return min(5,max(1,int(round(v/max(m,1)*5))))
    if mode=="count": return COUNT_COLORS[idx(count,mx["count"])]
    if mode=="area":  return AREA_COLORS [idx(ha,   mx["ha"])]
    if mode=="tons":  return TONS_COLORS [idx(t,    mx["t"])]
    if mode=="dose":  return DOSE_COLORS [idx(dose, mx["dose"])]
    return "#52b788"


# ─── GEOJSON BUILDERS ────────────────────────────────────────
@st.cache_data(show_spinner=False)
def build_geojson_layer(_gdf, color_mode, maxima_json, sel_key):
    mx=json.loads(maxima_json); features=[]
    for _,row in _gdf.iterrows():
        g=row.geometry
        if g is None or g.is_empty: continue
        s=row["_stats"]
        fc=get_color(s["count"],s["total_ha"],s["total_t"],s.get("avg_dose",0),color_mode,mx)
        props={"fc":fc,"fo":0.78 if s["count"]>0 else 0.18,
            "name":str(row.get("ZONE_NAME_","")),
            "klast":str(row.get("Класт","—")),"blok":str(row.get("Блок","—")),
            "area":round(float(row.get("Area_GPS",0) or 0),2),
            "cnt":int(s["count"]),"tha":float(s["total_ha"]),
            "tt":float(s["total_t"]),"dose":float(s.get("avg_dose",0)),
            "ldate":s["last_date"] or "—",
            "ev":json.dumps(s["events"],ensure_ascii=False)}
        features.append({"type":"Feature","geometry":g.__geo_interface__,"properties":props})
    return {"type":"FeatureCollection","features":features}

@st.cache_data(show_spinner=False)
def build_year_geojson(_gdf, yr, yr_color, sel_key):
    hc=f"га_{yr}"
    if hc not in _gdf.columns: return {"type":"FeatureCollection","features":[]}
    sub=_gdf[_gdf[hc].fillna(0)>0]; features=[]
    for _,row in sub.iterrows():
        g=row.geometry
        if g is None or g.is_empty: continue
        features.append({"type":"Feature","geometry":g.__geo_interface__,"properties":{
            "name":str(row.get("ZONE_NAME_","")),"klast":str(row.get("Класт","—")),
            "blok":str(row.get("Блок","—")),
            "ha":round(safe_float(row.get(hc,0)),2),
            "ki":round(safe_float(row.get(f"кі_{yr}",0)),2),
            "no":round(safe_float(row.get(f"но_{yr}",0)),3),
            "dt":str(row.get(f"dt_{yr}","") or "—"),
            "yr":yr,"col":yr_color}})
    return {"type":"FeatureCollection","features":features}


# ─── JS POPUPS ───────────────────────────────────────────────
POPUP_JS = (
    "function(feature,layer){"
    "var p=feature.properties;"
    "if(!p.cnt||p.cnt===0)return;"
    "var ev=JSON.parse(p.ev||'[]');"
    "var seas=ev.map(function(e){"
        "return '<span style=\"background:rgba(82,183,136,.18);border:1px solid #52b788;"
        "border-radius:4px;padding:1px 7px;margin:2px;font-size:11px;color:#74c69b;"
        "display:inline-block;\">'+e.year+'</span>';"
    "}).join('');"
    "var rows='';"
    "if(ev.length>0){"
        "rows='<div style=\"font-size:11px;color:#7fc4a0;margin:8px 0 4px;\">Деталі:</div>';"
        "rows+='<table style=\"width:100%;font-size:10px;border-collapse:collapse;\">';"
        "rows+='<tr style=\"color:#7fc4a0;\"><th style=\"padding:2px 4px;text-align:left;\">Рік</th>"
        "<th style=\"padding:2px 4px;text-align:left;\">Площа</th>"
        "<th style=\"padding:2px 4px;text-align:left;\">Норма</th>"
        "<th style=\"padding:2px 4px;text-align:left;\">Тонн</th>"
        "<th style=\"padding:2px 4px;text-align:left;\">Дата</th></tr>';"
        "ev.forEach(function(e){"
        "rows+='<tr style=\"border-bottom:1px solid rgba(82,183,136,.07);\">'"
        "+'<td style=\"color:#f4a261;font-weight:700;padding:2px 4px;\">'+e.year+'</td>'"
        "+'<td style=\"padding:2px 4px;\">'+e.area_ha+' га</td>'"
        "+'<td style=\"padding:2px 4px;\">'+e.dose_t_ha+' т/га</td>'"
        "+'<td style=\"padding:2px 4px;color:#93c5fd;\">'+e.total_t+' т</td>'"
        "+'<td style=\"color:#a8d5b5;padding:2px 4px;\">'+(e.date||'—')+'</td></tr>';});"
        "rows+='</table>';}"
    "var db='';"
    "if(p.dose>0){"
    "var pct=Math.min(100,Math.round(p.dose/5*100));"
    "db='<div style=\"margin-top:8px;\">'+"
    "'<div style=\"font-size:10px;color:#7fc4a0;margin-bottom:3px;\">Сер. норма: '"
    "+'<b style=\"color:#e879f9;\">'+p.dose+' т/га</b></div>'+"
    "'<div style=\"background:rgba(255,255,255,.08);border-radius:4px;height:5px;\">'+"
    "'<div style=\"background:linear-gradient(90deg,#c026d3,#e879f9);height:5px;"
    "border-radius:4px;width:'+pct+'%\"></div></div></div>';}"
    "var h='<div style=\"font-family:Arial,sans-serif;background:#0d1f14;color:#c8e6c9;"
    "border-radius:8px;padding:14px;min-width:300px;max-width:440px;"
    "border:1px solid rgba(82,183,136,.2);\">'"
    "+'<div style=\"font-size:14px;font-weight:700;color:#52b788;border-bottom:1px solid #1a4731;"
    "padding-bottom:6px;margin-bottom:10px;\">&#127807; '+p.name+'</div>'"
    "+'<table style=\"width:100%;font-size:11px;border-collapse:collapse;margin-bottom:6px;\">'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 5px;\">Кластер</td>'"
    "+'<td style=\"color:#f4a261;font-weight:600;padding:2px 5px;\">'+p.klast+'</td>'"
    "+'<td style=\"color:#7fc4a0;padding:2px 5px;\">Блок</td>'"
    "+'<td style=\"padding:2px 5px;\">'+p.blok+'</td></tr>'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 5px;\">Площа поля</td>'"
    "+'<td style=\"padding:2px 5px;\">'+p.area+' га</td>'"
    "+'<td style=\"color:#7fc4a0;padding:2px 5px;\">Разів</td>'"
    "+'<td style=\"color:#52b788;font-weight:700;font-size:15px;padding:2px 5px;\">'+p.cnt+'</td></tr>'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 5px;\">&#8721; Площа</td>'"
    "+'<td style=\"color:#68d391;padding:2px 5px;\">'+p.tha+' га</td>'"
    "+'<td style=\"color:#7fc4a0;padding:2px 5px;\">&#8721; Тонн</td>'"
    "+'<td style=\"color:#93c5fd;padding:2px 5px;\">'+p.tt+' т</td></tr>'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 5px;\">Остання дата</td>'"
    "+'<td colspan=\"3\" style=\"color:#f4a261;font-weight:700;padding:2px 5px;\">'+p.ldate+'</td></tr>'"
    "+'</table>'+db"
    "+'<div style=\"font-size:11px;color:#7fc4a0;margin:8px 0 3px;\">Сезони:</div>'"
    "+'<div style=\"margin-bottom:6px;\">'+(seas||'<span style=\"color:#555\">—</span>')+'</div>'"
    "+rows+'</div>';"
    "layer.bindPopup(h,{maxWidth:460});}"
)

YEAR_POPUP_JS = (
    "function(feature,layer){"
    "var p=feature.properties;"
    "var db='';"
    "if(p.no>0){"
    "var pct=Math.min(100,Math.round(p.no/5*100));"
    "db='<div style=\"background:rgba(255,255,255,.08);border-radius:3px;height:4px;margin-top:4px;\">'+"
    "'<div style=\"background:linear-gradient(90deg,#c026d3,#e879f9);"
    "height:4px;border-radius:3px;width:'+pct+'%\"></div></div>';}"
    "var h='<div style=\"font-family:Arial,sans-serif;background:#0d1f14;color:#c8e6c9;"
    "padding:12px 14px;border-radius:8px;min-width:210px;\">'"
    "+'<b style=\"color:#52b788;font-size:13px;\">'+p.name+'</b><br>'"
    "+'<div style=\"display:inline-block;border-radius:4px;padding:1px 8px;"
    "font-size:11px;color:#c8e6c9;background:rgba(82,183,136,.2);"
    "border:1px solid #52b788;margin:5px 0 6px;\">'+p.yr+'</div>'"
    "+'<table style=\"font-size:11px;border-collapse:collapse;\">'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 6px 2px 0;\">Кластер</td>"
    "<td style=\"color:#f4a261;\">'+p.klast+'</td></tr>'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 6px 2px 0;\">Блок</td><td>'+p.blok+'</td></tr>'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 6px 2px 0;\">Площа</td><td><b>'+p.ha+' га</b></td></tr>'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 6px 2px 0;\">Тонн</td>"
    "<td style=\"color:#93c5fd;\"><b>'+p.ki+' т</b></td></tr>'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 6px 2px 0;\">Норма</td>"
    "<td style=\"color:#e879f9;\"><b>'+p.no+' т/га</b></td></tr>'"
    "+'<tr><td style=\"color:#7fc4a0;padding:2px 6px 2px 0;\">Дата</td>"
    "<td style=\"color:#f4a261;\">'+p.dt+'</td></tr>'"
    "+'</table>'+db+'</div>';"
    "layer.bindPopup(h,{maxWidth:280});}"
)


# ─────────────────────────────────────────────────────────────
# SIDEBAR — only data source & years
# ─────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:12px 0 18px;">
        <div style="font-size:2.2rem;margin-bottom:4px;">🌾</div>
        <div style="font-size:1.05rem;font-weight:800;color:#52b788;">АгроВапнування</div>
        <div style="font-size:.6rem;color:#4a7c5f;text-transform:uppercase;letter-spacing:2.5px;margin-top:2px;">Меліоранти 2020–2055</div>
    </div>""", unsafe_allow_html=True)

    st.markdown("### 📂 Джерело")
    data_src = st.radio("", ["🌍 Завантажені дані","📁 ZIP з шейпами"],
                        label_visibility="collapsed")
    gdf = None
    if data_src == "📁 ZIP з шейпами":
        upl = st.file_uploader("ZIP (shapefiles)", type=["zip"], label_visibility="collapsed")
        if upl:
            with st.spinner("Обробка..."):
                gdf = load_from_zip_upload(upl)
            if gdf is None: st.error("Не вдалося зчитати шейпи")
    else:
        if os.path.exists(BUILTIN_DATA_PATH):
            sig = _dir_hash(BUILTIN_DATA_PATH)
            with st.spinner("Завантаження..."): gdf = load_shapefiles_from_dir(BUILTIN_DATA_PATH, sig)
        else:
            st.warning("Папку real_data_extracted не знайдено")

    available_years = []
    year_field_counts = {}
    if gdf is not None:
        for yr in AVAILABLE_YEARS:
            col = f"га_{yr}"
            if col in gdf.columns:
                cnt = int((gdf[col].fillna(0)>0).sum())
                available_years.append(yr)
                year_field_counts[yr] = cnt

    if gdf is not None and available_years:
        st.markdown("---")
        st.markdown("### 🗓️ Роки")
        if "selected_years" not in st.session_state:
            st.session_state.selected_years = list(available_years)

        ca, cb = st.columns(2)
        with ca:
            if st.button("✅ Всі", use_container_width=True, key="btn_all"):
                st.session_state.selected_years = list(available_years)
        with cb:
            if st.button("✖ Жодного", use_container_width=True, key="btn_none"):
                st.session_state.selected_years = []

        badge_html = '<div class="yr-grid">'
        for yr in available_years:
            cls = "on" if yr in st.session_state.selected_years else ""
            badge_html += f'<span class="yr-badge {cls}">{yr}</span>'
        badge_html += '</div>'
        st.markdown(badge_html, unsafe_allow_html=True)

        new_sel = []
        for yr in available_years:
            cnt = year_field_counts.get(yr,0)
            dot = "●" if cnt>0 else "○"
            if st.checkbox(f"{dot} {yr} · {cnt} п.", value=(yr in st.session_state.selected_years), key=f"yr_{yr}"):
                new_sel.append(yr)
        st.session_state.selected_years = new_sel
        selected_years = new_sel
        if not selected_years: st.warning("Оберіть рік")
    else:
        selected_years = []


# ─────────────────────────────────────────────────────────────
# MAIN HEADER
# ─────────────────────────────────────────────────────────────
st.markdown("""
<div style="padding:4px 0 18px;">
<span style="font-size:1.9rem;font-weight:800;color:#52b788;">🌾 АгроВапнування</span>
<span style="color:#4a7c5f;font-size:.82rem;margin-left:12px;text-transform:uppercase;letter-spacing:2px;">Внесення меліорантів · 2020–2055</span>
</div>""", unsafe_allow_html=True)

if gdf is None:
    st.markdown('<div class="no-data-box" style="max-width:500px;margin:60px auto;"><div style="font-size:3rem;">📂</div><br><b>Дані не завантажено</b></div>', unsafe_allow_html=True)
    st.stop()
if not selected_years:
    st.warning("Оберіть рік у бічній панелі."); st.stop()


# ─────────────────────────────────────────────────────────────
# FILTERS — on top of main area (moved from sidebar)
# ─────────────────────────────────────────────────────────────
with st.expander("🔽 Фільтри та налаштування карти", expanded=True):
    fc1, fc2, fc3, fc4, fc5 = st.columns([2, 2, 1.5, 1.5, 1])

    with fc1:
        clusters_all = sorted(gdf["Класт"].dropna().unique())
        sel_clusters = st.multiselect("🏢 Кластер", clusters_all, default=[],
                                      placeholder="Всі кластери", key="filter_clusters")
    with fc2:
        tmp_gdf = gdf if not sel_clusters else gdf[gdf["Класт"].isin(sel_clusters)]
        blocks_all = sorted(tmp_gdf["Блок"].dropna().unique())
        sel_blocks = st.multiselect("📦 Блок", blocks_all, default=[],
                                    placeholder="Всі блоки", key="filter_blocks")
    with fc3:
        basemap_name = st.selectbox("🗺️ Підкладка", list(BASEMAPS.keys()), key="basemap_sel")

    with fc4:
        COLOR_OPTIONS = {"🔢 К-сть вапнувань":"count","⚖️ Тоннаж":"tons",
                         "💊 Норма внесення (т/га)":"dose","📐 Площа (га)":"area","🟢 Однорідний":"solid"}
        color_label = st.selectbox("🎨 Колір полів", list(COLOR_OPTIONS.keys()), key="color_sel")
        color_mode  = COLOR_OPTIONS[color_label]

    with fc5:
        show_no_data = st.checkbox("Без вапнування", value=False, key="show_nodata")
        show_yr_lyrs = st.checkbox("Шари по роках", value=True, key="show_yr")


# ─── Apply filters ───────────────────────────────────────────
filtered = gdf.copy()
if sel_clusters: filtered = filtered[filtered["Класт"].isin(sel_clusters)]
if sel_blocks:   filtered = filtered[filtered["Блок"].isin(sel_blocks)]
filtered = filtered.reset_index(drop=True)

filtered = compute_stats_df(filtered, selected_years, available_years)
display  = filtered if show_no_data else filtered[filtered["_count"]>0].reset_index(drop=True)

tf  = len(display)
lf  = int((display["_count"]>0).sum())
tha = round(float(display["_total_ha"].sum()),1)
tt  = round(float(display["_total_t"].sum()),1)
mx  = int(display["_count"].max()) if tf>0 else 0
avg = round(float(display["_avg_dose"].mean()),2) if tf>0 else 0

c1,c2,c3,c4,c5,c6 = st.columns(6)
c1.metric("Полів",tf); c2.metric("Вапновано",lf)
c3.metric("∑ Площа га",f"{tha:,.0f}"); c4.metric("∑ Тонн",f"{tt:,.0f}")
c5.metric("Макс. сезонів",mx); c6.metric("Сер. норма т/га",avg)
st.markdown("---")

tab_map, tab_table, tab_field = st.tabs(["🗺️ Карта","📊 Таблиця","🔍 Деталі поля"])


# ════════════════════════════════════════
# MAP TAB
# ════════════════════════════════════════
with tab_map:
    if len(display)==0:
        st.markdown('<div class="no-data-box">🌿 Немає полів</div>', unsafe_allow_html=True)
        st.stop()

    bounds = display.total_bounds
    center = [(bounds[1]+bounds[3])/2, (bounds[0]+bounds[2])/2]
    map_col, stat_col = st.columns([4,1])

    with stat_col:
        st.markdown("#### 📊 Зведення")
        pct = round(lf/tf*100,1) if tf>0 else 0
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-lbl">Вапновано</div><div class="stat-val">{lf}</div>
            <div class="stat-lbl">з {tf} полів</div>
            <div class="stat-bar-wrap"><div class="stat-bar" style="background:linear-gradient(90deg,#52b788,#34d399);width:{pct}%"></div></div>
            <div class="stat-lbl">{pct}%</div>
        </div>""", unsafe_allow_html=True)

        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-lbl">&#8721; Тонн</div><div class="stat-val">{tt:,.0f}</div>
            <div class="stat-lbl">Площа: {tha:,.0f} га</div>
        </div>""", unsafe_allow_html=True)

        avg_d = round(float(display[display["_count"]>0]["_avg_dose"].mean()),2) if lf>0 else 0
        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-lbl">Сер. норма</div>
            <div class="stat-val" style="color:#e879f9;">{avg_d}</div>
            <div class="stat-lbl">т/га</div>
            <div class="stat-bar-wrap"><div class="stat-bar" style="background:linear-gradient(90deg,#c026d3,#e879f9);width:{min(100,round(avg_d/5*100))}%"></div></div>
        </div>""", unsafe_allow_html=True)

        st.markdown(f"""
        <div class="stat-card">
            <div class="stat-lbl">Макс. сезонів</div>
            <div class="stat-val">{mx}</div><div class="stat-lbl">на 1 поле</div>
        </div>""", unsafe_allow_html=True)

        if "Класт" in display.columns:
            st.markdown("#### 🏢 Кластери")
            top_cl = (display[display["_count"]>0].groupby("Класт")["_count"]
                      .count().sort_values(ascending=False).head(5))
            for cl,cnt in top_cl.items():
                p2 = round(cnt/lf*100,0) if lf else 0
                sh = str(cl)[:11]+"…" if len(str(cl))>11 else str(cl)
                st.markdown(f"""
                <div style="margin:3px 0;">
                    <div style="display:flex;justify-content:space-between;font-size:.7rem;color:#a8d5b5;margin-bottom:2px;">
                        <span>{sh}</span><span style="color:#52b788;">{cnt}</span></div>
                    <div class="stat-bar-wrap"><div class="stat-bar" style="background:#38a169;width:{p2}%"></div></div>
                </div>""", unsafe_allow_html=True)

    with map_col:
        tile_name = BASEMAPS[basemap_name]
        m = folium.Map(location=center, zoom_start=9, tiles=tile_name, prefer_canvas=True)

        # Fullscreen control
        Fullscreen(
            position="topleft",
            title="Розгорнути на весь екран",
            title_cancel="Згорнути",
            force_separate_button=True,
        ).add_to(m)

        max_count = int(display["_count"].max()) if len(display)>0 else 1
        max_ha    = float(display["_total_ha"].max()) if len(display)>0 else 1
        max_t     = float(display["_total_t"].max())  if len(display)>0 else 1
        max_dose  = float(display["_avg_dose"].max()) if len(display)>0 else 1
        mx_json   = json.dumps({"count":max_count,"ha":max_ha,"t":max_t,"dose":max_dose})
        sel_key   = f"{sorted(sel_clusters)}_{sorted(sel_blocks)}_{sorted(selected_years)}_{color_mode}_{show_no_data}"

        fc_data = build_geojson_layer(display, color_mode, mx_json, sel_key)
        sfg = folium.FeatureGroup(name="📊 Зведений шар", show=True)
        folium.GeoJson(
            fc_data,
            style_function=lambda f:{"fillColor":f["properties"]["fc"],"color":"#0a1a10",
                "weight":0.6,"fillOpacity":f["properties"]["fo"]},
            tooltip=folium.GeoJsonTooltip(
                fields=["name","klast","cnt","tt","dose"],
                aliases=["🌾 Поле:","Кластер:","Разів:","∑ т:","Норма:"],
                style="background:#0d1f14;color:#52b788;border:1px solid #2d6a4f;font-size:12px;border-radius:6px;"),
            on_each_feature=POPUP_JS,
        ).add_to(sfg)
        sfg.add_to(m)

        if show_yr_lyrs:
            for yr in sorted(selected_years):
                if yr not in available_years: continue
                yc  = YEAR_COLORS.get(yr,"#52b788")
                yfc = build_year_geojson(display,yr,yc,sel_key)
                if not yfc["features"]: continue
                fg = folium.FeatureGroup(name=f"📅 {yr}",show=False)
                folium.GeoJson(
                    yfc,
                    style_function=lambda f:{"fillColor":f["properties"]["col"],"color":"#1a4731",
                        "weight":1.2,"fillOpacity":0.72},
                    tooltip=folium.GeoJsonTooltip(
                        fields=["name","ha","no","ki","dt"],
                        aliases=["Поле:","га:","Норма:","Тонн:","Дата:"],
                        style="background:#0d1f14;color:#52b788;border:1px solid #2d6a4f;font-size:12px;border-radius:6px;"),
                    on_each_feature=YEAR_POPUP_JS,
                ).add_to(fg)
                fg.add_to(m)

        folium.LayerControl(collapsed=True, position="topright").add_to(m)
        try: m.fit_bounds([[bounds[1],bounds[0]],[bounds[3],bounds[2]]])
        except: pass

        color_meta = {
            "count":(COUNT_COLORS,"К-сть вапнувань",["Без обробки","1","2","3","4","5+"]),
            "area": (AREA_COLORS, "Площа (га)",     ["0","мало","25%","50%","75%","макс."]),
            "tons": (TONS_COLORS, "Тоннаж (т)",     ["0","20%","40%","60%","80%","макс."]),
            "dose": (DOSE_COLORS, "Норма внесення (т/га)",["0","низька","помірна","серед.","висока","макс."]),
            "solid":(["#1a2e1a","#52b788"],"Статус",["Без вапн.","Вапновано"]),
        }
        lcolors,ltitle,llabels = color_meta.get(color_mode,color_meta["count"])
        legend = ('<div style="position:fixed;bottom:24px;left:24px;z-index:9999;'
            'background:rgba(10,26,16,.94);border:1px solid rgba(82,183,136,.28);'
            'border-radius:10px;padding:11px 14px;min-width:125px;box-shadow:0 4px 24px rgba(0,0,0,.6);">'
            f'<div style="font-family:sans-serif;font-size:9px;color:#52b788;'
            f'text-transform:uppercase;letter-spacing:1.5px;font-weight:700;margin-bottom:7px;">{ltitle}</div>'
            + "".join(f'<div style="display:flex;align-items:center;gap:6px;margin:2px 0;">'
                f'<div style="width:10px;height:10px;background:{c};border-radius:2px;flex-shrink:0;"></div>'
                f'<span style="font-family:sans-serif;font-size:9px;color:#c8e6c9;">{l}</span></div>'
                for c,l in zip(lcolors,llabels))
            + '</div>')
        m.get_root().html.add_child(folium.Element(legend))
        st_folium(m, width=None, height=620, returned_objects=[])


# ════════════════════════════════════════
# TABLE TAB
# ════════════════════════════════════════
with tab_table:
    st.markdown("### 📊 Зведена таблиця")
    trows=[]
    for _,row in display.iterrows():
        s=row["_stats"]
        trows.append({"Поле":row.get("ZONE_NAME_","—"),"Кластер":row.get("Класт","—"),
            "Блок":row.get("Блок","—"),"Площа поля га":round(float(row.get("Area_GPS",0) or 0),2),
            "К-сть вапнувань":s["count"],"∑ Площа га":s["total_ha"],"∑ Тонн":s["total_t"],
            "Норма внесення т/га":s.get("avg_dose",0),
            "Сезони":", ".join(str(e["year"]) for e in s["events"]) or "—",
            "Остання дата":s["last_date"] or "—"})
    df_t = pd.DataFrame(trows)

    cc1, cc2 = st.columns([2, 2])
    with cc1:
        sort_by = st.selectbox("Сортувати за",["К-сть вапнувань","∑ Тонн","∑ Площа га","Норма внесення т/га","Поле"])
    with cc2:
        all_field_names_table = sorted(df_t["Поле"].dropna().unique().tolist())
        sel_fields_table = st.multiselect("🔍 Вибір полів", all_field_names_table,
                                          default=[], placeholder="Всі поля...",
                                          key="table_field_filter")

    df_show = df_t.sort_values(sort_by, ascending=(sort_by=="Поле"))
    if sel_fields_table:
        df_show = df_show[df_show["Поле"].isin(sel_fields_table)]
    st.dataframe(df_show, use_container_width=True, hide_index=True, height=420,
        column_config={"К-сть вапнувань":st.column_config.NumberColumn("🌾 Разів",format="%d"),
            "∑ Тонн":st.column_config.NumberColumn("⚖️ Тонн",format="%.1f"),
            "∑ Площа га":st.column_config.NumberColumn("📐 га",format="%.2f"),
            "Площа поля га":st.column_config.NumberColumn("🗺️ Поле га",format="%.2f"),
            "Норма внесення т/га":st.column_config.NumberColumn("💊 Норма",format="%.3f")})
    yr_str = f"{min(selected_years)}-{max(selected_years)}" if selected_years else "all"
    st.download_button("⬇️ CSV", df_show.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"vapnuvannya_{yr_str}.csv", mime="text/csv")
    st.markdown("### 🏢 По кластерах")
    cs = df_show.groupby("Кластер").agg(
        Полів=("Поле","count"),
        Вапновано=("К-сть вапнувань",lambda x:(x>0).sum()),
        Площа_га=("∑ Площа га","sum"),Тонн=("∑ Тонн","sum"),
        Норма_серед=("Норма внесення т/га","mean")).reset_index()
    cs["Площа_га"]=cs["Площа_га"].round(1); cs["Тонн"]=cs["Тонн"].round(1)
    cs["Норма_серед"]=cs["Норма_серед"].round(3)
    cs["%"]=(cs["Вапновано"]/cs["Полів"]*100).round(1).astype(str)+"%"
    st.dataframe(cs, use_container_width=True, hide_index=True)


# ════════════════════════════════════════
# FIELD DETAIL TAB
# ════════════════════════════════════════
with tab_field:
    st.markdown("### 🔍 Картка поля")
    if len(display)==0:
        st.markdown('<div class="no-data-box">Немає полів</div>', unsafe_allow_html=True)
        st.stop()

    all_names = sorted(display["ZONE_NAME_"].dropna().tolist())

    sel_field = st.selectbox(
        f"Оберіть поле ({len(all_names)} доступно)",
        all_names, key="field_detail_select")

    if not sel_field:
        st.markdown('<div class="no-data-box">🔍 Оберіть поле зі списку</div>', unsafe_allow_html=True)
        st.stop()

    fr = display[display["ZONE_NAME_"]==sel_field].iloc[0]
    fs = fr["_stats"]
    st.markdown("---")

    fa,fb,fc_,fd,fe = st.columns(5)
    fa.metric("Поле", sel_field[:18]+"…" if len(sel_field)>18 else sel_field)
    fb.metric("Кластер",fr.get("Класт","—")); fc_.metric("Блок",fr.get("Блок","—"))
    fd.metric("Вапнувань",fs["count"]); fe.metric("Остання дата",fs["last_date"] or "—")

    fg_,fh,fi,fj = st.columns(4)
    fg_.metric("Площа поля",f"{round(float(fr.get('Area_GPS',0) or 0),2)} га")
    fh.metric("∑ Площа обробки",f"{fs['total_ha']} га")
    fi.metric("∑ Тонн меліоранту",f"{fs['total_t']} т")
    fj.metric("Сер. норма",f"{fs.get('avg_dose',0)} т/га")
    st.markdown("---")

    if fs["events"]:
        st.markdown("#### 📋 Хронологія")
        for ev in fs["events"]:
            ds = f"📅 {ev['date']}" if ev["date"] else "📅 дата не вказана"
            st.markdown(f"""<div class="liming-event">
                <span style="color:#f4a261;font-size:1.05rem;font-weight:700;">{ev['year']}</span>
                &nbsp;|&nbsp; 📐 <b>{ev['area_ha']}</b> га
                &nbsp;|&nbsp; 💊 <b>{ev['dose_t_ha']}</b> т/га
                &nbsp;|&nbsp; ⚖️ <b style="color:#93c5fd;">{ev['total_t']}</b> т
                &nbsp;|&nbsp; {ds}
            </div>""", unsafe_allow_html=True)

        st.markdown("#### 📈 Динаміка")
        ch_df = pd.DataFrame(fs["events"]).set_index("year")[["area_ha","total_t"]]
        ch_df.columns = ["Площа га","Тонн"]
        st.bar_chart(ch_df, use_container_width=True)

        badges = " ".join(f'<span class="info-badge">{e["year"]}</span>' for e in fs["events"])
        st.markdown(f"**Сезони:** {badges}", unsafe_allow_html=True)
    else:
        st.markdown('<div class="no-data-box">🌿 За обраний період вапнування не зафіксовано.</div>', unsafe_allow_html=True)

    st.markdown("#### 📅 Всі роки")
    yr_rows=[]
    for yr in available_years:
        ha=safe_float(fr.get(f"га_{yr}",0))
        if ha>0:
            yr_rows.append({"Рік":yr,"Площа га":round(ha,2),
                "∑ Тонн":round(safe_float(fr.get(f"кі_{yr}",0)),2),
                "Норма внесення т/га":round(safe_float(fr.get(f"но_{yr}",0)),3),
                "Дата":fr.get(f"dt_{yr}") or "—"})
    if yr_rows: st.dataframe(pd.DataFrame(yr_rows),use_container_width=True,hide_index=True)
    else: st.markdown('<div style="color:#7fc4a0;font-size:.85rem;">Немає записів</div>',unsafe_allow_html=True)

st.markdown("---")
st.markdown('<div style="text-align:center;color:#2d5a3d;font-size:.72rem;padding:6px 0;">🌾 АгроВапнування · Streamlit + Folium</div>',unsafe_allow_html=True)