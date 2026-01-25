import streamlit as st
import sqlite3
import pandas as pd
from datetime import date

st.set_page_config(page_title="麻雀成績管理", layout="wide")

# =====================
# パスワード認証
# =====================
PASSWORD = "0924"

if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    st.title("🔒 麻雀成績管理")
    pwd = st.text_input("パスワードを入力してください", type="password")
    if st.button("ログイン"):
        if pwd == PASSWORD:
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("パスワードが違います")
    st.stop()

# =====================
# DB 初期化
# =====================
conn = sqlite3.connect("mahjong.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS players (
    name TEXT PRIMARY KEY
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS games (
    game_id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_date TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER,
    player_name TEXT,
    total_point INTEGER
)
""")
conn.commit()

# =====================
# 画面切替
# =====================
if "page" not in st.session_state:
    st.session_state.page = "登録"

c1, c2, c3 = st.columns(3)
with c1:
    if st.button("✏️ 登録"):
        st.session_state.page = "登録"
with c2:
    if st.button("📊 累計"):
        st.session_state.page = "累計"
with c3:
    if st.button("⚙ プレイヤー"):
        st.session_state.page = "プレイヤー"

st.divider()

# =====================
# プレイヤー管理
# =====================
if st.session_state.page == "プレイヤー":
    st.header("⚙ プレイヤー管理")

    new_player = st.text_input("プレイヤー名")
    if st.button("追加"):
        if new_player.strip() == "":
            st.error("名前を入力してください")
        else:
            try:
                c.execute("INSERT INTO players VALUES (?)", (new_player,))
                conn.commit()
                st.success("追加しました")
            except:
                st.error("既に存在します")

    df = pd.read_sql("SELECT * FROM players ORDER BY name", conn)
    st.dataframe(df, use_container_width=True)

# =====================
# 試合登録（スコアのみ）
# =====================
elif st.session_state.page == "登録":
    st.header("✏️ 試合登録")

    players = pd.read_sql("SELECT name FROM players", conn)["name"].tolist()
    selected = st.multiselect("4人選択", players)

    scores = {}

    if len(selected) == 4:
        st.subheader("最終スコア入力（そのまま）")
        for p in selected:
            scores[p] = st.number_input(
                f"{p} スコア",
                step=1,
                format="%d"
            )

        if st.button("登録"):
            c.execute(
                "INSERT INTO games (game_date) VALUES (?)",
                (str(date.today()),)
            )
            game_id = c.lastrowid

            for p in selected:
                c.execute("""
                    INSERT INTO results
                    (game_id, player_name, total_point)
                    VALUES (?,?,?)
                """, (game_id, p, scores[p]))

            conn.commit()
            st.success("✅ 登録完了")

# =====================
# 累計・削除
# =====================
elif st.session_state.page == "累計":
    st.header("📊 累計")

    total_df = pd.read_sql("""
        SELECT player_name,
               SUM(total_point) AS total
        FROM results
        GROUP BY player_name
        ORDER BY total DESC
    """, conn)

    st.dataframe(total_df, use_container_width=True)

    st.divider()
    st.subheader("試合一覧・削除")

    games = pd.read_sql(
        "SELECT game_id, game_date FROM games ORDER BY game_id DESC",
        conn
    )

    if games.empty:
        st.info("試合なし")
        st.stop()

    game_id = st.selectbox("削除する試合", games["game_id"])

    detail = pd.read_sql("""
        SELECT player_name,
               total_point AS total
        FROM results
        WHERE game_id = ?
    """, conn, params=(game_id,))

    st.dataframe(detail, use_container_width=True)

    if st.button("🗑 この試合を削除"):
        c.execute("DELETE FROM results WHERE game_id=?", (game_id,))
        c.execute("DELETE FROM games WHERE game_id=?", (game_id,))
        conn.commit()
        st.success("削除しました")
