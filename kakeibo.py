import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore
import json

# --- 1. Firebase初期化（公開時とローカル時で切り替え） ---
if not firebase_admin._apps:
    if "firebase" in st.secrets: # 公開用（Streamlit Cloud）の設定
        key_dict = json.loads(st.secrets["firebase"]["key"])
        cred = credentials.Certificate(key_dict)
    else: # ローカル開発用の設定
        cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)

db = firestore.client()

# --- 2. 画面構成 ---
st.title("💰 みんなの家計簿シェア")

# 収入設定（以前の表データ）
income_options = {
    "20万円": 165000, "25万円": 205000, "30万円": 245000, 
    "35万円": 283000, "40万円": 321000, "45万円": 355000, 
    "50万円": 390000, "60万円": 450000, "70万円": 510000, 
    "80万円": 570000, "83.3万円 (年収1000万円)": 590000
}

st.header("📌 入力フォーム")
user_name = st.text_input("名前（ニックネーム）", "ゲスト")
selected_gross = st.selectbox("額面月収を選択", options=list(income_options.keys()))
income = income_options[selected_gross]

# 支出の入力（1000円単位）
food = st.number_input("食費", min_value=0, step=1000, value=30000)
rent = st.number_input("家賃", min_value=0, step=1000, value=60000)
hobby = st.number_input("趣味娯楽", min_value=0, step=1000, value=10000)

total_expense = food + rent + hobby
balance = income - total_expense

# --- 3. 保存ボタン ---
if st.button("この内容をデータベースに保存する"):
    doc_ref = db.collection("kakeibo_logs").document()
    doc_ref.set({
        "name": user_name,
        "income": income,
        "expense": total_expense,
        "balance": balance,
        "timestamp": firestore.SERVER_TIMESTAMP
    })
    st.success("Firebaseに保存しました！")

# --- 4. 履歴の表示（みんなのデータ） ---
st.divider()
st.header("📊 みんなの最近の記録")
docs = db.collection("kakeibo_logs").order_by("timestamp", direction=firestore.Query.DESCENDING).limit(10).stream()

for doc in docs:
    d = doc.to_dict()
    st.write(f"👤 {d['name']}さん | 支出: {d['expense']:,}円 | 残金: {d['balance']:,}円")