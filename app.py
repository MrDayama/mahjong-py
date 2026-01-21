import streamlit as st
import pandas as pd

st.set_page_config(page_title="麻雀成績管理", layout="wide")

# ======================
# 初期化
# ======================
if "players" not in st.session_state:
    st.session_state.players = ["A","B","C","D"]
if "matches" not in st.session_state:
    st.session_state.matches = []
if "page" not in st.session_state:
    st.session_state.page = "設定"

# ======================
# 画面切替ボタン
# ======================
c1,c2,c3 = st.columns(3)
with c1:
    if st.button("⚙ 設定"): st.session_state.page="設定"
with c2:
    if st.button("✏️ 登録"): st.session_state.page="登録"
with c3:
    if st.button("📊 結果"): st.session_state.page="結果"
st.divider()

# ======================
# 設定画面
# ======================
if st.session_state.page=="設定":
    st.header("⚙ 設定画面")
    st.subheader("持ち点・返し点・ウマ設定")
    start_point = st.number_input("持ち点", value=25000, step=1000)
    return_point = st.number_input("返し点", value=30000, step=1000)
    uma_input = st.text_input("ウマ（例:20,10,-10,-20）","20,10,-10,-20")
    uma_list = [int(x) for x in uma_input.split(",")]
    if sum(uma_list)!=0:
        st.error(f"ウマ合計が0ではありません（合計 {sum(uma_list)}）")
    else:
        st.success("ウマ合計0 ✅")
    st.session_state.start_point=start_point
    st.session_state.return_point=return_point
    st.session_state.uma=uma_list
    st.session_state.oka=(return_point-start_point)*4

    # プレイヤー追加
    st.subheader("プレイヤー追加")
    new_player = st.text_input("新規プレイヤー名")
    if st.button("追加"):
        if new_player and new_player not in st.session_state.players:
            st.session_state.players.append(new_player)
            st.success(f"{new_player} を追加しました")
    st.write("現在のプレイヤー", st.session_state.players)

    if st.button("設定完了・登録画面へ"):
        if sum(uma_list)==0:
            st.session_state.page="登録"
        else:
            st.error("ウマ合計が0でないため登録画面に進めません")

# ======================
# 登録画面
# ======================
elif st.session_state.page=="登録":
    st.header("✏️ 試合登録")
    st.subheader("参加プレイヤー（4人選択）")
    selected_players = st.multiselect("選択", st.session_state.players)
    if len(selected_players)!=4:
        st.warning("必ず4人選択してください")
    scores={}
    if len(selected_players)==4:
        for p in selected_players:
            scores[p]=st.number_input(p, step=100, format="%d")
        if st.button("登録"):
            total_input=sum(scores.values())
            expected_total=st.session_state.start_point*4
            if total_input!=expected_total:
                st.error(f"合計点 {total_input} が持ち点×4 {expected_total} と一致しません 登録不可")
            else:
                st.session_state.matches.append(scores.copy())
                st.success("登録成功！結果画面に遷移します。")
                st.session_state.page="結果"

# ======================
# 結果画面
# ======================
elif st.session_state.page=="結果":
    st.header("📊 結果")
    if not st.session_state.matches:
        st.info("試合データなし")
        st.stop()

    match_df=pd.DataFrame(st.session_state.matches)
    match_df.index=[f"第{i+1}試合" for i in range(len(match_df))]

    # 各試合ウマ・オカ計算
    display_df=pd.DataFrame(index=match_df.index, columns=st.session_state.players,dtype=float).fillna(0)
    for idx,row in match_df.iterrows():
        diff=row-st.session_state.return_point
        ranks=diff.rank(ascending=False,method="average")
        uma_points={}
        for p,r in zip(diff.index,ranks):
            rank_idx=int(r-1)
            rank_idx=min(rank_idx,len(st.session_state.uma)-1)
            uma_points[p]=st.session_state.uma[rank_idx]*1000
        top_rank=ranks.min()
        top_players=[p for p,r in zip(diff.index,ranks) if r==top_rank]
        oka_per_top=st.session_state.oka/len(top_players)
        final={}
        for p in st.session_state.players:
            val=0
            if p in diff.index:
                val=diff[p]+uma_points[p]
                if p in top_players:
                    val+=oka_per_top
            final[p]=val
        display_df.loc[idx]=pd.Series(final)/1000

    st.subheader("各試合成績（ウマ・オカ込み）")
    st.dataframe(display_df)

    # 累計
    total_series=display_df.sum()
    total_df=pd.DataFrame(total_series,columns=["累計"])
    total_df["順位"]=total_df["累計"].rank(ascending=False,method="min").astype(int)
    st.subheader("累計成績")
    st.dataframe(total_df)

    # 削除
    st.divider()
    idx=st.selectbox("削除する試合", range(len(st.session_state.matches)),
                     format_func=lambda x:f"第{x+1}試合")
    if st.button("この試合削除"):
        st.session_state.matches.pop(idx)
        st.success("削除しました")
    if st.button("🗑 全試合削除"):
        st.session_state.matches.clear()
        st.success("全削除しました")
