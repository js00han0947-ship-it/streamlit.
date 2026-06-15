import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
from datetime import date

st.set_page_config(
    page_title="가계부",
    page_icon="💰",
    layout="wide"
)

# -----------------------------
# DB 연결
# -----------------------------
conn = sqlite3.connect(
    "account_book.db",
    check_same_thread=False
)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    type TEXT,
    category TEXT,
    amount INTEGER,
    memo TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS budget(
    id INTEGER PRIMARY KEY,
    amount INTEGER
)
""")

conn.commit()

# -----------------------------
# 함수
# -----------------------------
def load_data():
    return pd.read_sql(
        "SELECT * FROM transactions",
        conn
    )

def get_budget():
    row = cursor.execute(
        "SELECT amount FROM budget WHERE id=1"
    ).fetchone()

    if row:
        return row[0]

    return 1000000

# -----------------------------
# 제목
# -----------------------------
st.title("💰 가계부 관리 시스템")

tab1, tab2, tab3 = st.tabs([
    "거래 입력",
    "대시보드",
    "예산 설정"
])

# =============================
# 거래 입력
# =============================
with tab1:

    st.subheader("수입 / 지출 등록")

    with st.form("input_form"):

        trans_date = st.date_input(
            "날짜",
            value=date.today()
        )

        trans_type = st.selectbox(
            "유형",
            ["수입", "지출"]
        )

        category = st.selectbox(
            "카테고리",
            [
                "급여",
                "식비",
                "교통",
                "쇼핑",
                "주거",
                "문화",
                "기타"
            ]
        )

        amount = st.number_input(
            "금액",
            min_value=0,
            step=1000
        )

        memo = st.text_input("내용")

        submit = st.form_submit_button("저장")

        if submit:

            cursor.execute("""
            INSERT INTO transactions
            (date,type,category,amount,memo)
            VALUES(?,?,?,?,?)
            """,
            (
                str(trans_date),
                trans_type,
                category,
                amount,
                memo
            ))

            conn.commit()

            st.success("저장 완료!")

# =============================
# 예산 설정
# =============================
with tab3:

    st.subheader("월 예산 설정")

    current_budget = get_budget()

    budget = st.number_input(
        "예산",
        min_value=0,
        value=int(current_budget),
        step=10000
    )

    if st.button("예산 저장"):

        cursor.execute("""
        INSERT OR REPLACE INTO budget
        (id, amount)
        VALUES(1,?)
        """,
        (budget,)
        )

        conn.commit()

        st.success("예산 저장 완료")

# =============================
# 대시보드
# =============================
with tab2:

    df = load_data()

    if len(df) == 0:

        st.info("거래 내역이 없습니다.")

    else:

        df["date"] = pd.to_datetime(df["date"])

        min_date = df["date"].min().date()
        max_date = df["date"].max().date()

        col1, col2 = st.columns(2)

        with col1:
            start_date = st.date_input(
                "시작일",
                value=min_date,
                key="start"
            )

        with col2:
            end_date = st.date_input(
                "종료일",
                value=max_date,
                key="end"
            )

        filtered_df = df[
            (df["date"] >= pd.Timestamp(start_date))
            &
            (df["date"] <= pd.Timestamp(end_date))
        ]

        income = filtered_df[
            filtered_df["type"] == "수입"
        ]["amount"].sum()

        expense = filtered_df[
            filtered_df["type"] == "지출"
        ]["amount"].sum()

        balance = income - expense

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "총 수입",
            f"{income:,.0f}원"
        )

        c2.metric(
            "총 지출",
            f"{expense:,.0f}원"
        )

        c3.metric(
            "잔액",
            f"{balance:,.0f}원"
        )

        # 예산
        budget = get_budget()

        st.subheader("예산 사용률")

        if budget > 0:

            usage = expense / budget * 100

            st.progress(
                min(int(usage), 100)
            )

            st.write(
                f"{usage:.1f}% 사용"
            )

            if usage > 100:
                st.error(
                    "예산 초과!"
                )

        # -----------------
        # 카테고리 그래프
        # -----------------
        expense_df = filtered_df[
            filtered_df["type"] == "지출"
        ]

        if len(expense_df) > 0:

            pie_df = (
                expense_df
                .groupby("category")["amount"]
                .sum()
                .reset_index()
            )

            st.subheader(
                "카테고리별 지출"
            )

            fig = px.pie(
                pie_df,
                names="category",
                values="amount"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        # -----------------
        # 수입/지출 그래프
        # -----------------
        graph_df = (
            filtered_df
            .groupby(
                ["category", "type"]
            )["amount"]
            .sum()
            .reset_index()
        )

        st.subheader(
            "수입 / 지출 비교"
        )

        fig2 = px.bar(
            graph_df,
            x="category",
            y="amount",
            color="type",
            barmode="group"
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

        # -----------------
        # 거래내역
        # -----------------
        st.subheader("거래 내역")

        st.dataframe(
            filtered_df.sort_values(
                "date",
                ascending=False
            ),
            use_container_width=True
        )

        # -----------------
        # 삭제
        # -----------------
        st.subheader("거래 삭제")

        delete_id = st.selectbox(
            "삭제할 ID 선택",
            filtered_df["id"]
        )

        if st.button("삭제"):

            cursor.execute(
                "DELETE FROM transactions WHERE id=?",
                (int(delete_id),)
            )

            conn.commit()

            st.success(
                "삭제 완료! 새로고침(F5) 해주세요."
            )