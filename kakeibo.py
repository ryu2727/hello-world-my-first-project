import streamlit as st
import firebase_admin
from firebase_admin import credentials, firestore
import json

# --- 1. Firebase初期化（エラーが起きにくい最新の書き方） ---
# --- Firebase初期化（どんな貼り付け方でも動くように強化版） ---
if not firebase_admin._apps:
    if "firebase" in st.secrets:
        # Secretsから文字列を取り出す
        raw_json = st.secrets["firebase"]["json_data"]
        # 文字列をPythonで使える辞書に変換する
        key_dict = json.loads(raw_json)
        
        # 秘密鍵の改行補正（これがないとエラーになる）
        if "private_key" in key_dict:
            key_dict["private_key"] = key_dict["private_key"].replace("\\n", "\n")
            
        cred = credentials.Certificate(key_dict)
    else:
        # ローカル環境用
        cred = credentials.Certificate("serviceAccountKey.json")
    
    firebase_admin.initialize_app(cred)

db = firestore.client()

# --- 2. 画面構成と入力フォーム ---
st.title("💰 みんなの家計簿シェアアプリ")
st.write("支出を入力して保存すると、みんなの平均や履歴と比較できます。")

st.header("👤 基本情報")
user_name = st.text_input("名前（ニックネーム）", "ゲスト")

# 以前送ってもらった表に基づく手取り月収データ
income_options = {
    "20万円": 165000, "25万円": 205000, "30万円": 245000, 
    "35万円": 283000, "40万円": 321000, "45万円": 355000, 
    "50万円": 390000, "60万円": 450000, "70万円": 510000, 
    "80万円": 570000, "83.3万円 (年収1000万円)": 590000
}

selected_gross = st.selectbox("額面月収を選択してください", options=list(income_options.keys()))
income = income_options[selected_gross]
st.info(f"手取り月収の目安: **{income:,}円**")

# --- 3. 支出の入力（1000円単位） ---
st.header("💸 支出の入力")

col1, col2 = st.columns(2)

with col1:
    st.subheader("固定費・生活費")
    food = st.number_input("食費", min_value=0, step=1000, value=30000)
    utilities = st.number_input("光熱費", min_value=0, step=1000, value=10000)
    comm = st.number_input("通信費", min_value=0, step=1000, value=5000)
    rent = st.number_input("家賃", min_value=0, step=1000, value=60000)
    daily = st.number_input("日用品", min_value=0, step=1000, value=5000)

with col2:
    st.subheader("その他")
    hobby = st.number_input("趣味娯楽", min_value=0, step=1000, value=10000)
    others = st.number_input("その他", min_value=0, step=1000, value=5000)

# 計算
total_expense = food + utilities + comm + rent + daily + hobby + others
balance = income - total_expense

st.divider()
st.subheader(f"総支出額: {total_expense:,} 円")

if balance >= 0:
    st.success(f"今月の残金: **{balance:,}円**")
else:
    st.error(f"今月の赤字: **{abs(balance):,}円**")

# --- 4. Firebaseへの保存機能 ---
if st.button("このデータを保存して公開する"):
    try:
        doc_ref = db.collection("kakeibo_logs").document()
        doc_ref.set({
            "name": user_name,
            "income": income,
            "expense": total_expense,
            "balance": balance,
            "timestamp": firestore.SERVER_TIMESTAMP
        })
        st.balloons() # お祝いの風船を飛ばす
        st.success("データベースに保存しました！")
    except Exception as e:
        st.error(f"保存に失敗しました: {e}")

# --- 5. 履歴の表示（Firebaseから取得） ---
st.divider()
st.header("📊 みんなの最近の投稿")

try:
    # 最新10件を取得
    docs = db.collection("kakeibo_logs").order_by("timestamp", direction=firestore.Query.DESCENDING).limit(10).stream()

    for doc in docs:
        d = doc.to_dict()
        # タイムスタンプがない場合の対策
        time_str = d['timestamp'].strftime('%Y/%m/%d %H:%M') if d.get('timestamp') else "不明"
        st.write(f"📅 {time_str} | **{d['name']}** さん")
        st.write(f"支出: {d['expense']:,}円 / 残金: {d['balance']:,}円")
        st.text("---")
except Exception as e:
    st.warning("履歴の読み込みに失敗しました（データがまだないかもしれません）")